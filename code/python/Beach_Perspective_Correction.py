import cv2
import numpy as np

import matplotlib.pyplot as plt

plt.close("all")

Picture_Name = "picture_1_Seg_test_rectified"

img = cv2.imread(f"{Picture_Name}.png")
img = cv2.resize(img, (1152, 720), interpolation=cv2.INTER_LINEAR)

pts_img = np.array([
    [443, 385 ],
    [73, 381 ],
    [1142, 396  ],
    [498, 340  ],
    [ 163, 341 ],
    [1079, 335  ],
    [557, 298  ],
    [260, 303  ],
    [1037, 292  ],
    [618, 261  ],
    [385, 261  ],
    [ 999, 254	 ],
], dtype=np.float32)

pts_world = np.array([
    [0,	0],
    [-22.53,	1.4],
    [27,	-1],
    [0,	22.8],
    [-27.53,	21.1],
    [32,	23],
    [0,	45.8],
    [-32.5,	43.1],
    [37, 	47],
    [0,	66.8],
    [-37.6,	63.1],
    [42,  	68.45],

], dtype=np.float32)

assert pts_img.shape == pts_world.shape and pts_img.shape[0] >= 4

H_w, inliers = cv2.findHomography(pts_img, pts_world, method=cv2.RANSAC, ransacReprojThreshold=2.0)
if H_w is None:
    raise RuntimeError("No se pudo estimar la homografía. Revisa que los puntos no sean casi colineales y correspondan bien.")

pts_world_pred = cv2.perspectiveTransform(pts_img[None, :, :], H_w)[0]
rmse = np.sqrt(np.mean(np.sum((pts_world_pred - pts_world)**2, axis=1)))
print(f"RMSE de homografía (m): {rmse:.3f} | inliers: {int(inliers.sum())}/{len(inliers)}")

mpp = 0.05
h, w = img.shape[:2]
corners_img = np.array([[0,0], [w-1,0], [w-1,h-1], [0,h-1]], dtype=np.float32)
corners_world = cv2.perspectiveTransform(corners_img[None, :, :], H_w)[0]
Xmin, Ymin = corners_world.min(axis=0)
Xmax, Ymax = corners_world.max(axis=0)

out_w = int(np.ceil((Xmax - Xmin) / mpp))
out_h = int(np.ceil((Ymax - Ymin) / mpp))

S = np.array([
    [1.0/mpp,      0,      -Xmin/mpp],
    [     0,  1.0/mpp,     -Ymin/mpp],
    [     0,      0,            1    ]
], dtype=np.float64)

P = S @ H_w
rectificada = cv2.warpPerspective(img, P, (out_w, out_h), flags=cv2.INTER_LINEAR)
rectificada2 = np.flipud(rectificada)

rectificada=rectificada2[4150:6150, 1640:4440,:]
cv2.imwrite(f"{Picture_Name}_rectified.png", rectificada)
plt.figure()
plt.imshow(cv2.cvtColor(rectificada, cv2.COLOR_BGR2RGB))


def img_to_world(u, v):
    pt = np.array([[[u, v]]], dtype=np.float32)
    XY = cv2.perspectiveTransform(pt, H_w)[0,0,:]
    return XY


def distancia_metros(u1,v1,u2,v2):
    X1,Y1 = img_to_world(u1,v1)
    X2,Y2 = img_to_world(u2,v2)
    return float(np.hypot(X2-X1, Y2-Y1))

plt.figure()
plt.imshow(cv2.cvtColor(rectificada, cv2.COLOR_BGR2RGB))

plt.figure()
plt.imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
