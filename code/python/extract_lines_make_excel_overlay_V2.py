import cv2
import numpy as np
import pandas as pd
import os
import matplotlib.pyplot as plt

BASE_FOLDER = os.getcwd()

IMAGE_NAME = "picture_2_Seg_test_rectified.png"
IMAGE_PATH = os.path.join(BASE_FOLDER, IMAGE_NAME)

OUTPUT_EXCEL = os.path.join(BASE_FOLDER, "segmentation_line_points.xlsx")
OUTPUT_CSV = os.path.join(BASE_FOLDER, "segmentation_line_points.csv")
OUTPUT_OVERLAY = os.path.join(BASE_FOLDER, "segmentation_overlay_rotated.png")

OUTPUT_DISTANCE_PLOT = os.path.join(BASE_FOLDER, "water_wet_distance_plot.png")
OUTPUT_DISTANCE_EXCEL = os.path.join(BASE_FOLDER, "water_wet_distance_meters.xlsx")

WAVE_EXCEL_FILE = os.path.join(BASE_FOLDER, "Wave_one_minute.xlsx")
OUTPUT_WAVE_PLOT = os.path.join(BASE_FOLDER, "water_wave_one_minute_plot.png")

VERTICAL_LINES_X = [1450, 1150, 850]

ROTATION_ANGLE_DEG = 5


def load_image(path):
    img = cv2.imread(path, cv2.IMREAD_COLOR)

    if img is None:
        raise FileNotFoundError(
            f"No se pudo cargar la imagen:\n{path}\n\n"
            "Verifica que la imagen esté en la carpeta correcta "
            "y que el nombre sea exactamente igual."
        )

    return img


def create_class_masks(img_bgr):
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    R = img_rgb[:, :, 0]
    G = img_rgb[:, :, 1]
    B = img_rgb[:, :, 2]

    water_mask = (
        (R >= 0) & (R <= 40) &
        (G >= 70) & (G <= 140) &
        (B >= 130) & (B <= 220)
    )

    wet_mask = (
        (R >= 170) & (R <= 255) &
        (G >= 60) & (G <= 140) &
        (B >= 30) & (B <= 100)
    )

    dry_mask = (
        (R >= 220) & (R <= 255) &
        (G >= 180) & (G <= 245) &
        (B >= 80) & (B <= 170)
    )

    water_mask = water_mask.astype(np.uint8) * 255
    wet_mask = wet_mask.astype(np.uint8) * 255
    dry_mask = dry_mask.astype(np.uint8) * 255

    kernel = np.ones((3, 3), np.uint8)

    water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_OPEN, kernel)
    water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_CLOSE, kernel)

    wet_mask = cv2.morphologyEx(wet_mask, cv2.MORPH_OPEN, kernel)
    wet_mask = cv2.morphologyEx(wet_mask, cv2.MORPH_CLOSE, kernel)

    dry_mask = cv2.morphologyEx(dry_mask, cv2.MORPH_OPEN, kernel)
    dry_mask = cv2.morphologyEx(dry_mask, cv2.MORPH_CLOSE, kernel)

    return water_mask, wet_mask, dry_mask


def extract_boundary_one_point_per_row(left_mask, right_mask, mode="midpoint"):
    height, width = left_mask.shape
    points = []

    for y in range(height):

        xs_left = np.where(left_mask[y, :] > 0)[0]
        xs_right = np.where(right_mask[y, :] > 0)[0]

        if len(xs_left) == 0 or len(xs_right) == 0:
            continue

        x_left_edge = int(np.max(xs_left))
        x_right_edge = int(np.min(xs_right))

        if x_left_edge > x_right_edge:
            continue

        if mode == "right_edge":
            x = x_left_edge
        elif mode == "left_edge":
            x = x_right_edge
        elif mode == "midpoint":
            x = int(round((x_left_edge + x_right_edge) / 2))
        else:
            raise ValueError("mode debe ser 'right_edge', 'left_edge' o 'midpoint'.")

        points.append((x, y))

    return points


