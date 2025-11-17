"""
YoloModel
---------
Responsável por carregar, manter e descarregar o modelo YOLO em memória.
Os parâmetros de inferência (confidence, iou, device, etc.) são configurados via .env.

O modelo deve permanecer carregado durante o ciclo de uso do DetectorAdapter.
"""

import os
import logging
from ultralytics import YOLO


class YOLOModel:
    def __init__(self, model_path: str):
        """
        Inicializa o modelo YOLO e carrega suas configurações padrão.

        :param model_path: Caminho para o modelo YOLO (.pt)
        """
        self.logger = logging.getLogger(__name__)
        self.model_path = model_path
        self.model = None

        # Carrega configurações do .env
        self.conf_threshold = float(os.getenv("YOLO_CONFIDENCE", 0.25))
        self.iou_threshold = float(os.getenv("YOLO_IOU", 0.5))
        self.device = os.getenv("YOLO_DEVICE", "cpu")
        self.img_size = int(os.getenv("YOLO_IMAGE_SIZE", 1280))
        self.max_det = 800
        self._load_model()

    def _load_model(self):
        """Carrega o modelo YOLO na memória."""
        try:
            self.logger.info(f"Carregando modelo YOLO de: {self.model_path}")
            self.model = YOLO(self.model_path)
            self.logger.info(
                f"Modelo carregado com sucesso. Dispositivo: {self.device}, "
                f"Confiança padrão: {self.conf_threshold}, IOU: {self.iou_threshold}"
            )
        except Exception as e:
            self.logger.exception(f"Erro ao carregar modelo: {e}")
            raise RuntimeError(f"Falha ao carregar modelo YOLO: {e}")

    def predict(self, image):
        """
        Realiza predição sobre uma imagem utilizando os parâmetros definidos no .env.

        :param image: np.ndarray (BGR)
        :return: resultados brutos do modelo (ultralytics.engine.results.Results)
        """
        if self.model is None:
            raise RuntimeError("Modelo YOLO não carregado.")

        try:
            results = self.model.predict(
                source=image,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                imgsz=self.img_size,
                device=self.device,
                verbose=False,
                max_det=800,
            )
            return results
        except Exception as e:
            self.logger.exception(f"Erro durante predição: {e}")
            raise RuntimeError(f"Falha durante predição: {e}")

    def unload(self):
        """
        Descarrega o modelo da memória (libera GPU/CPU).
        """
        try:
            if self.model is not None:
                self.logger.info("Descarregando modelo YOLO da memória...")
                self.model = None
                self.logger.info("Modelo descarregado com sucesso.")
        except Exception as e:
            self.logger.exception(f"Erro ao descarregar modelo: {e}")
