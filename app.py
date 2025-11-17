import tkinter as tk

from Core.gui_module.controller import Controller
from Core.gui_module.views.main_window import MainWindow

def main():
    root = tk.Tk()

    controller = Controller()
    view = MainWindow(root, controller)
    controller.view = view
    controller.start()
    root.mainloop()



if __name__ == "__main__":
    main()