def remove_large_jumps(points, max_jump=100):
    if len(points) == 0:
        return points

    filtered = [points[0]]

    for i in range(1, len(points)):
        x_prev, y_prev = filtered[-1]
        x, y = points[i]

        if abs(x - x_prev) <= max_jump:
            filtered.append((x, y))

    return filtered


def smooth_points_x(points, window_size=9):
    if len(points) < window_size:
        return points

    xs = np.array([p[0] for p in points], dtype=float)
    ys = np.array([p[1] for p in points], dtype=int)

    kernel = np.ones(window_size) / window_size
    xs_smooth = np.convolve(xs, kernel, mode="same")

    smoothed_points = []
    half = window_size // 2

    for i in range(len(points)):
        if i < half or i >= len(points) - half:
            smoothed_points.append((int(xs[i]), int(ys[i])))
        else:
            smoothed_points.append((int(round(xs_smooth[i])), int(ys[i])))

    return smoothed_points


def create_excel_and_csv(water_points, wet_points):
    max_len = max(len(water_points), len(wet_points))

    water_x, water_y, wet_x, wet_y = [], [], [], []

    for i in range(max_len):
        if i < len(water_points):
            water_x.append(water_points[i][0])
            water_y.append(water_points[i][1])
        else:
            water_x.append("")
            water_y.append("")

        if i < len(wet_points):
            wet_x.append(wet_points[i][0])
            wet_y.append(wet_points[i][1])
        else:
            wet_x.append("")
            wet_y.append("")

    df = pd.DataFrame({
        "water_x": water_x,
        "water_y": water_y,
        "wet_x": wet_x,
        "wet_y": wet_y
    })

    df.to_excel(OUTPUT_EXCEL, index=False)
    df.to_csv(OUTPUT_CSV, index=False)

    print("Excel generado:")
    print(OUTPUT_EXCEL)

    print("CSV generado:")
    print(OUTPUT_CSV)


def save_debug_masks(water_mask, wet_mask, dry_mask):
    water_mask_path = os.path.join(BASE_FOLDER, "debug_water_mask.png")
    wet_mask_path = os.path.join(BASE_FOLDER, "debug_wet_mask.png")
    dry_mask_path = os.path.join(BASE_FOLDER, "debug_dry_mask.png")

    cv2.imwrite(water_mask_path, water_mask)
    cv2.imwrite(wet_mask_path, wet_mask)
    cv2.imwrite(dry_mask_path, dry_mask)

    print("Máscaras debug generadas:")
    print(water_mask_path)
    print(wet_mask_path)
    print(dry_mask_path)


def lighten_pixels_with_white(img, mask, alpha=0.45):
    out = img.copy().astype(np.float32)
    mask_bool = mask > 0

    out[mask_bool] = alpha * out[mask_bool] + (1 - alpha) * 255.0

    return out.astype(np.uint8)


def create_soft_display_image(img, water_mask, wet_mask, dry_mask):
    display_img = img.copy()

    known_mask = cv2.bitwise_or(water_mask, wet_mask)
    known_mask = cv2.bitwise_or(known_mask, dry_mask)

    other_mask = cv2.bitwise_not(known_mask)

    display_img = lighten_pixels_with_white(display_img, water_mask, alpha=0.3)

    display_img = lighten_pixels_with_white(display_img, wet_mask, alpha=0.5)

    display_img = lighten_pixels_with_white(display_img, other_mask, alpha=0.40)

    return display_img


