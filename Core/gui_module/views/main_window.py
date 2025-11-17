import tkinter as tk
from tkinter import ttk

from .widgets.task_table import TaskTable
from .widgets.log_widget import LogWidget
from .widgets.progress_panel import ProgressPanel
from .dialogs.queue_dialog import QueueDialog
from .dialogs.task_dialog import TaskDialog


class MainWindow(ttk.Frame):
    """
    Janela principal da aplicação.

    Responsabilidades:
    - Montar a UI
    - Criar diálogos e repassar seus dados ao controller
    - Expor callbacks para o controller (on_new_queue, on_add_task, on_start, on_cancel)

    NÃO contém regras de negócio.
    """

    def __init__(self, root, controller):
        super().__init__(root)
        self.root = root
        self.controller = controller

        self.pack(fill=tk.BOTH, expand=True)
        self._build_ui()

    # ------------------------------------------------------------
    # UI
    # ------------------------------------------------------------
    def _build_ui(self):
        self.root.title("Batch Detector - Modular GUI")
        self.root.geometry("980x640")

        # Top bar -------------------------------------------------
        top = ttk.Frame(self)
        top.pack(side=tk.TOP, fill=tk.X, padx=6, pady=6)

        self.btn_new_queue = ttk.Button(top, text="Nova Fila", command=self._on_new_queue)
        self.btn_add_task = ttk.Button(top, text="Adicionar Task", state=tk.DISABLED, command=self._on_add_task)
        self.btn_start = ttk.Button(top, text="Processar Fila", state=tk.DISABLED, command=self._on_start)
        self.btn_cancel = ttk.Button(top, text="Cancelar Fila", state=tk.DISABLED, command=self._on_cancel)

        self.btn_new_queue.pack(side=tk.LEFT, padx=4)
        self.btn_add_task.pack(side=tk.LEFT, padx=4)
        self.btn_start.pack(side=tk.LEFT, padx=4)
        self.btn_cancel.pack(side=tk.LEFT, padx=4)

        # Middle --------------------------------------------------
        mid = ttk.Frame(self)
        mid.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        # Left: task table
        left = ttk.LabelFrame(mid, text="Tasks")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        self.task_table = TaskTable(left)
        self.task_table.pack(fill=tk.BOTH, expand=True)

        # Right: progress + logs
        right = ttk.Frame(mid)
        right.pack(side=tk.RIGHT, fill=tk.Y)

        self.progress = ProgressPanel(right)
        self.progress.pack(fill=tk.X, padx=4, pady=4)

        log_frame = ttk.LabelFrame(right, text="Logs")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.log = LogWidget(log_frame)
        self.log.pack(fill=tk.BOTH, expand=True)

        # Bottom status bar --------------------------------------
        self.status_var = tk.StringVar(value="Pronto")
        status = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status.pack(side=tk.BOTTOM, fill=tk.X)

    # ------------------------------------------------------------
    # Public API (usado pelo Controller)
    # ------------------------------------------------------------
    def set_status(self, text: str):
        self.status_var.set(text)

    def log_msg(self, msg: str):
        self.log.append(msg)

    def add_task(self, task_id, paths, options):
        self.task_table.add_task(task_id, paths, options)

    def update_task_status(self, task_id, status):
        self.task_table.set_status(task_id, status)

    def update_progress_fraction(self, completed, total):
        self.progress.update_fraction(completed, total)

    # ------------------------------------------------------------
    # Button callbacks
    # ------------------------------------------------------------
    def _on_new_queue(self):
        data = QueueDialog(self.root).show()
        if data:
            self.controller.handle_new_queue(data)

    def _on_add_task(self):
        data = TaskDialog(self.root).show()
        if data:
            self.controller.handle_add_task(data)

    def _on_start(self):
        self.controller.handle_start_queue()

    def _on_cancel(self):
        self.controller.handle_cancel_queue()

    # ------------------------------------------------------------
    # Methods for controller to enable/disable buttons
    # ------------------------------------------------------------
    def set_queue_created_state(self):
        self.btn_add_task.config(state=tk.NORMAL)
        self.btn_start.config(state=tk.NORMAL)

    def set_processing_state(self):
        self.btn_new_queue.config(state=tk.DISABLED)
        self.btn_add_task.config(state=tk.DISABLED)
        self.btn_start.config(state=tk.DISABLED)
        self.btn_cancel.config(state=tk.NORMAL)

    def set_idle_state(self):
        self.btn_new_queue.config(state=tk.NORMAL)
        self.btn_add_task.config(state=tk.DISABLED)
        self.btn_start.config(state=tk.DISABLED)
        self.btn_cancel.config(state=tk.DISABLED)
        self.progress.reset()