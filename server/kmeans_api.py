"""Serve the supplied k-means predictor on localhost."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", "40000000")

import cv2

from kmeans.predictor import KMeansDetector

MODEL = KMeansDetector(Path(__file__).parent / "kmeans")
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

    def do_POST(self):
        if self.path != "/api/kmeans":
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
                result = MODEL.predecir(image)
        except (FileNotFoundError, cv2.error):
            self.reply(422, {"error": "K-means no pudo abrir la imagen."})
            return
        self.reply(200, result)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
