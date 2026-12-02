from pathlib import Path
from typing import Dict, Tuple, Union
import cv2
import joblib
import numpy as np


class KMeansDetector:
    """Modulo ligero de inferencia para clasificacion Real vs IA mediante K-Means Esferico."""

    def __init__(self, directorio_modelo: Union[str, Path] = ".") -> None:
        base = Path(directorio_modelo)
        prep = joblib.load(base / "preprocesador_final.joblib")
        self.scaler = prep["scaler"]
        self.pca = prep["pca"]

        datos_modelo = np.load(base / "modelo_kmeans_final.npz")
        self.centroides = datos_modelo["centroides"]
        clases_cluster = datos_modelo["clases_cluster"]
        self.mapa_clases = {i: int(c) for i, c in enumerate(clases_cluster)}

    @staticmethod
    def _normalizar_l2(X: np.ndarray) -> np.ndarray:
        normas = np.linalg.norm(X, axis=1, keepdims=True) + 1e-8
        return X / normas

    def _calcular_distancias(self, X: np.ndarray) -> np.ndarray:
        x_sq = np.sum(X ** 2, axis=1, keepdims=True)
        c_sq = np.sum(self.centroides ** 2, axis=1)
        dist_sq = np.maximum(x_sq + c_sq - 2.0 * np.dot(X, self.centroides.T), 0.0)
        return np.sqrt(dist_sq)

    def _predict_proba_vectores(self, X_pca: np.ndarray) -> np.ndarray:
        X_norm = self._normalizar_l2(X_pca)
        distancias = self._calcular_distancias(X_norm)
        similitud = 1.0 / (distancias + 1e-8)

        peso_fake = np.zeros(len(X_norm), dtype=np.float32)
        peso_total = np.sum(similitud, axis=1)

        for c, clase in self.mapa_clases.items():
            if clase == 1:
                peso_fake += similitud[:, c]

        return peso_fake / (peso_total + 1e-8)

    @staticmethod
    def _extraer_vector(img_bgr_32: np.ndarray) -> np.ndarray:
        gris = cv2.cvtColor(img_bgr_32, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0

        fft = np.fft.fftshift(np.fft.fft2(gris))
        magnitud = np.log1p(np.abs(fft)).flatten()

        suavizada = cv2.GaussianBlur(gris, (3, 3), 0)
        ruido = np.abs(gris - suavizada).flatten()

        hsv = cv2.cvtColor(img_bgr_32, cv2.COLOR_BGR2HSV).astype(np.float32)
        stats_color = np.concatenate([hsv.mean(axis=(0, 1)), hsv.std(axis=(0, 1))])

        return np.concatenate([magnitud, ruido, stats_color]).astype(np.float32)

    def predecir(self, ruta_imagen: Union[str, Path]) -> Dict[str, Union[str, float, Tuple[int, int]]]:
        img_bgr = cv2.imread(str(ruta_imagen))
        if img_bgr is None:
            raise FileNotFoundError(f"No se pudo leer la imagen: {ruta_imagen}")

        alto, ancho = img_bgr.shape[:2]
        vista_global = cv2.resize(img_bgr, (32, 32), interpolation=cv2.INTER_CUBIC)
        vistas = [vista_global]
        pesos = [1.0]

        if alto >= 64 and ancho >= 64:
            my, mx = int(alto * 0.125), int(ancho * 0.125)
            recorte = img_bgr[my : alto - my, mx : ancho - mx]
            vistas.append(cv2.resize(recorte, (32, 32), interpolation=cv2.INTER_CUBIC))
            pesos = [0.70, 0.30]

        vectores = np.array([self._extraer_vector(v) for v in vistas], dtype=np.float32)
        vectores_pca = self.pca.transform(self.scaler.transform(vectores)).astype(np.float32)

        probs_fake = self._predict_proba_vectores(vectores_pca)
        prob_fake = float(np.average(probs_fake, weights=pesos))
        es_fake = prob_fake >= 0.5

        return {
            "resolucion_original": (ancho, alto),
            "prediccion": "FAKE" if es_fake else "REAL",
            "probabilidad_ia": round(prob_fake * 100.0, 2),
            "probabilidad_real": round((1.0 - prob_fake) * 100.0, 2),
        }


# Ejemplo de uso en backend:
# detector = KMeansDetector(".")
# resultado = detector.predecir("ruta/a/imagen.jpg")
