import cv2
import numpy as np
import os
import matplotlib.pyplot as plt

SMOOTH_WIN_WATER = 3
SMOOTH_WIN_WET   = 3

frame_name="picture_2"
img_bgr = cv2.imread(f"{frame_name}.png", cv2.IMREAD_COLOR)
if img_bgr is None:
    raise FileNotFoundError("Could not read 'picture.png'. Make sure it is in the same folder.")

img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

blue = img_rgb[:, :, 2]

SEA_B = 178
WET_B = 60
DRY_B = 120

sea_mask = (blue == SEA_B).astype(np.uint8) * 255
wet_mask = (blue == WET_B).astype(np.uint8) * 255
dry_mask = (blue == DRY_B).astype(np.uint8) * 255

kernel = np.ones((3, 3), dtype=np.uint8)

sea_d = cv2.erode(sea_mask, kernel, iterations=1)
wet_d = cv2.erode(wet_mask, kernel, iterations=1)
dry_d = cv2.erode(dry_mask, kernel, iterations=1)

kernel = np.ones((7, 7), dtype=np.uint8)

sea_d = cv2.dilate(sea_d, kernel, iterations=1)
wet_d = cv2.dilate(wet_d, kernel, iterations=1)
dry_d = cv2.dilate(dry_d, kernel, iterations=1)

sea_minus_wet = sea_d//2 + wet_d//2
sea_boundary = ((sea_minus_wet > 200))*255

wet_minus_dry = wet_d//2 +  dry_d//2
wet_boundary = ((wet_minus_dry >200 ))

titles = ["sea", "wet_sand", "dry_sand", "sea_boundary", "wet_boundary"]
images = [sea_d, wet_d, dry_d, sea_boundary, wet_boundary]

plt.figure(figsize=(16, 4))
for i, (t, im) in enumerate(zip(titles, images), start=1):
    plt.subplot(1, 5, i)
    plt.imshow(im, cmap="gray")
    plt.title(t)
    plt.axis("off")

plt.tight_layout()
plt.show()

import pandas as pd


def _to_uint8_mask(m):
    if m.dtype == np.bool_:
        return (m.astype(np.uint8) * 255)
    m2 = m.astype(np.uint8)
    if m2.max() <= 1:
        m2 = m2 * 255
    return m2


def _keep_largest_component(mask_u8):
    if mask_u8.dtype != np.uint8:
        mask_u8 = mask_u8.astype(np.uint8)
    bin01 = (mask_u8 > 0).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(bin01, connectivity=8)
    if num <= 1:
        return mask_u8

    areas = stats[1:, cv2.CC_STAT_AREA]
    k = 1 + int(np.argmax(areas))
    out = (labels == k).astype(np.uint8) * 255
    return out


def _close_gaps(mask_u8, ksize=9):
    ksize = int(ksize)
    if ksize % 2 == 0:
        ksize += 1
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    return cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, ker, iterations=1)


def _extract_x_per_row(boundary_u8, x_selector="median"):
    H, W = boundary_u8.shape[:2]
    x = np.full((H,), np.nan, dtype=np.float64)
    for y in range(H):
        xs = np.where(boundary_u8[y] > 0)[0]
        if xs.size == 0:
            continue
        if x_selector == "min":
            x[y] = float(xs.min())
        elif x_selector == "max":
            x[y] = float(xs.max())
        else:
            x[y] = float(np.median(xs))
    return x


def _fill_nans_by_interp(x):
    y = np.arange(x.size)
    good = np.isfinite(x)
    if good.sum() < 2:
        return x.copy()
    x_f = x.copy()
    x_f[~good] = np.interp(y[~good], y[good], x[good])
    return x_f


def _smooth_1d(x, win=31):
    win = int(win)
    if win < 3:
        return x.copy()
    if win % 2 == 0:
        win += 1

    win = min(win, x.size if x.size % 2 == 1 else x.size - 1)
    if win < 3:
        return x.copy()
    kernel = np.ones(win, dtype=np.float64) / win

    pad = win // 2
    x_pad = np.pad(x, (pad, pad), mode="reflect")
    return np.convolve(x_pad, kernel, mode="valid")


def _polyline_from_x(x_by_y):
    ys = np.arange(x_by_y.size)
    good = np.isfinite(x_by_y)
    pts = np.stack([x_by_y[good], ys[good]], axis=1).astype(np.int32)
    return pts.reshape((-1, 1, 2))


def _overlay_paths(img_rgb, x_raw, x_smooth, color_raw=(255, 0, 0), color_smooth=(0, 255, 255), thickness_smooth=4, raw_radius=2):
    out = img_rgb.copy()
    H = out.shape[0]

    if raw_radius and raw_radius > 0:
        ys = np.arange(H)
        good_raw = np.isfinite(x_raw)
        for y, xr in zip(ys[good_raw], x_raw[good_raw]):
            cv2.circle(out, (int(round(xr)), int(y)), int(raw_radius), color_raw, -1, lineType=cv2.LINE_AA)

    pts = _polyline_from_x(x_smooth)
    if pts.shape[0] >= 2:
        cv2.polylines(out, [pts], isClosed=False, color=color_smooth, thickness=thickness_smooth, lineType=cv2.LINE_AA)
    return out

