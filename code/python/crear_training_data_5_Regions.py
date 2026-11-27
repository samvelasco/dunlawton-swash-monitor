import cv2
import matplotlib.pyplot as plt
import numpy as np
import os

plt.close('all')

imagen_target = cv2.imread('TARGET_imagen_1Min_V2_21050.png')
imagen_target_1 = cv2.cvtColor(imagen_target, cv2.COLOR_BGR2RGB)
imagen_target = cv2.imread('TARGET_imagen_1Min_V2_21150.png')
imagen_target_2 = cv2.cvtColor(imagen_target, cv2.COLOR_BGR2RGB)

imagen_real = cv2.imread('imagen_1Min_V2_21050.png')
imagen_real_1 = cv2.cvtColor(imagen_real, cv2.COLOR_BGR2RGB)
imagen_real = cv2.imread('imagen_1Min_V2_21150.png')
imagen_real_2 = cv2.cvtColor(imagen_real, cv2.COLOR_BGR2RGB)

imagen_target = np.hstack((imagen_target_1, imagen_target_2))
imagen_real = np.hstack((imagen_real_1, imagen_real_2))
imagen_real_red=imagen_real

alto, ancho, canales = imagen_target.shape
print(f'Dimensiones de la imagen: {ancho} x {alto} píxeles, {canales} canales')

alto_redimensionado = alto // 4
ancho_redimensionado = ancho // 4
imagen_target_red = cv2.resize(imagen_target, (ancho_redimensionado, alto_redimensionado),interpolation=cv2.INTER_NEAREST)
imagen_real_red = cv2.resize(imagen_real, (ancho_redimensionado, alto_redimensionado),cv2.INTER_NEAREST)

plt.figure(1, figsize=(10, 5))

plt.subplot(1, 2, 1)
plt.imshow(imagen_real_red)
plt.title('Imagen Original')

plt.subplot(1, 2, 2)
plt.imshow(imagen_target_red)
plt.title('Imagen Target')

plt.tight_layout()
plt.show()

kernel_size=9
kernel_bias=kernel_size//2
target=cv2.cvtColor(imagen_target_red, cv2.COLOR_RGB2GRAY)

inputs=np.zeros([906648,kernel_size*kernel_size*3])
targets=np.zeros([906648,5])

print('processing')
cont=0

alto=alto_redimensionado
ancho=ancho_redimensionado

for i in range(0,alto-kernel_size):
    for j in range (0,ancho-kernel_size):
        if target[i+kernel_bias,j+kernel_bias]==255:
            for n in range(0,3):
                inputs[cont,:]=imagen_real_red[i:i+kernel_size,j:j+kernel_size,:].ravel()
                targets[cont,0]=1
                cont=cont+1
        elif target[i+kernel_bias,j+kernel_bias]==180:
            for n in range(0,2):
                inputs[cont,:]=imagen_real_red[i:i+kernel_size,j:j+kernel_size,:].ravel()
                targets[cont,1]=1
                cont=cont+1
        elif target[i+kernel_bias,j+kernel_bias]==120:
            for n in range(0,4):
                inputs[cont,:]=imagen_real_red[i:i+kernel_size,j:j+kernel_size,:].ravel()
                targets[cont,2]=1
                cont=cont+1
        elif target[i+kernel_bias,j+kernel_bias]==60:
            for n in range(0,1):
                inputs[cont,:]=imagen_real_red[i:i+kernel_size,j:j+kernel_size,:].ravel()
                targets[cont,3]=1
                cont=cont+1
        else:
            for n in range(0,4):
                inputs[cont,:]=imagen_real_red[i:i+kernel_size,j:j+kernel_size,:].ravel()
                targets[cont,4]=1
                cont=cont+1

sumas=np.sum(targets,axis=0)
print(sumas)
xx=input('Stop')

import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense
from tensorflow.keras.optimizers import Adam
import numpy as np

model = Sequential()
model.add(Dense(256, input_dim=inputs.shape[1], activation='relu'))
model.add(Dense(256, activation='relu'))
model.add(Dense(128, activation='relu'))

model.add(Dense(64, activation='relu'))
model.add(Dense(32, activation='relu'))
model.add(Dense(5, activation='softmax'))

model.compile(optimizer=Adam(learning_rate=0.001),
              loss='categorical_crossentropy',
              metrics=['accuracy'])

history =model.fit(inputs, targets, epochs=50, batch_size=3000, verbose=1)

plt.figure(4,figsize=(12, 4))

plt.subplot(1, 2, 1)
plt.plot(history.history['loss'], label='Pérdida')
plt.xlabel('Épocas')
plt.ylabel('Pérdida')
plt.title('Pérdida durante el entrenamiento')
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history['accuracy'], label='Precisión')
plt.xlabel('Épocas')
plt.ylabel('Precisión')
plt.title('Precisión durante el entrenamiento')
plt.legend()

plt.tight_layout()
plt.show()

loss, accuracy = model.evaluate(inputs, targets)
print(f'Pérdida: {loss}, Precisión: {accuracy}')

predicciones = model.predict(inputs)
predicciones_clases = np.argmax(predicciones, axis=1)
targets_clases = np.argmax(targets, axis=1)

from sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay
matriz_confusion = confusion_matrix(targets_clases, predicciones_clases)
print('Matriz de Confusión:')
print(matriz_confusion)

disp = ConfusionMatrixDisplay(confusion_matrix=matriz_confusion,
                              display_labels=['Clase 1', 'Clase 2', 'Clase 3','Clase 4', 'Clase 5'])
disp.plot(cmap=plt.cm.Blues)
plt.show()

modelo_guardado= 'modelo_mlp_clasificacion_5Cat_K9_256_256_128_64_32_5.h5'
model.save(modelo_guardado)
print(f'Modelo guardado como {modelo_guardado}')
