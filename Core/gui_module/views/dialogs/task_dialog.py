"""
task_dialog.py
----------------
Diálogo modular para adição de uma nova Task.
Retorna um dicionário com:
{
    "image_paths": List[str],  # lista de arquivos ou diretórios escolhidos
    "options": {
        "save_annotated": bool,
        "save_composite": bool,
        "save_json": bool,
        "save_csv": bool
    }
}
Retorna None se o usuário cancelar.
"""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from Core.app_types.gui_models import TaskOptions, TaskDialogOut


class TaskDialog:
    def __init__(self, parent):
        self.parent = parent
        self.result = None

        self.win = tk.Toplevel(parent)
        self.win.title("Adicionar Task")
        self.win.transient(parent)
        self.win.grab_set()
        self.win.resizable(False, False)

        self.default_image_path = os.path.abspath("inputs/images")

        self._build()

    def _build(self):
        frm = ttk.Frame(self.win, padding=8)
        frm.pack(fill=tk.BOTH, expand=True)

        # Input path
        ttk.Label(frm, text="Paths (arquivo ou pasta):").grid(row=0, column=0, sticky=tk.W)
        self.ent_path = ttk.Entry(frm, width=60)
        self.ent_path.insert(0, self.default_image_path)
        self.ent_path.grid(row=0, column=1, sticky=tk.W)

        ttk.Button(frm, text="Arquivo", command=self._browse_file).grid(row=0, column=2, sticky=tk.W)
        ttk.Button(frm, text="Pasta", command=self._browse_dir).grid(row=0, column=3, sticky=tk.W)

        # Options
        self.var_annotated = tk.BooleanVar(value=True)
        self.var_composite = tk.BooleanVar(value=False)
        self.var_json = tk.BooleanVar(value=True)
        self.var_csv = tk.BooleanVar(value=True)

        ttk.Checkbutton(frm, text="Salvar anotada", variable=self.var_annotated).grid(row=1, column=0, sticky=tk.W)
        ttk.Checkbutton(frm, text="Salvar comparativa", variable=self.var_composite).grid(row=1, column=1, sticky=tk.W)
        ttk.Checkbutton(frm, text="Salvar JSON", variable=self.var_json).grid(row=2, column=0, sticky=tk.W)
        ttk.Checkbutton(frm, text="Salvar CSV", variable=self.var_csv).grid(row=2, column=1, sticky=tk.W)

        # Add button
        ttk.Button(frm, text="Adicionar", command=self._on_add).grid(row=3, column=0, columnspan=4, pady=8)

    def _browse_file(self):
        p = filedialog.askopenfilename(title="Selecionar arquivo", initialdir = self.default_image_path)
        if p:
            self.ent_path.delete(0, tk.END)
            self.ent_path.insert(0, p)

    def _browse_dir(self):
        p = filedialog.askdirectory(title="Selecionar pasta" , initialdir = self.default_image_path)
        if p:
            self.ent_path.delete(0, tk.END)
            self.ent_path.insert(0, p)

    def _on_add(self):
        p = self.ent_path.get().strip()
        if not p:
            messagebox.showerror("Erro", "Informe um arquivo ou pasta.")
            return

        options: TaskOptions= {
            "save_annotated": self.var_annotated.get(),
            "save_composite": self.var_composite.get(),
            "save_json": self.var_json.get(),
            "save_csv": self.var_csv.get(),
        }

        self.result: TaskDialogOut = {
            "image_paths": p,
            "options": options,
        }

        self.win.destroy()

    def show(self):
        self.parent.wait_window(self.win)
        return self.result