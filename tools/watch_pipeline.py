#!/usr/bin/env python3
"""
Watches a folder of camera frames and keeps the dashboard's Live status current.

For each new frame it runs the same four steps as your scripts:
  1. align the frame to the reference view      (Resize_Crop_Iamges.py, optional)
  2. classify every pixel with the MLP model    (Segmentation_Prediction_Beach_5_categories.py)
  3. rectify the class map to metres            (Beach_Perspective_Correction.py)
  4. trace swash line and swash limit, measure  (extract_lines_make_excel_overlay_V3.py)
then writes data/latest_status.json (the Live tab reads it).

Step 4 imports the functions from your own V3 script, so the tracing logic is yours.

Examples
  python watch_pipeline.py --frames-dir C:/frames --model C:/models/model.h5 ^
      --v3-script C:/.../python/extract_lines_make_excel_overlay_V3.py --reference C:/.../Imagen_1.png
  python watch_pipeline.py ... --file C:/frames/Dunlawton_South_06222025_16-33-46.png     # one frame, then exit
  python watch_pipeline.py ... --push                                                      # also push for GitHub Pages
Install once:  pip install tensorflow opencv-python numpy pandas openpyxl matplotlib
"""
import argparse, importlib.util, json, math, os, re, sys, time, glob
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import cv2
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publish_status as ps

# ---- constants copied from your scripts -------------------------------------------------
CLASS_COLORS_RGB = {0: (64, 64, 64), 1: (220, 100, 60), 2: (255, 222, 120), 3: (0, 105, 178), 4: (100, 200, 250), -1: (0, 0, 0)}
RESIZE_TO = (1152, 720)                                   # Beach_Perspective_Correction.py
PTS_IMG = np.array([[443, 385], [73, 381], [1142, 396], [498, 340], [163, 341], [1079, 335],
                    [557, 298], [260, 303], [1037, 292], [618, 261], [385, 261], [999, 254]], np.float32)
PTS_WORLD = np.array([[0, 0], [-22.53, 1.4], [27, -1], [0, 22.8], [-27.53, 21.1], [32, 23],
                      [0, 45.8], [-32.5, 43.1], [37, 47], [0, 66.8], [-37.6, 63.1], [42, 68.45]], np.float32)
MPP = 0.05
CROP = (slice(4150, 6150), slice(1640, 4440))
X_ZERO_PIXEL, METERS_PER_PIXEL, MAX_POINTS = 1450.0, 10.0 / 300.0, 1200   # V3 distance conversion
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")


# ---- step 1: alignment --------------------------------------------------------------------
def align_to_reference(img, ref):
    g1, g2 = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (img, ref))
    orb = cv2.ORB_create(nfeatures=8000)
    k1, d1 = orb.detectAndCompute(g1, None)
    k2, d2 = orb.detectAndCompute(g2, None)
    if d1 is None or d2 is None:
        raise RuntimeError("not enough features to align the frame")
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2), key=lambda x: x.distance)
    m = m[:max(30, int(len(m) * 0.20))]
    if len(m) < 10:
        raise RuntimeError("not enough good matches to align the frame")
    src = np.float32([k1[x.queryIdx].pt for x in m]).reshape(-1, 1, 2)
    dst = np.float32([k2[x.trainIdx].pt for x in m]).reshape(-1, 1, 2)
    H, _ = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
    if H is None:
        raise RuntimeError("could not compute the alignment")
    return cv2.warpPerspective(img, H, (ref.shape[1], ref.shape[0]), flags=cv2.INTER_LINEAR)


# ---- step 2: segmentation -----------------------------------------------------------------
def load_model(path):
    import tensorflow as tf
    model = tf.keras.models.load_model(path, compile=False)
    n = int(model.input_shape[-1])
    k = int(round(math.sqrt(n / 3)))
    if k * k * 3 != n:
        raise ValueError(f"model input size {n} is not K*K*3")
    return model, k


def segment(model, k, img_rgb, scale=255.0, rows_per_chunk=24, batch=8192):
    h, w, _ = img_rgb.shape
    bias = k // 2
    win = sliding_window_view(img_rgb, (k, k, 3))[:, :, 0]          # (h-k+1, w-k+1, k, k, 3)
    cls = np.full((h, w), -1, np.int32)
    for i0 in range(0, h - k + 1, rows_per_chunk):
        blk = win[i0:i0 + rows_per_chunk]
        x = blk.reshape(-1, k * k * 3).astype(np.float32) / scale   # same patch order as your script
        y = np.argmax(model.predict(x, batch_size=batch, verbose=0), axis=1).astype(np.int32)
        cls[i0 + bias:i0 + bias + blk.shape[0], bias:bias + blk.shape[1]] = y.reshape(blk.shape[0], blk.shape[1])
    out = np.zeros((h, w, 3), np.uint8)
    for c, col in CLASS_COLORS_RGB.items():
        out[cls == c] = col
    return cv2.cvtColor(out, cv2.COLOR_RGB2BGR)


