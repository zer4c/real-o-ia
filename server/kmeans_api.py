"""Serve the three supplied predictors on localhost."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", "40000000")

import cv2

from PIL import Image, UnidentifiedImageError
from cnn.predictor import CNNDetector
from dbscan.predictor import DBSCANDetector
from kmeans.predictor import KMeansDetector

ROOT = Path(__file__).parent
DBSCAN_MODE = "hibrido"
MODELS = {
    "/api/cnn": CNNDetector(ROOT / "cnn"),
    "/api/kmeans": KMeansDetector(ROOT / "kmeans"),
    "/api/dbscan": DBSCANDetector(ROOT / "dbscan"),
}
MAX_BYTES = 15 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/api/dbscan":
            self.reply(404, {"error": "Ruta desconocida."})
            return
        try:
            path = ROOT / "dbscan" / f"metricas_{DBSCAN_MODE}.json"
            coverage = float(json.loads(path.read_text(encoding="utf-8"))["cobertura"])
            if not 0 <= coverage <= 1:
                raise ValueError("Cobertura fuera de rango")
        except (OSError, ValueError, TypeError, KeyError):
            self.reply(503, {"error": "La cobertura de test no está disponible."})
            return
        self.reply(200, {"cobertura": coverage})

    def do_POST(self):
        model = MODELS.get(self.path)
        if model is None:
            self.reply(404, {"error": "Ruta desconocida."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_BYTES:
            self.reply(400, {"error": "Envía una imagen de hasta 15 MB."})
            return
        if self.headers.get_content_type() not in {"image/jpeg", "image/png", "image/webp"}:
            self.reply(415, {"error": "Selecciona una imagen JPG, PNG o WebP."})
            return
        data = self.rfile.read(length)
        if len(data) != length:
            self.reply(400, {"error": "La imagen llegó incompleta."})
            return
        try:
            with TemporaryDirectory() as directory:
                image = Path(directory) / "input"
                image.write_bytes(data)
                with Image.open(image) as source:
                    if source.width * source.height > 40_000_000:
                        self.reply(422, {"error": "La imagen supera 40 megapíxeles."})
                        return
                result = model.predecir(image)
                if self.path == "/api/dbscan":
                    result = result[DBSCAN_MODE]
        except (FileNotFoundError, UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, cv2.error):
            self.reply(422, {"error": "El modelo no pudo procesar la imagen."})
            return
        self.reply(200, result)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
