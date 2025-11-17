"""
queue_dialog.py
----------------
Diálogo modular para criação de nova fila.
Retorna um dicionário com:
{
    "queue_id": str,
    "output_dir": str,
    "yolo_config": dict
}
Retorna None se o usuário cancelar.
"""

import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
import os
import time

from Core.app_types.gui_models import YoloConfig, QueueDialogOut


class QueueDialog:
    def __init__(self, parent):
        self.parent = parent
        self.result = None

        self.win = tk.Toplevel(parent)
        self.win.title("Nova Fila - Configuração")
        self.win.transient(parent)
        self.win.grab_set()
        self.win.resizable(False, False)

        self.default_model_path = os.path.abspath("inputs/models")
        self.default_output_dir = os.path.abspath("outputs")

        self._build()

    def _build(self):
        frm = ttk.Frame(self.win, padding=8)
        frm.pack(fill=tk.BOTH, expand=True)

        # Model path
        ttk.Label(frm, text="Model path (YOLO):").grid(row=0, column=0, sticky=tk.W)
        self.ent_model = ttk.Entry(frm, width=60)
        self.ent_model.insert(0, self.default_model_path)
        self.ent_model.grid(row=0, column=1, sticky=tk.W)

        ttk.Button(frm, text="...", width=3, command=self._browse_model).grid(row=0, column=2, sticky=tk.W)

        # thresholds
        ttk.Label(frm, text="Conf threshold:").grid(row=1, column=0, sticky=tk.W)
        self.ent_conf = ttk.Entry(frm, width=10)
        self.ent_conf.insert(0, "0.25")
        self.ent_conf.grid(row=1, column=1, sticky=tk.W)

        ttk.Label(frm, text="IOU threshold:").grid(row=2, column=0, sticky=tk.W)
        self.ent_iou = ttk.Entry(frm, width=10)
        self.ent_iou.insert(0, "0.45")
        self.ent_iou.grid(row=2, column=1, sticky=tk.W)

        # annotation toggles
        self.var_labels = tk.BooleanVar(value=True)
        self.var_conf = tk.BooleanVar(value=True)

        ttk.Checkbutton(frm, text="Mostrar labels", variable=self.var_labels).grid(row=3, column=0, sticky=tk.W)
        ttk.Checkbutton(frm, text="Mostrar confiança", variable=self.var_conf).grid(row=3, column=1, sticky=tk.W)

        # color
        ttk.Label(frm, text="Cor da caixa:").grid(row=4, column=0, sticky=tk.W)
        self.var_color = (0,102,255)
        ttk.Button(frm, text="Escolher cor", command=self._pick_color).grid(row=4, column=1, sticky=tk.W)

        # line thickness
        ttk.Label(frm, text="Grossura (px):").grid(row=5, column=0, sticky=tk.W)
        self.ent_thickness = ttk.Entry(frm, width=6)
        self.ent_thickness.insert(0, "2")
        self.ent_thickness.grid(row=5, column=1, sticky=tk.W)

        # output directory
        ttk.Label(frm, text="Output dir:").grid(row=6, column=0, sticky=tk.W)
        self.ent_output = ttk.Entry(frm, width=50)
        self.ent_output.insert(0, self.default_output_dir)
        self.ent_output.grid(row=6, column=1, sticky=tk.W)

        ttk.Button(frm, text="...", width=3, command=self._browse_output).grid(row=6, column=2, sticky=tk.W)

        ttk.Button(frm, text="Criar Fila", command=self._on_create).grid(row=8, column=0, columnspan=3, pady=8)

    def _browse_model(self):
        p = filedialog.askopenfilename(
            title="Model (pt)", filetypes=[("PT files", "*.pt"), ("All", "*.*")],
            initialdir = self.default_model_path
        )
        if p:
            self.ent_model.delete(0, tk.END)
            self.ent_model.insert(0, p)

    def _browse_output(self):
        p = filedialog.askdirectory(title="Output folder", initialdir = self.default_output_dir)
        if p:
            self.ent_output.delete(0, tk.END)
            self.ent_output.insert(0, p)

    def _pick_color(self):
        c = colorchooser.askcolor(title="Escolher cor")
        if c and c[1]:
            self.var_color = (c[0])

    def _on_create(self):
        model_path = self.ent_model.get().strip()
        if model_path.find('.pt') == -1:
            messagebox.showerror("Erro", "Informe o model path.")
            return

        try:
            conf = float(self.ent_conf.get())
            iou = float(self.ent_iou.get())
            thickness = int(self.ent_thickness.get())
        except Exception:
            messagebox.showerror("Erro", "Valores de thresholds/grossura inválidos.")
            return

        yolo_config : YoloConfig = {
            "model_path": model_path,
            "conf_thres": conf,
            "iou_thres": iou,
            "show_labels": self.var_labels.get(),
            "show_conf": self.var_conf.get(),
            "line_color": self.var_color,
            "line_thickness": thickness,
            "device": "cpu",
            "imgsz": 1280
        }

        output_dir = self.ent_output.get().strip() or "outputs"
        queue_id = f"queue_{int(time.time())}"

        self.result : QueueDialogOut = {
            "queue_id": queue_id,
            "output_dir": output_dir,
            "yolo_config": yolo_config,
        }

        self.win.destroy()

    def show(self):
        self.parent.wait_window(self.win)
        return self.result