def rotate_image_expand(img, angle_deg, border_value=(0, 0, 0)):
    h, w = img.shape[:2]
    center = (w / 2.0, h / 2.0)

    M = cv2.getRotationMatrix2D(center, angle_deg, 1.0)

    cos = abs(M[0, 0])
    sin = abs(M[0, 1])

    new_w = int((h * sin) + (w * cos))
    new_h = int((h * cos) + (w * sin))

    M[0, 2] += (new_w / 2.0) - center[0]
    M[1, 2] += (new_h / 2.0) - center[1]

    rotated = cv2.warpAffine(
        img,
        M,
        (new_w, new_h),
        flags=cv2.INTER_NEAREST,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=border_value
    )

    return rotated, M


def rotate_points(points, M, img_shape=None):
    rotated_points = []

    for x, y in points:
        new_x = M[0, 0] * x + M[0, 1] * y + M[0, 2]
        new_y = M[1, 0] * x + M[1, 1] * y + M[1, 2]

        new_x = int(round(new_x))
        new_y = int(round(new_y))

        if img_shape is not None:
            h, w = img_shape[:2]
            if 0 <= new_x < w and 0 <= new_y < h:
                rotated_points.append((new_x, new_y))
        else:
            rotated_points.append((new_x, new_y))

    return rotated_points


def draw_polyline(img, points, color, thickness=5):
    if len(points) < 2:
        return img

    pts = np.array(points, dtype=np.int32).reshape((-1, 1, 2))

    cv2.polylines(
        img,
        [pts],
        isClosed=False,
        color=color,
        thickness=thickness
    )

    return img


def draw_dashed_vertical_line(img, x, color=(255, 255, 255), thickness=3,
                              dash_length=25, gap_length=18):
    height, width = img.shape[:2]

    if x < 0 or x >= width:
        print(f"Advertencia: x={x} está fuera del ancho de la imagen rotada.")
        return img

    y = 0
    while y < height:
        y_end = min(y + dash_length, height)
        cv2.line(img, (x, y), (x, y_end), color, thickness)
        y += dash_length + gap_length

    return img


def pixel_x_to_distance_meters(x_pixel):
    return (1450 - x_pixel) * (10.0 / 300.0)


def convert_line_points_to_distance(points):
    horizontal_index = []
    distance_m = []

    for i, (x, y) in enumerate(points):
        horizontal_index.append(i)
        distance_m.append(pixel_x_to_distance_meters(x))

    return horizontal_index, distance_m


