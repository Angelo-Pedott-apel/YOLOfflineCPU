import threading
import queue
import time

from Core.orchestrator_module.processing_orchestrator import ProcessingOrchestrator
from Core.app_types.gui_models import QueueDialogOut, TaskDialogOut, StatusEmit


class Controller:

    def __init__(self, view=None):
        self.view = view
        self.status_queue = queue.Queue()
        self.orchestrator = ProcessingOrchestrator(status_queue=self.status_queue)
        self.active_queue = None
        self.active_queue_id = ''

    def start(self):
        """Inicia o polling depois que a view existir."""
        if self.view is None:
            raise RuntimeError("Controller.start() chamado antes de definir a view.")
        self.view.root.after(200, self._poll_status)

    def handle_new_queue(self, data: QueueDialogOut):
        """
        data esperado:
        {
            'model_path': str,
            'conf_thres': float,
            'iou_thres': float,
            'show_labels': bool,
            'show_conf': bool,
            'line_color': Tuple[int, int, int, int],
            'line_thickness': int,
            'output_dir': str
            'device': str
            'imgsz': int
        }
        """
        queue_id = f"queue_{int(time.time())}"

        self.active_queue_id = self.orchestrator.create_queue(
            queue_id=queue_id,
            output_dir=data["output_dir"],
            yolo_config=data["yolo_config"]
        )
        self.active_queue = self.orchestrator.get_queue(self.active_queue_id)

        self.view.set_status(f"Fila ativa: {queue_id}")
        self.view.log_msg(f"Fila criada: {queue_id}")
        self.view.set_queue_created_state()

    def handle_add_task(self, data: TaskDialogOut):
        """
        data esperado:
        {
            'path': str,
            'options': {...}
        }
        """
        if not self.active_queue:
            self.view.log_msg("Erro: tente adicionar task sem fila ativa.")
            return
        task_id = f"task_{int(time.time())}"

        task = self.orchestrator.add_task(
            task_id=task_id,
            image_paths=[data["image_paths"]],
            queue_id=self.active_queue.queue_id,
            options=data["options"]
        )
        self.view.add_task(task_id, data["image_paths"], data["options"])
        self.view.log_msg(f"Task adicionada: {task_id}")

    def handle_start_queue(self):
        if not self.active_queue:
            self.view.log_msg("Erro: iniciar processamento sem fila.")
            return
        if not self.active_queue.tasks:
            self.view.log_msg("Erro: nenhuma task para processar.")
            return

        self.view.set_processing_state()
        self.view.set_status("Executando fila...")

        # Thread para executar fila
        t = threading.Thread(target=self._run_queue_thread, daemon=True)
        t.start()

    def handle_cancel_queue(self):
        # Depende do core suportar cancelamento.
        self.view.log_msg("Cancelamento solicitado (se suportado pelo core).")
        self.status_queue.put({"event": "QUEUE_CANCELLED"})

    def _run_queue_thread(self):
        try:
            # Envia evento de início
            self.status_queue.put({
                "event": "QUEUE_START",
                "queue_id": self.active_queue.queue_id,
                "total": len(self.active_queue.tasks)
            })

            # Execução síncrona (orchestrator decide)
            self.orchestrator.start_queue(self.active_queue_id)

            # Não precisa enviar QUEUE_DONE aqui - o orchestrator já envia

        except Exception as e:
            self.status_queue.put({"event": "QUEUE_ERROR", "error": str(e)})

    def _poll_status(self):
        try:
            while True:
                msg = self.status_queue.get_nowait()
                self._handle_status_msg(msg)
        except queue.Empty:
            pass

        self.view.root.after(200, self._poll_status)

    def _handle_status_msg(self, msg: StatusEmit):
        event = msg.get('event')

        if event == "QUEUE_START":
            self.view.log_msg(f"[Fila] Iniciada: {msg.get('queue_id')}")
            total = msg.get("total", 0)
            self.view.update_progress_fraction(0, total)

        elif event == "QUEUE_PROGRESS":
            completed = msg.get("completed", 0)
            total = msg.get("total", 0)
            self.view.update_progress_fraction(completed, total)
            self.view.log_msg(f"[Fila] Progresso: {completed}/{total}")

        elif event == "QUEUE_DONE":
            self.view.log_msg(f"[Fila] Concluída: {msg.get('queue_id')}")
            self.view.set_status("Pronto")
            self.view.set_idle_state()
            self.active_queue = None
            self.active_queue_id = ''

        elif event == "QUEUE_ERROR":
            self.view.log_msg(f"[Fila][ERRO] {msg.get('error')}")
            self.view.set_status("Erro")
            self.view.set_idle_state()
            self.active_queue = None
            self.active_queue_id = ''

        elif event == "TASK_START":
            tid = msg.get("task_id")
            self.view.update_task_status(tid, "Em execução")
            self.view.log_msg(f"[Task] {tid} iniciada.")

        elif event == "TASK_DONE":
            tid = msg.get("task_id")
            self.view.update_task_status(tid, "Concluída")
            self.view.log_msg(f"[Task] {tid} concluída.")

        elif event == "TASK_ERROR":
            tid = msg.get("task_id")
            self.view.update_task_status(tid, "Erro")
            self.view.log_msg(f"[Task] {tid} ERRO: {msg.get('error')}")

        elif event == "QUEUE_CANCELLED":
            self.view.log_msg("[Fila] Cancelada")
            self.view.set_status("Cancelado")
            self.view.set_idle_state()
            self.active_queue = None
            self.active_queue_id = ''