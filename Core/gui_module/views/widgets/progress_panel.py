import tkinter as tk
from tkinter import ttk

class ProgressPanel(ttk.LabelFrame):
    """
    Painel modularizado de progresso.

    Exibe:
    - Barra de progresso (tk.DoubleVar)
    - Contador de tarefas concluídas ("X / Y")

    API pública:
        update_fraction(completed, total)
        update_percent(percent)
        reset()
    """

    def __init__(self, parent, title="Progresso"):
        super().__init__(parent, text=title)

        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_bar = ttk.Progressbar(
            self,
            orient="horizontal",
            mode="determinate",
            variable=self.progress_var,
            length=260
        )
        self.progress_bar.pack(fill=tk.X, padx=4, pady=6)

        self.label_var = tk.StringVar(value="0 / 0")
        self.label = ttk.Label(self, textvariable=self.label_var)
        self.label.pack(anchor=tk.W, padx=4)

    # --------------------------------------
    # Public API
    # --------------------------------------
    def update_fraction(self, completed: int, total: int):
        """Atualiza baseado no número de tasks finalizadas / total."""
        total = max(total, 1)  # evita divisão por zero
        percent = (completed / total) * 100

        self.progress_var.set(percent)
        self.label_var.set(f"{completed} / {total}")

    def update_percent(self, percent: float):
        """Atualiza diretamente por porcentagem (0 a 100)."""
        self.progress_var.set(percent)
        # não altera o contador textual

    def reset(self):
        self.progress_var.set(0)
        self.label_var.set("0 / 0")