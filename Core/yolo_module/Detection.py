"""
Detector
--------
Responsável por realizar a inferência em imagens individuais ou em lotes,
utilizando o YoloModel já carregado.

Saída padronizada:
[
    {
        "class": str,
        "conf": float,
        "bbox_xyxy": [x1, y1, x2, y2],
        "bbox_yolo": [class_idx, x_center, y_center, width, height, confidence]
    },
    ...
]
"""

import time
import logging
import numpy as np
from typing import List, Dict, Union, Any
from .Model import YOLOModel
from .Data_YOLO import YoloDataFormatter
from ..app_types.yolo_models import Detection


class Detector:
    def __init__(self, model_path: str):
        """
        Inicializa o detector, carregando o modelo YOLO.

        :param model_path: Caminho para o modelo YOLO (.pt)
        """
        self.logger = logging.getLogger(__name__)
        self.model_path = model_path
        self.model = None
        self.data_processor = YoloDataFormatter()

    def load_model(self):
        """Carrega o modelo YOLO via YoloModel."""
        try:
            self.model = YOLOModel(self.model_path)
            self.logger.info("Modelo YOLO inicializado com sucesso.")
        except Exception as e:
            self.logger.exception(f"Erro ao inicializar modelo: {e}")
            raise RuntimeError(f"Erro ao inicializar modelo: {e}")

    def _extract_detections(self, results) -> Dict[str, Any]:
        """Transforma as detecções do YOLO em dicionários estruturados."""
        detections = []
        try:
            boxes = results[0].boxes
            for box in boxes:
                cls_idx = int(box.cls)
                conf = float(box.conf)
                xyxy = box.xyxy[0].tolist()

                detections.append({
                    "class": results[0].names[cls_idx],
                    "conf": conf,
                    "bbox_xyxy": xyxy
                })
        except Exception as e:
            self.logger.exception(f"Erro ao extrair detecções: {e}")
        return detections

    def detect_image(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Executa a detecção em uma única imagem.

        :param image: np.ndarray (BGR)
        :return: lista de detecções no formato padronizado
        """
        if self.model is None:
            raise RuntimeError("Modelo YOLO não carregado para detecção.")

        start = time.time()
        try:
            results = self.model.predict(image)
            detections = self._extract_detections(results)
            elapsed = round(time.time() - start, 3)
            self.logger.info(f"Detecção concluída: {len(detections)} objetos em {elapsed}s")
            return detections
        except Exception as e:
            self.logger.exception(f"Erro na detecção da imagem: {e}")
            raise RuntimeError(f"Falha na detecção da imagem: {e}")

    def detect_batch(self, images: List[np.ndarray]) -> List[List[Dict]]:
        """
        Executa detecção em múltiplas imagens sequencialmente.

        :param images: lista de imagens np.ndarray
        :return: lista de listas de detecções
        """
        batch_results = []
        self.logger.info(f"Iniciando detecção sequencial em {len(images)} imagens...")

        for idx, image in enumerate(images, start=1):
            try:
                detections = self.detect_image(image)
                batch_results.append(detections)
                self.logger.debug(f"Imagem {idx}/{len(images)} processada.")
            except Exception as e:
                self.logger.error(f"Erro ao processar imagem {idx}: {e}")
                batch_results.append([])  # mantém índice mesmo em erro

        return batch_results

    def unload(self):
        """Descarrega o modelo YOLO da memória."""
        if self.model:
            self.model.unload()
            self.model = None
            self.logger.info("Modelo YOLO descarregado pelo Detector.")