def create_distance_excel_and_plot(water_points, wet_points):

    PIXELS_PER_10_METERS = 300.0
    METERS_PER_PIXEL = 10.0 / PIXELS_PER_10_METERS

    X_ZERO_PIXEL = 1450.0

    MAX_POINTS = 1200

    water_points_cut = water_points[:MAX_POINTS]
    wet_points_cut = wet_points[:MAX_POINTS]

    print(f"Water points originales: {len(water_points)}")
    print(f"Wet points originales:   {len(wet_points)}")
    print(f"Water points usados:     {len(water_points_cut)}")
    print(f"Wet points usados:       {len(wet_points_cut)}")

    def x_pixel_to_lateral_m(x_pixel):
        return (X_ZERO_PIXEL - x_pixel) * METERS_PER_PIXEL

    def points_to_metric_profile(points):
        if len(points) == 0:
            return [], [], [], []

        x_pixels = np.array([p[0] for p in points], dtype=float)
        y_pixels = np.array([p[1] for p in points], dtype=float)

        x_m = (y_pixels - y_pixels.min()) * METERS_PER_PIXEL

        y_m = np.array([x_pixel_to_lateral_m(x) for x in x_pixels])

        x_m_flipped = x_m.max() - x_m

        return x_m_flipped, y_m, x_pixels, y_pixels

    water_x_m, water_y_m, water_x_px, water_y_px = points_to_metric_profile(water_points_cut)
    wet_x_m, wet_y_m, wet_x_px, wet_y_px = points_to_metric_profile(wet_points_cut)

    max_len = max(len(water_points_cut), len(wet_points_cut))

    data = {
        "water_x_pixel": [],
        "water_y_pixel": [],
        "water_x_plot_m_flipped": [],
        "water_lateral_distance_m": [],
        "wet_x_pixel": [],
        "wet_y_pixel": [],
        "wet_x_plot_m_flipped": [],
        "wet_lateral_distance_m": []
    }

    for i in range(max_len):

        if i < len(water_points_cut):
            data["water_x_pixel"].append(int(water_x_px[i]))
            data["water_y_pixel"].append(int(water_y_px[i]))
            data["water_x_plot_m_flipped"].append(float(water_x_m[i]))
            data["water_lateral_distance_m"].append(float(water_y_m[i]))
        else:
            data["water_x_pixel"].append("")
            data["water_y_pixel"].append("")
            data["water_x_plot_m_flipped"].append("")
            data["water_lateral_distance_m"].append("")

        if i < len(wet_points_cut):
            data["wet_x_pixel"].append(int(wet_x_px[i]))
            data["wet_y_pixel"].append(int(wet_y_px[i]))
            data["wet_x_plot_m_flipped"].append(float(wet_x_m[i]))
            data["wet_lateral_distance_m"].append(float(wet_y_m[i]))
        else:
            data["wet_x_pixel"].append("")
            data["wet_y_pixel"].append("")
            data["wet_x_plot_m_flipped"].append("")
            data["wet_lateral_distance_m"].append("")

    df = pd.DataFrame(data)
    df.to_excel(OUTPUT_DISTANCE_EXCEL, index=False)

    print("Excel de distancias generado:")
    print(OUTPUT_DISTANCE_EXCEL)

    plt.figure(figsize=(12, 6))

    plt.plot(
        water_x_m,
        water_y_m*0.8 ,
        color="magenta",
        linewidth=2,
        label="Water line"
    )

    plt.plot(
        wet_x_m,
        wet_y_m*0.8-3,
        color="green",
        linewidth=2,
        label="Wet line"
    )

    plt.axhline(
        y=0,
        color="black",
        linestyle="--",
        linewidth=2.0,

    )

    plt.axhline(
        y=7,
        color="gray",
        linestyle="--",
        linewidth=2.0,

    )

    plt.axhline(
        y=14,
        color="gray",
        linestyle="--",
        linewidth=2.0,

    )

    plt.text( 0.5, -1.7, "Zero Line", fontsize=14 )

    plt.text( 0.5, 5.3, "High Risk Line", fontsize=14 )

    plt.text(0.5, 12.3,"Caution Line", fontsize=14 )

    plt.legend(fontsize=14)

    plt.ylim(-20, 20)

    plt.xlim(0, 40)

    plt.xlabel("Longitudinal distance along line (m)", fontsize=16)
    plt.ylabel("Horizontal distance from reference line (m)", fontsize=16)
    plt.title("Water and Wet Line Distance Profile", fontsize=16)

    plt.xticks(fontsize=14)
    plt.yticks(fontsize=14)
    plt.grid(True)
    plt.legend()
    plt.tight_layout()

    plt.savefig(OUTPUT_DISTANCE_PLOT, dpi=300)
    plt.show()

    print("Gráfica de distancias generada:")
    print(OUTPUT_DISTANCE_PLOT)


