"""
task_table.py
--------------
Widget modularizado para exibir e controlar a tabela de tasks.

Responsabilidades:
- Criar o Treeview
- Inserir tasks
- Atualizar status
- Consultar status
- Manter um mapa task_id → item_id
"""

import tkinter as tk
from tkinter import ttk


class TaskTable(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        self._items = {}  # task_id → tree item
        self._build()

    # ------------------------------------------------------------
    def _build(self):
        columns = ("id", "paths", "options", "status")

        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=12)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.tree.heading("id", text="Task ID")
        self.tree.heading("paths", text="Paths")
        self.tree.heading("options", text="Opções")
        self.tree.heading("status", text="Status")

        self.tree.column("id", width=120)
        self.tree.column("paths", width=260)
        self.tree.column("options", width=160)
        self.tree.column("status", width=100)

    # ------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------
    def add_task(self, task_id: str, image_paths: str, options: dict):
        opt_text = ", ".join([k for k, v in options.items() if v])
        paths_text = image_paths

        item = self.tree.insert(
            "", tk.END,
            values=(task_id, paths_text, opt_text, "Pendente"),
        )

        self._items[task_id] = item

    def set_status(self, task_id: str, status: str):
        item = self._items.get(task_id)
        if not item:
            return
        vals = list(self.tree.item(item, "values"))
        vals[3] = status
        self.tree.item(item, values=vals)

    def get_status(self, task_id: str):
        item = self._items.get(task_id)
        if not item:
            return None
        return self.tree.item(item, "values")[3]

    def count_completed(self):
        return sum(1 for t in self._items if self.get_status(t) == "Concluída")