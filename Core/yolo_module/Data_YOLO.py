"""
YoloData
--------
Responsável por transformar os resultados de detecção do YOLO
em estruturas de dados padronizadas e persistíveis (JSON-ready).

Funções principais:
- Normalização das detecções.
- Geração de metadados do batch.
- Criação de estrutura de resultados compatível com o PersistenceAdapter.
"""

import json
import time
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, UTC

from Core.app_types.yolo_models import FormatedDetections, Detection


class YoloDataFormatter:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def format_detection(self, image_path: str, detections: Dict[str, Any]) -> FormatedDetections:
        """
        Estrutura as detecções de uma única imagem em formato padronizado.

        :param image_path: Caminho da imagem original.
        :param detections: Lista de detecções produzidas pelo Detector.
        :return: Dicionário com informações estruturadas.
        """
        formatted : FormatedDetections = {
            "file_path": image_path,
            "timestamp": str(datetime.now(UTC).isoformat()),
            "num_detections": len(detections),
            "detections": []
        }

        for det in detections:
            try:
                formatted_detection = Detection(class_name=det["class"],
                                                conf=float(det["conf"]),
                                                bbox_xyxy=det["bbox_xyxy"])
                formatted["detections"].append(formatted_detection)
            except Exception as e:
                self.logger.exception(f"Erro ao formatar detecção individual: {e}")

        return formatted

    def create_batch_metadata(self,
                              image_results: List[Dict[str, Any]],
                              errors: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Gera metadados de um batch completo de detecção.

        :param image_results: Lista de dicionários (resultados de imagens)
        :param errors: Lista opcional de erros ocorridos
        :return: Dicionário de metadados resumidos
        """
        total_images = len(image_results)
        total_detections = sum(img["num_detections"] for img in image_results)
        avg_detections = round(total_detections / total_images, 2) if total_images > 0 else 0

        metadata = {
            "batch_id": f"batch_{int(time.time())}",
            "timestamp": datetime.now(UTC).isoformat(),
            "summary": {
                "total_images": total_images,
                "total_detections": total_detections,
                "avg_detections_per_image": avg_detections
            },
            "results": image_results,
            "errors": errors or []
        }

        self.logger.info(
            f"Metadados de batch gerados: {total_images} imagens, {total_detections} detecções totais."
        )
        return metadata

    # ---------------------------------------------------------------
    # 🔹 Serialização para JSON
    # ---------------------------------------------------------------
    def to_json(self, metadata: Dict[str, Any], indent: Optional[int] = 2) -> str:
        """
        Serializa o dicionário de metadados para JSON.

        :param metadata: Dicionário com os dados estruturados.
        :param indent: Identação para leitura humana.
        :return: String JSON formatada.
        """
        try:
            json_str = json.dumps(metadata, indent=indent, ensure_ascii=False)
            return json_str
        except Exception as e:
            self.logger.exception(f"Erro ao serializar metadados para JSON: {e}")
            raise RuntimeError(f"Falha ao converter para JSON: {e}")


    def detections_to_bbox(self, detections: Dict[str,Dict[str, Any]]) -> List[List[float]]:
        bboxes = []
        detection = detections["detections"]

        for det in detection:
            bboxes.append(det)
        return bboxes
