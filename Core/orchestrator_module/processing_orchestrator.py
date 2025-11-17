
from typing import Callable, Dict, List, Optional, Any
import threading
import uuid
import time
import queue as pyqueue
import traceback

from Core.orchestrator_module.processing_queue import ProcessingQueue
from Core.orchestrator_module.processing_task import ProcessingTask
from Core.app_types.gui_models import YoloConfig, TaskOptions, StatusEmit

# Types
LogCallback = Callable[[Dict[str, Any]], None]
TaskCallback = Callable[[str, Dict[str, Any]], None]


class ProcessingOrchestrator:
    """
    orchestrator_module que controla criação, execução e monitoramento de filas de processamento.

    API pública principal:
        - create_queue()
        - add_task()
        - start_queue()
        - stop_queue()
        - get_queue_status()
        - list_queues()
    """

    def __init__(self, status_queue: Optional[pyqueue.Queue] = None):
        self._queues: Dict[str, ProcessingQueue] = {}
        self._threads: Dict[str, threading.Thread] = {}

        self._on_log: Optional[LogCallback] = None
        self._on_task_complete: Optional[TaskCallback] = None
        self._on_queue_complete: Optional[Callable[[str, Dict[str, Any]], None]] = None

        self.status_queue: pyqueue.Queue = status_queue or pyqueue.Queue()

    # -----------------------
    # YOLO config validation
    # -----------------------
    def _validate_and_normalize_yolo_config(self, cfg: YoloConfig) -> YoloConfig:
        if not cfg or not isinstance(cfg, dict):
            raise ValueError("yolo_config deve ser um dicionário.")

        if not cfg.get("model_path"):
            raise ValueError("yolo_config precisa conter 'model_path'.")

        return {
            "model_path": cfg["model_path"],
            "conf_thres": float(cfg.get("conf_thres", 0.20)),
            "iou_thres": float(cfg.get("iou_thres", 0.5)),
            "show_labels": bool(cfg.get("show_labels", True)),
            "show_conf": bool(cfg.get("show_conf", True)),
            "line_color": cfg.get("line_color", (0,102,255)),
            "line_thickness": int(cfg.get("line_thickness", 1)),
            "device": cfg.get("device", "cpu"),
            "imgsz": int(cfg.get("imgsz", 1280)),
        }

    # -----------------------
    # Queue lifecycle
    # -----------------------
    def create_queue(self, queue_id: Optional[str], output_dir: str, yolo_config: YoloConfig) -> str:

        cfg = self._validate_and_normalize_yolo_config(yolo_config)

        qid = queue_id or f"queue_{uuid.uuid4().hex[:8]}"

        if any(getattr(q, "_is_running", False) for q in self._queues.values()):
            raise RuntimeError("Já existe uma fila ativa. Finalize-a antes de criar outra.")

        q = ProcessingQueue(
            queue_id=qid,
            output_dir=output_dir,
            yolo_config=cfg,
            status_queue=self.status_queue
        )
        self._queues[qid] = q

        self._emit_log(qid, "INFO", "queue_created", {"output_dir": output_dir})
        return qid

    def list_queues(self) -> List[str]:
        return list(self._queues.keys())

    def get_queue(self, queue_id: str) -> Optional[ProcessingQueue]:
        return self._queues.get(queue_id)

    def get_queue_status(self, queue_id: str) -> Dict[str, Any]:
        q = self.get_queue(queue_id)
        if q is None:
            return {"queue_id": queue_id, "active": False, "message": "not_found"}

        try:
            status = q.get_status()
            status["_registered"] = True
            return status
        except Exception:
            return {
                "queue_id": queue_id,
                "active": getattr(q, "_is_running", False),
                "num_tasks": len(q.tasks)
            }

    # -----------------------
    # Tasks
    # -----------------------
    def add_task(
        self,
        queue_id: str,
        task_id: Optional[str],
        image_paths: List[str],
        options: TaskOptions,
    ) -> str:

        q = self.get_queue(queue_id)
        if q is None:
            raise RuntimeError(f"Fila '{queue_id}' não encontrada.")

        if getattr(q, "_is_running", False):
            raise RuntimeError("Não é possível adicionar tasks enquanto a fila está rodando.")

        tid = task_id or f"task_{len(q.tasks)+1}_{int(time.time())}"

        task = ProcessingTask(
            task_id=tid,
            image_paths=image_paths,
            output_dir=q.output_dir,
            yolo_config=q.yolo_config,
            options=options,
            status_queue=self.status_queue,
        )

        q.add_task(task)
        self._emit_log(queue_id, "INFO", "task_added", {"task_id": tid})
        return tid

    # -----------------------
    # Execução em thread
    # -----------------------
    def start_queue(
        self,
        queue_id: str,
        on_log: Optional[LogCallback] = None,
        on_task_complete: Optional[TaskCallback] = None,
        on_queue_complete: Optional[Callable[[str, Dict[str, Any]], None]] = None,
    ):

        q = self.get_queue(queue_id)
        if q is None:
            raise RuntimeError(f"Fila '{queue_id}' não encontrada.")

        if getattr(q, "_is_running", False):
            raise RuntimeError("Fila já está rodando.")

        # registrar callbacks desta execução
        self._on_log = on_log or self._on_log
        self._on_task_complete = on_task_complete or self._on_task_complete
        self._on_queue_complete = on_queue_complete or self._on_queue_complete

        # wrap dos tasks para emitir eventos
        for t in q.tasks:
            self._wrap_task_run(queue_id, t)

        thr = threading.Thread(
            target=self._run_queue_thread,
            args=(queue_id,),
            daemon=True,
            name=f"queue_runner_{queue_id}",
        )
        self._threads[queue_id] = thr
        thr.start()

        self._emit_log(queue_id, "INFO", "queue_started", {"num_tasks": len(q.tasks)})

    def _run_queue_thread(self, queue_id: str):
        q = self.get_queue(queue_id)
        if q is None:
            return

        try:
            print(f"[orchestrator_module] Iniciando fila {queue_id}")
            q.run()

            self._emit_status({"event": "QUEUE_DONE", "queue_id": queue_id})
            print(f"[orchestrator_module] Fila {queue_id} concluída")

            if self._on_queue_complete:
                try:
                    self._on_queue_complete(queue_id, {"num_tasks": len(q.tasks)})
                except Exception:
                    pass

            self._emit_log(queue_id, "INFO", "queue_finished", {"num_tasks": len(q.tasks)})

        except Exception as e:
            tb = traceback.format_exc()
            self._emit_log(queue_id, "ERROR", "queue_crashed", {"error": str(e), "traceback": tb})
            self._emit_status({"event": "QUEUE_ERROR",
                               "queue_id": queue_id,
                               "error": str(e)})

        finally:
            self._threads.pop(queue_id, None)

    # -----------------------
    # Stop (best-effort)
    # -----------------------
    def stop_queue(self, queue_id: str) -> bool:
        q = self.get_queue(queue_id)
        if q is None:
            return False

        try:
            if hasattr(q, "stop") and callable(getattr(q, "stop")):
                q.stop()
                self._emit_log(queue_id, "INFO", "stop_called", {})
                return True
            else:
                setattr(q, "_is_running", False)
                self._emit_log(
                    queue_id,
                    "WARN",
                    "stop_best_effort",
                    {"note": "Core precisa oferecer stop() cooperativo."},
                )
                return True
        except Exception as e:
            self._emit_log(queue_id, "ERROR", "stop_failed", {"error": str(e)})
            return False

    # -----------------------
    # Wrappers
    # -----------------------
    def _wrap_task_run(self, queue_id: str, task: ProcessingTask):
        original_run = getattr(task, "run", None)
        if not original_run:
            return

        orchestrator = self

        def wrapped():
            orchestrator._emit_status({
                "event": "TASK_START",
                "queue_id": queue_id,
                "task_id": task.task_id
            })
            orchestrator._emit_log(queue_id, "INFO", "task_start", {"task_id": task.task_id})

            try:
                original_run()

                orchestrator._emit_status({
                    "event": "TASK_DONE",
                    "queue_id": queue_id,
                    "task_id": task.task_id
                })
                orchestrator._emit_log(queue_id, "INFO", "task_done", {"task_id": task.task_id})

                if orchestrator._on_task_complete:
                    orchestrator._on_task_complete(task.task_id, {"status": "done"})

            except Exception as e:
                tb = traceback.format_exc()
                orchestrator._emit_status({
                    "event": "TASK_ERROR",
                    "queue_id": queue_id,
                    "task_id": task.task_id,
                    "error": str(e)
                })
                orchestrator._emit_log(queue_id, "ERROR", "task_error", {
                    "task_id": task.task_id,
                    "error": str(e),
                    "traceback": tb
                })
                raise

        task.run = wrapped  # monkeypatch

    # -----------------------
    # Emitters
    # -----------------------
    def _emit_log(self, queue_id: str, level: str, event: str, payload: Optional[Dict[str, Any]] = None):
        msg = {
            "queue_id": queue_id,
            "level": level,
            "event": event,
            "payload": payload or {},
            "timestamp": time.time(),
        }

        if self._on_log:
            try:
                self._on_log(msg)
            except Exception:
                pass

        try:
            self.status_queue.put_nowait(msg)
        except Exception:
            pass

    def _emit_status(self, obj: StatusEmit):
        try:
            self.status_queue.put_nowait(obj)
        except Exception as e:
            print(f"[orchestrator_module] Erro ao emitir status: {e}")