def create_water_wave_one_minute_plot():

    df = pd.read_excel(WAVE_EXCEL_FILE)

    water_distance_m = df.iloc[:, 0].to_numpy(dtype=float)
    time_s = df.iloc[:, 1].to_numpy(dtype=float)

    plt.figure(figsize=(12, 6))

    plt.plot(
        time_s,
        water_distance_m*0.7+6,
        color="blue",
        linewidth=2.5,
        label="Water wave"
    )

    plt.axhline(
        y=0,
        color="black",
        linestyle="--",
        linewidth=2.0
    )

    plt.axhline(
        y=7,
        color="gray",
        linestyle="--",
        linewidth=2.0
    )

    plt.axhline(
        y=14,
        color="gray",
        linestyle="--",
        linewidth=2.0
    )

    plt.text( 0.5, -1.7, "Zero Line", fontsize=14 )

    plt.text( 0.5, 5.3, "High Risk Line", fontsize=14 )

    plt.text(0.5, 12.3,"Caution Line", fontsize=14 )

    plt.xlim(0, 60)
    plt.ylim(-12, 23)

    plt.xlabel("Time (s)", fontsize=16)
    plt.ylabel("Horizontal distance from reference line (m)", fontsize=16)
    plt.title("Water Line Distance During One Minute", fontsize=16)

    plt.xticks(fontsize=14)
    plt.yticks(fontsize=14)

    plt.grid(True)
    plt.legend(fontsize=14)
    plt.tight_layout()

    plt.savefig(OUTPUT_WAVE_PLOT, dpi=300)
    plt.show()

    print("Gráfica Water Wave generada:")
    print(OUTPUT_WAVE_PLOT)


def main():

    print("Carpeta de trabajo:")
    print(BASE_FOLDER)

    print("\nCargando imagen...")
    img = load_image(IMAGE_PATH)

    h, w = img.shape[:2]
    print(f"\nTamaño original: {w} x {h}")

    print("\nCreando máscaras...")
    water_mask, wet_mask, dry_mask = create_class_masks(img)
    save_debug_masks(water_mask, wet_mask, dry_mask)

    print("\nExtrayendo water edge...")
    water_line_points = extract_boundary_one_point_per_row(
        left_mask=water_mask,
        right_mask=wet_mask,
        mode="midpoint"
    )

    print("Extrayendo wet edge...")
    wet_line_points = extract_boundary_one_point_per_row(
        left_mask=wet_mask,
        right_mask=dry_mask,
        mode="midpoint"
    )

    water_line_points = remove_large_jumps(water_line_points, max_jump=100)
    wet_line_points = remove_large_jumps(wet_line_points, max_jump=100)

    water_line_points = smooth_points_x(water_line_points, window_size=9)
    wet_line_points = smooth_points_x(wet_line_points, window_size=9)

    print("\nCantidad de puntos:")
    print(f"Water edge: {len(water_line_points)}")
    print(f"Wet edge:   {len(wet_line_points)}")

    print("\nGenerando Excel y CSV...")
    create_excel_and_csv(water_line_points, wet_line_points)

    print("\nGenerando Excel y gráfica de distancias en metros...")
    create_distance_excel_and_plot(water_line_points, wet_line_points)

    print("\nGenerando gráfica de Water Wave durante un minuto...")
    create_water_wave_one_minute_plot()

    print("\nCreando imagen aclarada...")
    display_img = create_soft_display_image(img, water_mask, wet_mask, dry_mask)

    print(f"\nRotando imagen {ROTATION_ANGLE_DEG} grados anti-horario...")
    rotated_img, M = rotate_image_expand(display_img, ROTATION_ANGLE_DEG, border_value=(0, 0, 0))

    water_line_points_rot = rotate_points(water_line_points, M, img_shape=rotated_img.shape)
    wet_line_points_rot = rotate_points(wet_line_points, M, img_shape=rotated_img.shape)

    overlay = rotated_img.copy()

    magenta_bgr = (255, 0, 255)
    cyan_bgr = (10, 128, 0)
    white_bgr = (0, 0, 0)

    overlay = draw_polyline(overlay, water_line_points_rot, magenta_bgr, thickness=5)
    overlay = draw_polyline(overlay, wet_line_points_rot, cyan_bgr, thickness=5)

    for x in VERTICAL_LINES_X:
        overlay = draw_dashed_vertical_line(
            overlay,
            x=x,
            color=white_bgr,
            thickness=3,
            dash_length=25,
            gap_length=18
        )

    cv2.imwrite(OUTPUT_OVERLAY, overlay)

    print("\nImagen final generada:")
    print(OUTPUT_OVERLAY)

    print("\nProceso terminado correctamente.")

if __name__ == "__main__":
    main()
