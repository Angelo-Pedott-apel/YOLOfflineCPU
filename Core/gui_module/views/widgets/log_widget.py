import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
import time

class LogWidget(ttk.Frame):
    """
    Widget isolado para exibição de logs.

    Funções principais:
    - append(msg): adiciona linha formatada com timestamp
    - clear(): limpa o log
    - set_state(enabled=True/False): habilita ou desabilita edição externa

    O controller apenas chama append().
    """

    def __init__(self, parent, height=18):
        super().__init__(parent)

        self.log_box = ScrolledText(self, height=height, state=tk.DISABLED)
        self.log_box.pack(fill=tk.BOTH, expand=True)

    # -----------------------------
    # Public API
    # -----------------------------
    def append(self, msg: str):
        """Adicionar uma linha ao log, com timestamp."""
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        line = f"{ts} - {msg}\n"

        # Atualização thread-safe via after()
        self.after(0, lambda: self._append_text(line))

    def clear(self):
        self.log_box.config(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        self.log_box.config(state=tk.DISABLED)

    def set_state(self, enabled: bool):
        self.log_box.config(state=tk.NORMAL if enabled else tk.DISABLED)

    # -----------------------------
    # Internal helpers
    # -----------------------------
    def _append_text(self, text: str):
        self.log_box.config(state=tk.NORMAL)
        self.log_box.insert(tk.END, text)
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)