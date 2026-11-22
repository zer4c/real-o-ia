# Real o IA

Prototipo académico de clasificación REAL/FAKE. Actualmente muestra una CNN entrenada sobre Shutterstock; conserva por separado el modelo k-means original de CIFAKE. La inferencia ocurre en el navegador; no requiere backend ni sube imágenes a un servidor.

## Ejecutar

Requiere Node.js 22.18 o superior y pnpm. Usar **pnpm exclusivamente**.

```sh
pnpm install
pnpm dev
```

Abre la URL local que imprime Vite. La pantalla usa el formato B, inicia en modo oscuro y permite cambiar al modo claro. Primero aparece la carga de imagen y la entrada de 128 × 128; debajo, la tabla de la CNN. El panel de k-means y el acuerdo permanecen ocultos mediante `SHOW_KMEANS = false`, conservando su implementación.

Sube, arrastra o pega con Ctrl+V / Cmd+V una sola imagen JPG, PNG o WebP (hasta 15 MB y 40 megapíxeles). El análisis comienza automáticamente. `Limpiar` descarta la imagen y sus resultados; las métricas generales del test permanecen.

## Modelos incluidos

La CNN actual se extrajo de `real-o-ia-shutterstock-cnn.zip` a `public/models/`. El modelo k-means se conserva de la exportación anterior `real-o-ia-models.zip`. Los ZIP originales se conservan y no son necesarios para servir la aplicación.

| Archivo | Contenido |
| --- | --- |
| `public/models/cnn/model.json` y `.bin` | Arquitectura y pesos de la CNN para TensorFlow.js |
| `public/models/kmeans.json` | Escalador, centroides y asociación de grupos con clases |
| `public/models/metrics.json` | Métricas y protocolo de la CNN Shutterstock registrados en Colab |
| `public/models/kmeans-metrics.json` | Métricas originales de CIFAKE, conservadas por separado |
| `public/models/parity.json` | Entrada RGB de 128 × 128 y puntaje de referencia de la CNN |
| `public/models/kmeans-parity.json` | Entrada de 32 × 32 y referencia original de k-means |

El [notebook incluido](notebooks/real_o_ia.ipynb) corresponde al entrenamiento original de CIFAKE, no al entrenamiento de Shutterstock. Para reemplazar la CNN actual, exporta desde su notebook de Colab y actualiza arquitectura, pesos, métricas y paridad juntos. La aplicación lee el tamaño de entrada de la arquitectura. No renombres ni separes los shards de la CNN. Recarga la aplicación después. Si faltan archivos, se muestran estados pendientes; no se inventan predicciones.

## Comprobar y compilar

```sh
pnpm test
pnpm verify:models
pnpm build
pnpm preview
```

`verify:models` carga los pesos reales con TensorFlow.js en CPU, compara el puntaje de la CNN y las distancias/características de k-means con el caso exportado de Colab y comprueba la liberación de tensores. No entrena modelos ni descarga CIFAKE. `build` comprueba TypeScript y genera `dist/` para hosting estático. Servir por HTTP(S); abrir `index.html` directamente con `file://` no permite cargar los módulos y modelos correctamente.

Se verificaron la compilación, las pruebas de características y la paridad numérica. La revisión visual y las interacciones en un navegador no pudieron verificarse desde el entorno del asistente: la creación de sockets y la apertura del servidor local están bloqueadas.

## Interpretar los resultados

Accuracy y F1 son métricas del **test**, no de la imagen subida. F1 se calcula para FAKE. El puntaje FAKE de la CNN usa umbral 0.5 y no es una probabilidad calibrada. La distancia de k-means es euclídea al centroide asignado, después de escalar las 35 características manuales. Las etiquetas REAL/FAKE de los grupos se asociaron después del ajuste usando únicamente entrenamiento. La coincidencia entre modelos no demuestra autenticidad.

La CNN actual corresponde a `shreyasraghav/shutterstock-dataset-for-ai-vs-human-gen-image`, versión 4. Su exportación registra 63 958 imágenes de entrenamiento, 7 996 de validación y 7 996 de test. Accuracy **99,5248 %**, F1 **0,99524** y ROC AUC **0,99985**. El test es un fold reservado de `train.csv`; el registro agrupa pares adyacentes del manifiesto y entradas RGB idénticas de 128 px. Estos datos proceden de la exportación del usuario; el asistente no ejecutó el entrenamiento.

El k-means conservado corresponde a CIFAKE y obtuvo **52,685 %** de accuracy sobre su test de 20 000 imágenes. Sus métricas están en `kmeans-metrics.json`, no en las métricas de la nueva CNN. Los porcentajes de estos dos modelos no representan una comparación sobre un mismo test. Las métricas de la CNN tampoco establecen detección general de otros generadores o distribuciones.

La entrada de la CNN es RGB de **128 × 128**, con orientación EXIF aplicada y transparencia compuesta sobre blanco. Se redimensiona toda la imagen sin recorte ni márgenes, muestreando centros con NEAREST, y se normaliza a float32 en [0,1]. El tamaño se lee del modelo; la vista previa muestra su entrada real. El modelo k-means conserva su entrada original de 32 × 32 y sus parámetros independientes. Antes de volver a mostrarlo, cargar sus métricas por separado de las de Shutterstock.

El notebook conserva un representante por duplicado byte a byte del train oficial y excluye de entrenamiento archivos idénticos presentes en test, sin consultar etiquetas de test. Después realiza la partición estratificada train/validación. El test oficial permanece intacto. Los recuentos de limpieza están en `split_audit`; SHA-256 no detecta casi duplicados ni imágenes recodificadas.

## Estructura

- `src/App.tsx`: interfaz, temas, carga y estados de inferencia.
- `src/lib/image.ts`: orientación EXIF, composición sobre blanco y muestreo NEAREST centrado al tamaño requerido por la CNN.
- `src/lib/features.ts`: características y asignación al centroide independiente de la CNN.
- `src/lib/models.ts`: carga y validación de artefactos e inferencia TensorFlow.js.
- `scripts/verify-models.mjs`: comprobación reproducible de paridad.
- `notebooks/real_o_ia.ipynb`: entrenamiento, evaluación y exportación en Colab.

## Referencias

- Krizhevsky, A., & Hinton, G. (2009). *Learning multiple layers of features from tiny images*.
- Bird, J. J., & Lotfi, A. (2024). *CIFAKE: Image Classification and Explainable Identification of AI-Generated Synthetic Images*. IEEE Access.
- [Dataset CIFAKE](https://www.kaggle.com/datasets/birdy654/cifake-real-and-ai-generated-synthetic-images).

Este repositorio no incluye el dataset. Las fuentes Newsreader y DM Sans se sirven localmente; sus licencias OFL están en `public/fonts/`.
