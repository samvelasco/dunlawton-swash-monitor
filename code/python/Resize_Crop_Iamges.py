import os
import glob
import cv2
import numpy as np

BASE_FOLDER = os.getcwd()

REFERENCE_IMAGE = os.path.join(BASE_FOLDER, "Imagen_1.png")
SAMPLE_IMAGE = os.path.join(BASE_FOLDER, "Imagen_2.png")

INPUT_FOLDER = os.path.join(BASE_FOLDER, "Beach_1_Minute")

OUTPUT_PREFIX = "resize_crop_"

VALID_EXTENSIONS = ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.tif", "*.tiff"]


def load_image(path):
    img = cv2.imread(path, cv2.IMREAD_COLOR)

    if img is None:
        raise FileNotFoundError(f"No se pudo cargar la imagen:\n{path}")

    return img


def get_image_files(folder):
    files = []

    for ext in VALID_EXTENSIONS:
        files.extend(glob.glob(os.path.join(folder, ext)))

    files = [
        f for f in files
        if not os.path.basename(f).startswith(OUTPUT_PREFIX)
    ]

    return sorted(files)


def estimate_homography(source_img, reference_img):

    source_gray = cv2.cvtColor(source_img, cv2.COLOR_BGR2GRAY)
    reference_gray = cv2.cvtColor(reference_img, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create(nfeatures=8000)

    kp1, des1 = orb.detectAndCompute(source_gray, None)
    kp2, des2 = orb.detectAndCompute(reference_gray, None)

    if des1 is None or des2 is None:
        raise RuntimeError("No se encontraron suficientes características para alinear las imágenes.")

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = matcher.match(des1, des2)

    matches = sorted(matches, key=lambda x: x.distance)

    good_matches = matches[:max(30, int(len(matches) * 0.20))]

    if len(good_matches) < 10:
        raise RuntimeError("No hay suficientes coincidencias buenas para calcular la transformación.")

    src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
    ref_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

    H, mask = cv2.findHomography(src_pts, ref_pts, cv2.RANSAC, 5.0)

    if H is None:
        raise RuntimeError("No se pudo calcular la homografía.")

    return H


def resize_crop_with_homography(img, H, target_width, target_height):

    result = cv2.warpPerspective(
        img,
        H,
        (target_width, target_height),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0)
    )

    return result


def main():

    reference_img = load_image(REFERENCE_IMAGE)
    sample_img = load_image(SAMPLE_IMAGE)

    target_height, target_width = reference_img.shape[:2]

    H = estimate_homography(
        source_img=sample_img,
        reference_img=reference_img
    )

    image_files = get_image_files(INPUT_FOLDER)

    if len(image_files) == 0:
        print("No se encontraron imágenes en la carpeta:")
        print(INPUT_FOLDER)
        return

    for image_path in image_files:

        img = load_image(image_path)

        result = resize_crop_with_homography(
            img=img,
            H=H,
            target_width=target_width,
            target_height=target_height
        )

        original_name = os.path.basename(image_path)
        output_name = OUTPUT_PREFIX + original_name
        output_path = os.path.join(INPUT_FOLDER, output_name)

        cv2.imwrite(output_path, result)

        print("Guardado:", output_path)

    print("Proceso terminado.")

if __name__ == "__main__":
    main()