water_boundary_u8 = _to_uint8_mask(sea_boundary)
wet_boundary_u8   = _to_uint8_mask(wet_boundary)

water_boundary_clean = _keep_largest_component(_close_gaps(water_boundary_u8, ksize=11))
wet_boundary_clean   = _keep_largest_component(_close_gaps(wet_boundary_u8,   ksize=11))

water_x_raw  = _extract_x_per_row(water_boundary_u8, x_selector="median")
wet_x_raw    = _extract_x_per_row(wet_boundary_u8,   x_selector="median")

water_x_fill = _fill_nans_by_interp(water_x_raw)
wet_x_fill   = _fill_nans_by_interp(wet_x_raw)

water_x_smooth = _smooth_1d(water_x_fill, win=SMOOTH_WIN_WATER)
wet_x_smooth = _smooth_1d(wet_x_fill, win=SMOOTH_WIN_WET)

x_nan_water = np.full_like(water_x_raw, np.nan)
x_nan_wet   = np.full_like(wet_x_raw,   np.nan)

overlay_water_after_dilate = _overlay_paths(
    img_rgb, water_x_raw, x_nan_water,
    color_raw=(255, 0, 255),
    color_smooth=(255, 0, 255),
    raw_radius=2, thickness_smooth=2
)
overlay_wet_after_dilate = _overlay_paths(
    img_rgb, wet_x_raw, x_nan_wet,
    color_raw=(0, 255, 0),
    color_smooth=(0, 255, 0),
    raw_radius=2, thickness_smooth=2
)

overlay_water_final = _overlay_paths(
    img_rgb, x_nan_water, water_x_smooth,
    color_raw=(0, 0, 0),
    color_smooth=(255, 0, 255),
    raw_radius=0, thickness_smooth=2
)
overlay_wet_final = _overlay_paths(
    img_rgb, x_nan_wet, wet_x_smooth,
    color_raw=(0, 0, 0),
    color_smooth=(0, 255, 0),
    raw_radius=0, thickness_smooth=2
)

plt.figure(figsize=(12, 6))
plt.title("Water boundary path after dilation (raw)")
plt.imshow(overlay_water_after_dilate)
plt.axis("off")

plt.figure(figsize=(12, 6))
plt.title("Wet-sand boundary path after dilation (raw)")
plt.imshow(overlay_wet_after_dilate)
plt.axis("off")

plt.figure(figsize=(12, 6))
plt.title("Water boundary path after gap filling + smoothing")
plt.imshow(overlay_water_final)
plt.axis("off")

plt.figure(figsize=(12, 6))
plt.title("Wet-sand boundary path after gap filling + smoothing")
plt.imshow(overlay_wet_final)
plt.axis("off")

plt.show()

cv2.imwrite(f"{frame_name}_water_after_dilate.png", cv2.cvtColor(overlay_water_after_dilate, cv2.COLOR_RGB2BGR))
cv2.imwrite(f"{frame_name}_wet_after_dilate.png",   cv2.cvtColor(overlay_wet_after_dilate,   cv2.COLOR_RGB2BGR))
cv2.imwrite(f"{frame_name}_water_final.png",        cv2.cvtColor(overlay_water_final,        cv2.COLOR_RGB2BGR))
cv2.imwrite(f"{frame_name}_wet_final.png",          cv2.cvtColor(overlay_wet_final,          cv2.COLOR_RGB2BGR))

H = img_rgb.shape[0]
y_idx = np.arange(H, dtype=int)

df_water = pd.DataFrame({
    "y_px": y_idx,
    "x_raw_px": water_x_raw,
    "x_filled_px": water_x_fill,
    "x_smooth_px": water_x_smooth,
})

df_wet = pd.DataFrame({
    "y_px": y_idx,
    "x_raw_px": wet_x_raw,
    "x_filled_px": wet_x_fill,
    "x_smooth_px": wet_x_smooth,
})

excel_name = "boundary_paths.xlsx"

if os.path.exists(excel_name):
    try:
        os.remove(excel_name)
    except OSError:
        pass
with pd.ExcelWriter(excel_name, engine="openpyxl") as writer:
    df_water.to_excel(writer, sheet_name="water_path", index=False)
    df_wet.to_excel(writer, sheet_name="wet_path", index=False)

print(f"[OK] Saved overlays: overlay_water_boundary.png, overlay_wet_boundary.png")
print(f"[OK] Saved paths to Excel: {excel_name}")
