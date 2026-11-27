import os
import math
import datetime
import numpy as np

import cv2
import matplotlib.pyplot as plt

import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense
from tensorflow.keras.optimizers import Adam

from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix

import pandas as pd
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font

RANDOM_SEED = 7
VAL_RATIO = 0.20

EPOCH_EVAL_SUBSAMPLE = 50000

CLASS_NAMES = ["BeachObjects", "WetSand", "DrySand", "Sea", "Sky"]
NUM_CLASSES = len(CLASS_NAMES)

MODEL_NAME = "beach_segmentation_K11_Image_1_DNN_512-512-256-256-128-128-64-32"
TIMESTAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
RUN_NAME = f"{MODEL_NAME}_{TIMESTAMP}"

EXCEL_OUT = f"{MODEL_NAME}.xlsx"
MODEL_OUT = f"{RUN_NAME}.h5"

np.random.seed(RANDOM_SEED)
tf.random.set_seed(RANDOM_SEED)


def safe_divide(a: np.ndarray, b: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    return a / (b + eps)


def confusion_to_metrics(cm: np.ndarray) -> dict:
    cm = cm.astype(np.float64)
    tp = np.diag(cm)
    fp = cm.sum(axis=0) - tp
    fn = cm.sum(axis=1) - tp
    tn = cm.sum() - (tp + fp + fn)

    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)
    f1 = safe_divide(2 * precision * recall, precision + recall)

    iou = safe_divide(tp, tp + fp + fn)
    miou = float(np.mean(iou))

    acc = float(tp.sum() / max(cm.sum(), 1.0))

    return {
        "per_class": {
            "IoU": iou,
            "Precision": precision,
            "Recall": recall,
            "F1": f1,
            "Support": cm.sum(axis=1),
        },
        "overall": {
            "Accuracy": acc,
            "mIoU": miou
        }
    }


def row_normalized(cm: np.ndarray) -> np.ndarray:
    cm = cm.astype(np.float64)
    return safe_divide(cm, cm.sum(axis=1, keepdims=True))


def col_normalized(cm: np.ndarray) -> np.ndarray:
    cm = cm.astype(np.float64)
    return safe_divide(cm, cm.sum(axis=0, keepdims=True))


def predict_classes(model: tf.keras.Model, X: np.ndarray, batch_size: int = 4096) -> np.ndarray:
    probs = model.predict(X, batch_size=batch_size, verbose=0)
    return np.argmax(probs, axis=1)


def onehot_to_class(y_onehot: np.ndarray) -> np.ndarray:
    return np.argmax(y_onehot, axis=1)


class EpochMetricsCallback(tf.keras.callbacks.Callback):
    def __init__(self, Xtr, ytr, Xva, yva, n_classes, subsample=None, pred_batch=4096):
        super().__init__()
        self.Xtr = Xtr
        self.ytr = ytr
        self.Xva = Xva
        self.yva = yva
        self.n_classes = n_classes
        self.subsample = subsample
        self.pred_batch = pred_batch

        self.train_miou = []
        self.val_miou = []
        self.train_acc = []
        self.val_acc = []

    def _maybe_subsample(self, X, y):
        if self.subsample is None:
            return X, y
        n = X.shape[0]
        m = min(self.subsample, n)
        idx = np.random.choice(n, size=m, replace=False)
        return X[idx], y[idx]

    def _compute(self, X, y_true):
        Xs, ys = self._maybe_subsample(X, y_true)
        y_pred = predict_classes(self.model, Xs, batch_size=self.pred_batch)
        cm = confusion_matrix(ys, y_pred, labels=list(range(self.n_classes)))
        met = confusion_to_metrics(cm)
        return met["overall"]["Accuracy"], met["overall"]["mIoU"]

    def on_epoch_end(self, epoch, logs=None):
        tr_acc, tr_miou = self._compute(self.Xtr, self.ytr)
        va_acc, va_miou = self._compute(self.Xva, self.yva)

        self.train_acc.append(tr_acc)
        self.train_miou.append(tr_miou)
        self.val_acc.append(va_acc)
        self.val_miou.append(va_miou)

        logs = logs or {}
        logs["train_mIoU"] = tr_miou
        logs["val_mIoU"] = va_miou

        print(f"\n[Epoch {epoch+1}] train mIoU={tr_miou:.4f} | val mIoU={va_miou:.4f}")