# ---- step 3: rectification ----------------------------------------------------------------
_RECT = {}
def _rect_setup():
    if _RECT:
        return _RECT
    H, _ = cv2.findHomography(PTS_IMG, PTS_WORLD, method=cv2.RANSAC, ransacReprojThreshold=2.0)
    w, h = RESIZE_TO
    corners = cv2.perspectiveTransform(np.array([[[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]], np.float32), H)[0]
    (xmin, ymin), (xmax, ymax) = corners.min(axis=0), corners.max(axis=0)
    out_w, out_h = int(np.ceil((xmax - xmin) / MPP)), int(np.ceil((ymax - ymin) / MPP))
    S = np.array([[1 / MPP, 0, -xmin / MPP], [0, 1 / MPP, -ymin / MPP], [0, 0, 1]], np.float64)
    _RECT.update(P=S @ H, size=(out_w, out_h))
    return _RECT


def rectify(seg_bgr):
    r = _rect_setup()
    img = cv2.resize(seg_bgr, RESIZE_TO, interpolation=cv2.INTER_LINEAR)
    warped = cv2.warpPerspective(img, r["P"], r["size"], flags=cv2.INTER_LINEAR)
    return np.flipud(warped)[CROP[0], CROP[1], :]


# ---- step 4: trace and measure (your V3 functions) ----------------------------------------
def load_v3(path):
    spec = importlib.util.spec_from_file_location("v3_lines", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def measure(rect_bgr, v3):
    water_m, wet_m, dry_m = v3.create_class_masks(rect_bgr)
    water = v3.extract_boundary_one_point_per_row(left_mask=water_m, right_mask=wet_m, mode="midpoint")
    wet = v3.extract_boundary_one_point_per_row(left_mask=wet_m, right_mask=dry_m, mode="midpoint")
    water = v3.smooth_points_x(v3.remove_large_jumps(water, max_jump=100), window_size=9)[:MAX_POINTS]
    wet = v3.smooth_points_x(v3.remove_large_jumps(wet, max_jump=100), window_size=9)[:MAX_POINTS]
    lat = lambda pts: [(X_ZERO_PIXEL - p[0]) * METERS_PER_PIXEL for p in pts]
    return lat(water), lat(wet)


# ---- plumbing -----------------------------------------------------------------------------
def frame_time(path):
    m = re.search(r"(\d{2})(\d{2})(\d{4})_(\d{2})-(\d{2})-(\d{2})", os.path.basename(path))   # ..._06222025_16-33-46
    if m:
        mo, d, y, hh, mm, ss = map(int, m.groups())
        return datetime(y, mo, d, hh, mm, ss, tzinfo=ZoneInfo("America/New_York"))
    return datetime.fromtimestamp(os.path.getmtime(path), timezone.utc)


def process(path, ctx, a):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"could not read {path}")
    if ctx["ref"] is not None:
        img = align_to_reference(img, ctx["ref"])
    else:
        img = cv2.resize(img, RESIZE_TO, interpolation=cv2.INTER_LINEAR)
    seg = segment(ctx["model"], ctx["k"], cv2.cvtColor(img, cv2.COLOR_BGR2RGB), scale=a.input_scale)
    rect = rectify(seg)
    line, limit = measure(rect, ctx["v3"])
    sign = -1.0 if a.flip else 1.0
    line = None if not line else sign * (min(line) if not a.flip else max(line))
    limit = None if not limit else sign * (min(limit) if not a.flip else max(limit))
    if a.debug_dir:
        os.makedirs(a.debug_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(path))[0]
        cv2.imwrite(os.path.join(a.debug_dir, base + "_classmap.png"), seg)
        cv2.imwrite(os.path.join(a.debug_dir, base + "_rectified.png"), rect)
    return line, limit


def newest_frame(folder):
    files = [f for f in glob.glob(os.path.join(folder, "*")) if f.lower().endswith(IMAGE_EXTS)]
    return max(files, key=os.path.getmtime) if files else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames-dir", help="folder where new camera frames appear")
    ap.add_argument("--file", help="process this one frame and exit")
    ap.add_argument("--model", required=True, help="the .h5 / .keras segmentation model")
    ap.add_argument("--v3-script", required=True, help="path to extract_lines_make_excel_overlay_V3.py")
    ap.add_argument("--reference", help="reference image (Imagen_1.png) the frames are aligned to; recommended")
    ap.add_argument("--dashboard-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--poll-seconds", type=int, default=30)
    ap.add_argument("--input-scale", type=float, default=255.0, help="divide pixel values by this before the model (255 as in your scripts; 1 for a model trained on raw 0-255 values)")
    ap.add_argument("--flip", action="store_true", help="V3 distances are positive landward; flip the sign")
    ap.add_argument("--debug-dir", help="save class map and rectified image for each frame here")
    ap.add_argument("--push", action="store_true", help="commit and push data/latest_status.json after each frame")
    a = ap.parse_args()
    if not a.frames_dir and not a.file:
        sys.exit("give --frames-dir or --file")

    model, k = load_model(a.model)
    ctx = {"model": model, "k": k, "v3": load_v3(a.v3_script),
           "ref": cv2.imread(a.reference, cv2.IMREAD_COLOR) if a.reference else None}
    if a.reference and ctx["ref"] is None:
        sys.exit(f"could not read reference image {a.reference}")
    if ctx["ref"] is None:
        print("note: no --reference given; frames are resized to 1152x720 without alignment")

    def run(path):
        t0 = time.time()
        line, limit = process(path, ctx, a)
        if line is None and limit is None:
            print(f"{os.path.basename(path)}: no swash line found; status not updated")
            return
        out, p = ps.write_status(a.dashboard_dir, line, limit, frame_time(path))
        print(f"{os.path.basename(path)}: {out['status']} (line {out['swash_line_m']} m, limit {out['swash_limit_m']} m) in {time.time() - t0:.0f}s")
        if a.push:
            ps.push(p, f"Status {out['status']} {out['updated']}")

    if a.file:
        run(a.file)
        return
    done = None
    print(f"watching {a.frames_dir} every {a.poll_seconds}s (Ctrl+C to stop)")
    while True:
        f = newest_frame(a.frames_dir)
        if f and f != done and time.time() - os.path.getmtime(f) > 3:    # skip files still being written
            try:
                run(f)
                done = f
            except Exception as e:                                         # keep watching after a bad frame
                print(f"{os.path.basename(f)}: skipped ({e})")
                done = f
        time.sleep(a.poll_seconds)


if __name__ == "__main__":
    main()
