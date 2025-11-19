"""
DetectorAdapter
---------------
Responsável por realizar inferência de objetos em imagens utilizando YOLO.
Mantém o modelo carregado em memória durante o batch e gera detecções no formato padronizado.

Contrato técnico:
- O modelo é carregado uma única vez via __init__.
- detect() recebe uma imagem em np.ndarray e retorna lista de detecções.
- unload() libera os recursos do modelo.
"""

import logging
from typing import List, Any, Dict

import numpy as np

from Core.orchestrator_module.Interfaces import DetectorInterface
from Core.yolo_module.Detection import Detector
from Core.yolo_module.Data_YOLO import YoloDataFormatter
from Core.app_types.yolo_models import FormatedDetections


class DetectorAdapter(DetectorInterface):
    def __init__(self, model_path: str):
        """
        Inicializa o adaptador de detecção, carregando o modelo YOLO em memória.

        :param model_path: Caminho para o arquivo do modelo YOLO (.pt)
        """
        self.logger = logging.getLogger(__name__)
        self.logger.info("Inicializando DetectorAdapter...")

        try:
            # Carrega modelo e inicializa detector
            self.model_path = model_path
            self.detector = Detector(self.model_path)
            self.data_formatter = YoloDataFormatter()
            self.logger.info("Modelo YOLO carregado com sucesso.")
        except Exception as e:
            self.logger.exception(f"Erro ao carregar modelo: {e}")
            raise RuntimeError(f"Falha ao inicializar YOLO: {e}")

    def detect_single_np(self, image: np.ndarray,path:str) -> FormatedDetections:
        """
        Executa detecção em uma única imagem.

        :param image: Imagem em formato np.ndarray (BGR)
        :return: list[dict] no formato:
                 { "class": str, "conf": float, "bbox": [x1, y1, x2, y2],
                   "yolo_format": [class_index, x_center, y_center, width, height, conf] }
        """
        if self.detector.model is None:
            raise RuntimeError("Modelo não está carregado em memória.")

        try:
            raw_detections = self.detector.detect_image(image)
            formatted_detections = self.data_formatter.format_detection(path,raw_detections)
            return formatted_detections
        except Exception as e:
            self.logger.exception(f"Erro durante detecção: {e}")
            raise RuntimeError(f"Falha ao realizar detecção: {e}")

    def detect_np_list(self, images: List[np.ndarray], paths: List[str]) -> List[dict[str,Any]]:

        detections = []

        for image, path in zip(images, paths):

            detections.append(self.detect_single_np(image, path))

        return detections

    def unload(self):
        """
        Descarrega o modelo da memória e libera recursos.
        Deve ser chamado ao final da sessão.
        """
        try:
            self.detector.unload()
            self.logger.info("Modelo YOLO descarregado com sucesso.")
        except Exception as e:
            self.logger.exception(f"Erro ao descarregar modelo: {e}")

    def load(self):

        try:
            self.detector.load_model()
            self.logger.info("Modelo YOLO carregado com sucesso.")
        except Exception as e:
            self.logger.exception(f"Erro ao carregar modelo: {e}")


    def detections_to_bbox(self,detections:List[dict[str,Any]]) -> List[dict[str,Any]]:
        return self.data_formatter.detections_to_bbox(detections)

    def get_model_classes(self) -> Dict[str, str]:
        return getattr(self.detector.model.model,"names",{''})