def write_block(ws, title: str, df: pd.DataFrame, start_row: int, start_col: int):
    ws.cell(row=start_row, column=start_col, value=title).font = Font(bold=True)
    for r_idx, row in enumerate(dataframe_to_rows(df, index=True, header=True), start=start_row + 1):
        for c_idx, val in enumerate(row, start=start_col):
            ws.cell(row=r_idx, column=c_idx, value=val)


def cm_to_df(cm: np.ndarray, class_names):
    return pd.DataFrame(cm, index=[f"T:{c}" for c in class_names], columns=[f"P:{c}" for c in class_names])

plt.close('all')

imagen_real_BGR = cv2.imread('1.png')
imagen_real = cv2.cvtColor(imagen_real_BGR, cv2.COLOR_BGR2RGB)
imagen_target_BGR = cv2.imread('mask_1.png')
imagen_target = cv2.cvtColor(imagen_target_BGR, cv2.COLOR_BGR2RGB)

imagen_real_red = imagen_real
imagen_target_red = imagen_target

if "kernel_size" not in globals():
    kernel_size = 11
kernel_bias = kernel_size // 2

target = imagen_target_red[:, :, 0]

inputs = np.zeros([837712, kernel_size * kernel_size * 3], dtype=np.float32)
targets = np.zeros([837712, NUM_CLASSES], dtype=np.float32)

print("processing patches...")
cont = 0
alto, ancho, canales = imagen_target.shape
alto_redimensionado = alto
ancho_redimensionado = ancho

alto = alto_redimensionado
ancho = ancho_redimensionado

for i in range(0, alto - kernel_size):
    for j in range(0, ancho - kernel_size):
        patch = imagen_real_red[i:i + kernel_size, j:j + kernel_size, :].ravel().astype(np.float32)

        val = target[i + kernel_bias, j + kernel_bias]

        if val == 0:
            reps, cls = 3, 0
        elif val == 60:
            reps, cls = 65, 1
        elif val == 120:
            reps, cls = 1, 2
        elif val == 180:
            reps, cls = 4, 3
        elif val == 255:
            reps, cls = 3, 4
        else:

            continue

        for _ in range(reps):
            if cont >= inputs.shape[0]:
                break
            inputs[cont, :] = patch
            targets[cont, cls] = 1.0
            cont += 1

inputs = inputs[:cont, :]
targets = targets[:cont, :]

print("Final samples:", cont)
print("Class counts:", np.sum(targets, axis=0))

xx=input("Stop")

inputs /= 255.0

y_class = onehot_to_class(targets)

X_train, X_val, y_train_oh, y_val_oh, y_train_cls, y_val_cls = train_test_split(
    inputs, targets, y_class,
    test_size=VAL_RATIO,
    random_state=RANDOM_SEED,
    stratify=y_class
)


def build_model(input_dim: int, num_classes: int) -> tf.keras.Model:
    model = Sequential()
    model.add(Dense(512, input_dim=input_dim, activation='relu'))

    model.add(Dense(512, activation='relu'))
    model.add(Dense(256, activation='relu'))
    model.add(Dense(256, activation='relu'))
    model.add(Dense(128, activation='relu'))
    model.add(Dense(128, activation='relu'))
    model.add(Dense(64, activation='relu'))
    model.add(Dense(32, activation='relu'))
    model.add(Dense(num_classes, activation='softmax'))
    return model

model = build_model(X_train.shape[1], NUM_CLASSES)

