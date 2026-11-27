import os
import glob
import numpy as np
import cv2
import tensorflow as tf

BASE_FOLDER = os.getcwd()

IMAGE_FOLDER = os.path.join(BASE_FOLDER, "Beach_1_Minute")

MODEL_BASE_NAME = "beach_segmentation_model_20251226_131346"

KERNEL_SIZE = 11
KERNEL_BIAS = KERNEL_SIZE // 2

BATCH_SIZE = 8192

STEP = 1

VALID_EXTENSIONS = ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.tif", "*.tiff"]

CLASS_COLORS_RGB = {
    0: (64, 64, 64),
    1: (220, 100, 60),
    2: (255, 222, 120),
    3: (0, 105, 178),
    4: (100, 200, 250),
    -1: (0, 0, 0),
}


def find_model_file(base_folder, model_base_name):

    candidates = [
        os.path.join(base_folder, model_base_name),
        os.path.join(base_folder, model_base_name + ".h5"),
        os.path.join(base_folder, model_base_name + ".keras"),
    ]

    for path in candidates:
        if os.path.exists(path):
            return path

    search_patterns = [
        os.path.join(base_folder, model_base_name + "*.h5"),
        os.path.join(base_folder, model_base_name + "*.keras"),
    ]

    matches = []
    for pattern in search_patterns:
        matches.extend(glob.glob(pattern))

    if len(matches) == 0:
        raise FileNotFoundError(
            "No se encontró el modelo.\n\n"
            f"Busqué en:\n{base_folder}\n\n"
            f"Nombre base esperado:\n{model_base_name}\n\n"
            "Verifica que el archivo .h5 o .keras esté en la misma carpeta del script "
            "o cambia BASE_FOLDER."
        )

    matches = sorted(matches, key=os.path.getmtime, reverse=True)
    return matches[0]


def get_image_files(folder):

    if not os.path.exists(folder):
        raise FileNotFoundError(
            f"No existe la carpeta:\n{folder}\n\n"
            "Crea la carpeta Beach_1_Minute o cambia IMAGE_FOLDER."
        )

    files = []

    for ext in VALID_EXTENSIONS:
        files.extend(glob.glob(os.path.join(folder, ext)))

    files = [
        f for f in files
        if not os.path.basename(f).startswith("Segment_")
    ]

    files = sorted(files)

    return files


def classmap_to_color_rgb(class_map):

    h, w = class_map.shape
    out = np.zeros((h, w, 3), dtype=np.uint8)

    for cls, color in CLASS_COLORS_RGB.items():
        out[class_map == cls] = color

    return out


def reconstruct_prediction_classmap(model, im_rgb, k=11, batch_size=8192, step=1):

    h, w, _ = im_rgb.shape
    bias = k // 2

    pred_map = np.full((h, w), -1, dtype=np.int32)

    X_batch = []
    coords = []

    total_positions = ((h - k + 1) // step) * ((w - k + 1) // step)
    processed = 0

    for i in range(0, h - k + 1, step):
        for j in range(0, w - k + 1, step):

            patch = im_rgb[i:i + k, j:j + k, :].astype(np.float32)
            patch = patch.reshape(-1) / 255.0

            X_batch.append(patch)
            coords.append((i + bias, j + bias))

            if len(X_batch) >= batch_size:
                Xb = np.stack(X_batch, axis=0)

                probs = model.predict(Xb, batch_size=batch_size, verbose=0)
                yb = np.argmax(probs, axis=1).astype(np.int32)

                for (ci, cj), cls in zip(coords, yb):
                    pred_map[ci, cj] = cls

                processed += len(X_batch)
                print(f"    processed patches: {processed}/{total_positions}")

                X_batch.clear()
                coords.clear()

    if len(X_batch) > 0:
        Xb = np.stack(X_batch, axis=0)

        probs = model.predict(Xb, batch_size=batch_size, verbose=0)
        yb = np.argmax(probs, axis=1).astype(np.int32)

        for (ci, cj), cls in zip(coords, yb):
            pred_map[ci, cj] = cls

        processed += len(X_batch)
        print(f"    processed patches: {processed}/{total_positions}")

    return pred_map


def segment_single_image(model, image_path, output_path):

    print("\nProcessing:")
    print(image_path)

    img_bgr = cv2.imread(image_path, cv2.IMREAD_COLOR)

    if img_bgr is None:
        print("    WARNING: image could not be loaded. Skipping.")
        return

    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    h, w = img_rgb.shape[:2]
    print(f"    image size: {w} x {h}")

    pred_classmap = reconstruct_prediction_classmap(
        model=model,
        im_rgb=img_rgb,
        k=KERNEL_SIZE,
        batch_size=BATCH_SIZE,
        step=STEP
    )

    pred_color_rgb = classmap_to_color_rgb(pred_classmap)

    pred_color_bgr = cv2.cvtColor(pred_color_rgb, cv2.COLOR_RGB2BGR)

    cv2.imwrite(output_path, pred_color_bgr)

    print("    saved:")
    print(output_path)


def main():

    print("Base folder:")
    print(BASE_FOLDER)

    print("\nImage folder:")
    print(IMAGE_FOLDER)

    print("\nSearching model...")
    model_path = find_model_file(BASE_FOLDER, MODEL_BASE_NAME)

    print("Loading model:")
    print(model_path)

    model = tf.keras.models.load_model(model_path)

    expected_input = KERNEL_SIZE * KERNEL_SIZE * 3
    actual_input = model.input_shape[-1]

    print("\nModel input size:")
    print(actual_input)

    if actual_input != expected_input:
        raise ValueError(
            f"El modelo espera {actual_input} entradas, "
            f"pero con K={KERNEL_SIZE} se generan {expected_input} entradas.\n"
            "Verifica que KERNEL_SIZE sea el mismo usado durante entrenamiento."
        )

    image_files = get_image_files(IMAGE_FOLDER)

    print("\nImages found:")
    print(len(image_files))

    if len(image_files) == 0:
        print("No hay imágenes para procesar.")
        return

    for image_path in image_files:

        original_name = os.path.basename(image_path)
        output_name = "Segment_" + original_name
        output_path = os.path.join(IMAGE_FOLDER, output_name)

        segment_single_image(
            model=model,
            image_path=image_path,
            output_path=output_path
        )

    print("\nAll images processed successfully.")

if __name__ == "__main__":
    main()
