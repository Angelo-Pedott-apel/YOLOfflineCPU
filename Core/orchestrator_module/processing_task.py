"""
ProcessingTask
---------------
Representa uma unidade de trabalho dentro da fila de processamento.
Cada task processa uma ou mais imagens com as configurações herdadas da fila principal.

Fluxo:
1. Recebe as configurações globais da fila (modelo, parâmetros YOLO, etc.).
2. Processa todas as imagens associadas à task.
3. Gera e salva os resultados (imagens anotadas, comparativas, JSON, CSV).
"""

import os
import queue
from pathlib import Path
from typing import List

from Core.adapters.image_processor_adapter import ImageProcessorAdapter
from Core.adapters.detector_adapter import DetectorAdapter
from Core.adapters.persistence_adapter import PersistenceAdapter
from Core.app_types.gui_models import YoloConfig, TaskOptions
from Core.app_types.yolo_models import FormatedDetections


class ProcessingTask:
    def __init__(
        self,
        task_id: str,
        image_paths: List[str],
        output_dir: str,
        yolo_config: YoloConfig,
        options: TaskOptions,
        status_queue : queue.Queue,
    ):

        self.task_id = task_id
        self.image_paths = image_paths
        self.output_dir = output_dir
        self.yolo_config = yolo_config
        self.options = options
        self.status_queue = status_queue

        # Adapters
        self.image_adapter = ImageProcessorAdapter()
        self.detector_adapter = DetectorAdapter('')
        self.persistence_adapter = PersistenceAdapter()

        # Saídas
        self.annotated_dir = os.path.join(output_dir, f"task_{task_id}", "annotated")
        self.composite_dir = os.path.join(output_dir, f"task_{task_id}", "composite")
        self.json_dir = os.path.join(output_dir, f"task_{task_id}", "json")
        self.aggregate_dir = os.path.join(output_dir, f"task_{task_id}", "aggregate")

        for d in [self.annotated_dir, self.composite_dir, self.json_dir]:
            os.makedirs(d, exist_ok=True)

        self.detections_summary: List[FormatedDetections] = []

    def run(self):
        """Executa a task completa de detecção e salvamento."""
        print(f"[Task {self.task_id}] Iniciando processamento...")
        all_image_paths = self._expand_image_paths(self.image_paths)
        json_path_list = []
        idx = 0
        for img_path in all_image_paths:
            self.status_queue.put_nowait({
                "event": "TASK_START",
                "current": idx + 1,
                "total": len(all_image_paths),
                "task_id": self.task_id
            })
            np_image = self.image_adapter.load_image_as_np(img_path)
            resized = self.image_adapter.resize(np_image)
            detection = self.detector_adapter.detect_single_np(resized, img_path)
            self.detections_summary.append(detection)

            file_stem = os.path.splitext(os.path.basename(img_path))[0]
            file_stem2 = os.path.splitext(os.path.basename(img_path))[1]

            json_mod = ''
            annotated_mod = file_stem + ".png"
            composite_mod = file_stem + ".png"

            relative_path = Path(img_path).relative_to(Path(self.image_paths[0]))

            if Path(img_path).parent and Path(self.image_paths[0]).is_dir():
                for original_path in(self.annotated_dir,self.composite_dir,self.json_dir):
                    Path.mkdir(Path(os.path.join(original_path, Path(img_path).parent.relative_to(self.image_paths[0]))), exist_ok=True)

                json_mod = Path(img_path).parent.relative_to(self.image_paths[0])
                annotated_mod = str(relative_path).replace(file_stem2, ".png")
                composite_mod = str(relative_path).replace(file_stem2, ".png")



            # Save ind json
            if self.options.get("save_json", False):
                json_out = self.persistence_adapter.save_image_detections(
                    detection.get("file_path"), detection.get("detections"), output_dir= os.path.join(self.json_dir, json_mod),
                )

                json_path_list.append(json_out)
            # Save images
            if self.options.get("save_annotated", False) or self.options.get("save_composite", False):
                annotated = self.image_adapter.annotate_image(resized, detection["detections"], self.yolo_config)
                # Save annotated
                if self.options.get("save_annotated", False):
                    self.image_adapter.save_image(
                        image=annotated,
                        path=os.path.join(self.annotated_dir, annotated_mod),
                    )
                # Save side-by-side
                if self.options.get("save_composite", False):
                    side = self.image_adapter.create_composite(resized, annotated)
                    self.image_adapter.save_image(
                        image=side,
                        path=os.path.join(self.composite_dir, composite_mod)
                    )

        # Save whole task json/csv
        classes = self.detector_adapter.get_model_classes()
        self.persistence_adapter.aggregate_batch_from_jsons(json_path_list,
                                                            export_csv=self.options.get("save_csv", False),
                                                            output_dir=self.aggregate_dir,
                                                            model_classes=classes,)

        self.status_queue.put_nowait({
            "event": "TASK_DONE",
            "task_id": self.task_id
        })
        print(f"[Task {self.task_id}] Processamento concluído.")

    def _expand_image_paths(self, paths: List[str]) -> List[str]:
        """Recebe caminhos de imagens e pastas e retorna a lista completa de imagens."""
        expanded = []
        for p in paths:
            if os.path.isdir(p):
                expanded.extend(self.image_adapter.list_images(p))
            else:
                expanded.append(p)
        return expanded