model.compile(
    optimizer=Adam(learning_rate=5e-4),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

epoch_cb = EpochMetricsCallback(
    Xtr=X_train, ytr=y_train_cls,
    Xva=X_val,   yva=y_val_cls,
    n_classes=NUM_CLASSES,
    subsample=EPOCH_EVAL_SUBSAMPLE,
    pred_batch=4096
)

history = model.fit(
    X_train, y_train_oh,
    validation_data=(X_val, y_val_oh),
    epochs=50,
    batch_size=512,
    verbose=1,
    callbacks=[epoch_cb]
)

epochs = list(range(1, len(history.history["loss"]) + 1))
epoch_df = pd.DataFrame({
    "epoch": epochs,
    "train_loss": history.history["loss"],
    "val_loss": history.history.get("val_loss", [np.nan] * len(epochs)),
    "train_accuracy": history.history["accuracy"],
    "val_accuracy": history.history.get("val_accuracy", [np.nan] * len(epochs)),
    "train_mIoU": epoch_cb.train_miou,
    "val_mIoU": epoch_cb.val_miou
})

print("Computing final train/val predictions...")
yhat_train = predict_classes(model, X_train, batch_size=4096)
yhat_val = predict_classes(model, X_val, batch_size=4096)

cm_train = confusion_matrix(y_train_cls, yhat_train, labels=list(range(NUM_CLASSES)))
cm_val = confusion_matrix(y_val_cls, yhat_val, labels=list(range(NUM_CLASSES)))

cm_train_row = row_normalized(cm_train)
cm_train_col = col_normalized(cm_train)

cm_val_row = row_normalized(cm_val)
cm_val_col = col_normalized(cm_val)

train_metrics = confusion_to_metrics(cm_train)
val_metrics = confusion_to_metrics(cm_val)


def final_metrics_df(metrics_dict, split_name: str) -> pd.DataFrame:
    pc = metrics_dict["per_class"]
    df = pd.DataFrame({
        "Split": split_name,
        "Class": CLASS_NAMES,
        "Support": pc["Support"],
        "IoU": pc["IoU"],
        "Precision": pc["Precision"],
        "Recall": pc["Recall"],
        "F1": pc["F1"],
    })

    overall = metrics_dict["overall"]
    df_overall = pd.DataFrame([{
        "Split": split_name,
        "Class": "OVERALL",
        "Support": pc["Support"].sum(),
        "IoU": np.nan,
        "Precision": np.nan,
        "Recall": np.nan,
        "F1": np.nan,
    }])
    df_overall.loc[0, "IoU"] = overall["mIoU"]
    df_overall.loc[0, "Precision"] = np.nan
    df_overall.loc[0, "Recall"] = np.nan
    df_overall.loc[0, "F1"] = np.nan
    return pd.concat([df, df_overall], ignore_index=True)

final_df = pd.concat([
    final_metrics_df(train_metrics, "TRAIN"),
    final_metrics_df(val_metrics, "VAL")
], ignore_index=True)

overall_summary = pd.DataFrame([
    {"Split": "TRAIN", "Metric": "Accuracy", "Value": train_metrics["overall"]["Accuracy"]},
    {"Split": "TRAIN", "Metric": "mIoU",     "Value": train_metrics["overall"]["mIoU"]},
    {"Split": "VAL",   "Metric": "Accuracy", "Value": val_metrics["overall"]["Accuracy"]},
    {"Split": "VAL",   "Metric": "mIoU",     "Value": val_metrics["overall"]["mIoU"]},
])

model.save(MODEL_OUT)
print("Saved model:", MODEL_OUT)

with pd.ExcelWriter(EXCEL_OUT, engine="openpyxl") as writer:

    epoch_df.to_excel(writer, sheet_name="EpochMetrics", index=False)

    wb = writer.book

    ws_cm = wb.create_sheet("ConfusionMatrices")

    start_r = 1
    start_c = 1

    write_block(ws_cm, "TRAIN - Confusion Matrix (Raw)", cm_to_df(cm_train, CLASS_NAMES), start_r, start_c)
    write_block(ws_cm, "TRAIN - Confusion Matrix (Row-Normalized)", cm_to_df(cm_train_row, CLASS_NAMES), start_r, start_c + 10)
    write_block(ws_cm, "TRAIN - Confusion Matrix (Col-Normalized)", cm_to_df(cm_train_col, CLASS_NAMES), start_r, start_c + 20)

    start_r = 20
    write_block(ws_cm, "VAL - Confusion Matrix (Raw)", cm_to_df(cm_val, CLASS_NAMES), start_r, start_c)
    write_block(ws_cm, "VAL - Confusion Matrix (Row-Normalized)", cm_to_df(cm_val_row, CLASS_NAMES), start_r, start_c + 10)
    write_block(ws_cm, "VAL - Confusion Matrix (Col-Normalized)", cm_to_df(cm_val_col, CLASS_NAMES), start_r, start_c + 20)

    ws_f = wb.create_sheet("FinalMetrics")
    ws_f.cell(row=1, column=1, value="Per-class metrics (IoU, Precision, Recall, F1) + Overall row (mIoU in IoU column)").font = Font(bold=True)

    for r_idx, row in enumerate(dataframe_to_rows(final_df, index=False, header=True), start=2):
        for c_idx, val in enumerate(row, start=1):
            ws_f.cell(row=r_idx, column=c_idx, value=val)

    base_row = 2 + len(final_df) + 3
    ws_f.cell(row=base_row, column=1, value="Overall Summary").font = Font(bold=True)
    for r_idx, row in enumerate(dataframe_to_rows(overall_summary, index=False, header=True), start=base_row + 1):
        for c_idx, val in enumerate(row, start=1):
            ws_f.cell(row=r_idx, column=c_idx, value=val)

    writer._save()

print("Saved Excel report:", EXCEL_OUT)

plt.figure(figsize=(12, 4))
plt.subplot(1, 3, 1)
plt.plot(epoch_df["epoch"], epoch_df["train_loss"], label="train")
plt.plot(epoch_df["epoch"], epoch_df["val_loss"], label="val")
plt.title("Loss")
plt.xlabel("Epoch"); plt.legend()

plt.subplot(1, 3, 2)
plt.plot(epoch_df["epoch"], epoch_df["train_accuracy"], label="train")
plt.plot(epoch_df["epoch"], epoch_df["val_accuracy"], label="val")
plt.title("Accuracy")
plt.xlabel("Epoch"); plt.legend()

plt.subplot(1, 3, 3)
plt.plot(epoch_df["epoch"], epoch_df["train_mIoU"], label="train")
plt.plot(epoch_df["epoch"], epoch_df["val_mIoU"], label="val")
plt.title("mIoU")
plt.xlabel("Epoch"); plt.legend()

plt.tight_layout()
plt.show()


def target_value_to_class_index(v: int) -> int:
    if v == 0:
        return 0
    elif v == 60:
        return 1
    elif v == 120:
        return 2
    elif v == 180:
        return 3
    elif v == 255:
        return 4
    else:
        return -1

CLASS_COLORS_RGB = {
    0: (64, 64, 64),
    1: (220, 100, 60),
    2: (255, 222, 120),
    3: (0, 105, 178),
    4: (100, 200, 250),
    -1: (0, 0, 0),
}


def classmap_to_color_rgb(class_map: np.ndarray) -> np.ndarray:
    h, w = class_map.shape
    out = np.zeros((h, w, 3), dtype=np.uint8)
    for cls, col in CLASS_COLORS_RGB.items():
        out[class_map == cls] = col
    return out


def target_image_to_classmap(im_target_rgb: np.ndarray) -> np.ndarray:
    tgt = im_target_rgb[:, :, 0].astype(np.int32)
    h, w = tgt.shape
    class_map = np.full((h, w), -1, dtype=np.int32)

    class_map[tgt == 0] = 0
    class_map[tgt == 60] = 1
    class_map[tgt == 120] = 2
    class_map[tgt == 180] = 3
    class_map[tgt == 255] = 4
    return class_map


def reconstruct_prediction_classmap(
    model: tf.keras.Model,
    im_rgb: np.ndarray,
    k: int,
    batch_size: int = 8192,
    step: int = 1,
) -> np.ndarray:
    h, w, _ = im_rgb.shape
    bias = k // 2

    pred_map = np.full((h, w), -1, dtype=np.int32)

    X_batch = []
    coords = []

    for i in range(0, h - k + 1, step):
        for j in range(0, w - k + 1, step):
            patch = im_rgb[i:i + k, j:j + k, :].astype(np.float32).reshape(-1) / 255.0
            X_batch.append(patch)
            coords.append((i + bias, j + bias))

            if len(X_batch) >= batch_size:
                Xb = np.stack(X_batch, axis=0)
                probs = model.predict(Xb, batch_size=4096, verbose=0)
                yb = np.argmax(probs, axis=1).astype(np.int32)

                for (ci, cj), cls in zip(coords, yb):
                    pred_map[ci, cj] = cls

                X_batch.clear()
                coords.clear()

    if len(X_batch) > 0:
        Xb = np.stack(X_batch, axis=0)
        probs = model.predict(Xb, batch_size=4096, verbose=0)
        yb = np.argmax(probs, axis=1).astype(np.int32)
        for (ci, cj), cls in zip(coords, yb):
            pred_map[ci, cj] = cls

    return pred_map

gt_classmap = target_image_to_classmap(imagen_target_red)
gt_color = classmap_to_color_rgb(gt_classmap)

print("\nReconstructing predicted segmentation image (this may take time)...")
pred_classmap = reconstruct_prediction_classmap(
    model=model,
    im_rgb=imagen_real_red,
    k=kernel_size,
    batch_size=8192,
    step=1
)
pred_color = classmap_to_color_rgb(pred_classmap)

plt.figure(figsize=(18, 6))
plt.subplot(1, 3, 1)
plt.imshow(imagen_real_red)
plt.title("Original Image")
plt.axis("off")

plt.subplot(1, 3, 2)
plt.imshow(gt_color)
plt.title("Target Segmentation (Colorized)")
plt.axis("off")

plt.subplot(1, 3, 3)
plt.imshow(pred_color)
plt.title("Predicted Segmentation (Reconstructed)")
plt.axis("off")

plt.tight_layout()
plt.show()

out_path = "picture.png"
cv2.imwrite(out_path, cv2.cvtColor(pred_color, cv2.COLOR_RGB2BGR))
print("Saved reconstructed segmentation image:", out_path)

from matplotlib.patches import Patch

CLASS_NAMES = {
    4: "Sky",
    3: "Sea",
    1: "Wet Sand",
    2: "Dry Sand",
    0: "Beach Objects"
}

legend_order = [4, 3, 1, 2, 0]
legend_handles = [
    Patch(facecolor=np.array(CLASS_COLORS_RGB[c]) / 255.0, edgecolor="k", label=CLASS_NAMES[c])
    for c in legend_order
]


def save_legend_only_png(handles, out_path="legend.png", ncol=1):
    fig = plt.figure(figsize=(3.2, 2.0), dpi=300)
    fig.legend(handles=handles, loc="center", frameon=True, ncol=ncol)
    plt.axis("off")
    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("Saved legend image:", out_path)

save_legend_only_png(legend_handles, out_path="legend.png", ncol=1)

plt.gcf().legend(
    handles=legend_handles,
    loc="lower center",
    ncol=5,
    frameon=True,
    bbox_to_anchor=(0.5, -0.02)
)

plt.savefig("segmentation_qualitative.png", dpi=300, bbox_inches="tight")
print("Saved qualitative figure: segmentation_qualitative.png")
