# Real o IA

Compara las predicciones de una CNN, k-means y DBSCAN. Los tres modelos procesan las imágenes en el servicio Python.

## Ejecutar localmente

Usa Node.js 22.18 o superior, pnpm y Python 3.13. Desde la raíz del repo:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r server/requirements.txt
.venv/bin/python server/kmeans_api.py
```

En otra terminal:

```sh
pnpm install
pnpm dev
```

Abre la URL de Vite. Sube, arrastra o pega una imagen JPG, PNG o WebP de hasta 15 MB. La página muestra la entrada de 256 × 256 que recibió la CNN y las tres predicciones. El servicio procesa los archivos en directorios temporales.

En producción, ejecuta el servicio Python y redirige `POST /api/cnn`, `POST /api/kmeans` y `POST /api/dbscan` a `127.0.0.1:8000` desde el servidor que sirve `dist/`. Vite usa ese proxy en desarrollo y en `pnpm preview`.

## Exportaciones activas

| Modelo | Archivos | Fuente de entrenamiento |
| --- | --- | --- |
| CNN v4.5 | `server/cnn/` | `notebooks/CNN_fix_v4.ipynb` |
| K-means v2 | `server/kmeans/` | `notebooks/real_fake_k_means.py` |
| DBSCAN v2 | `server/dbscan/` | `notebooks/real_fake_dbscan_v4_256.py` |

El archivo `best_model_real_vs_ai_v4.5.pth.zip` es el contenedor del checkpoint de PyTorch. Se conserva intacto como `.pth` para `torch.load`. La CNN usa el preprocesamiento de inferencia del notebook y las clases ordenadas por ImageFolder (`FAKE`, `REAL`). La vista usa el umbral de incertidumbre de 0,65 del notebook. Accuracy de test reportada en el notebook: 88,98 %.

K-means aplica el umbral de su exportación. DBSCAN usa el modo híbrido, que combina agrupamiento no supervisado con un voto supervisado de vecinos. Devuelve «Indeterminado» cuando la imagen queda fuera del radio aceptado. La cobertura de test de esta variante es 100 %. Los puntajes de clustering no son probabilidades calibradas. El acuerdo solo se calcula si los tres dan una clasificación. Carga archivos joblib únicamente de fuentes confiables.

`public/models/` y `notebooks/real_o_ia.ipynb` conservan las versiones anteriores. `pnpm verify:models` comprueba esas exportaciones históricas. Compila el frontend actual con `pnpm build`.
