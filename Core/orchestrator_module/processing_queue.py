import os
import queue
from typing import List, Dict
from Core.orchestrator_module.processing_task import ProcessingTask
from Core.adapters.detector_adapter import DetectorAdapter
from Core.app_types.gui_models import YoloConfig


class ProcessingQueue:
    _active_instance = None  # Controle singleton para evitar múltiplas filas ativas

    def __init__(self, queue_id: str, output_dir: str, yolo_config: YoloConfig, status_queue: queue.Queue):
        if ProcessingQueue._active_instance is not None:
            raise RuntimeError("Já existe uma fila ativa. Finalize-a antes de criar outra.")

        self.queue_id = queue_id
        self.output_dir = output_dir
        self.yolo_config = yolo_config
        self.tasks: List[ProcessingTask] = []
        self._detector = DetectorAdapter(model_path=yolo_config["model_path"])
        self._is_running = False
        self.status_queue = status_queue

        os.makedirs(self.output_dir, exist_ok=True)
        ProcessingQueue._active_instance = self

    def add_task(self, task: ProcessingTask):
        """Adiciona uma nova task à fila."""
        if self._is_running:
            raise RuntimeError("Não é possível adicionar tasks enquanto a fila está em execução.")
        self.tasks.append(task)
        print(f"[Fila {self.queue_id}] Task '{task.task_id}' adicionada com sucesso.")

    def run(self):
        """Executa todas as tasks da fila de forma sequencial."""
        if not self.tasks:
            print(f"[Fila {self.queue_id}] Nenhuma task na fila.")
            return

        print(f"[Fila {self.queue_id}] Iniciando execução ({len(self.tasks)} tasks)...")
        self._is_running = True
        self._detector.load()  # Carrega o modelo uma única vez

        self.status_queue.put({
            "event": "QUEUE_PROGRESS",
            "completed": 0,
            "total": len(self.tasks)
        })
        print(f"[ProcessingQueue] Total de tasks: {len(self.tasks)}")

        for i, task in enumerate(self.tasks, start=1):
            print(f"\n[Fila {self.queue_id}] Executando task {i}/{len(self.tasks)}: {task.task_id}")

            task.detector_adapter = self._detector
            task.run()
            print(f"[Fila {self.queue_id}] Task {task.task_id} concluída.\n")

            self.status_queue.put({
                "event": "QUEUE_PROGRESS",
                "completed": i,
                "total": len(self.tasks)
            })

        self.status_queue.put({
            "event": "QUEUE_PROGRESS",
            "completed": len(self.tasks),
            "total": len(self.tasks)
        })

        self._detector.unload()
        self._is_running = False
        print(f"[Fila {self.queue_id}] Todas as tasks concluídas. Fila encerrada.")

        ProcessingQueue._active_instance = None

    def get_status(self) -> Dict:
        """Retorna um resumo da fila (para GUI ou logs)."""
        return {
            "queue_id": self.queue_id,
            "active": self._is_running,
            "num_tasks": len(self.tasks),
            "tasks": [t.task_id for t in self.tasks],
        }