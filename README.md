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