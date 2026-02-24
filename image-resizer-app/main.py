"""
Main entry point for the 해마종합건축사무소 도구 application.
Tab-based UI with Image Resizer and WORKS Uploader.
"""

from tkinter import ttk
from tkinterdnd2 import TkinterDnD

import config
from gui import ImageResizerGUI
from gui_uploader import WorksUploaderTab


def main():
    """
    Application entry point.
    Creates a tab-based window with Image Resizer and WORKS Uploader tabs.
    """
    root = TkinterDnD.Tk()
    root.title(config.APP_TITLE)
    root.geometry(f"{config.APP_WIDTH}x{config.APP_HEIGHT}")

    # Center on screen
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (config.APP_WIDTH // 2)
    y = (root.winfo_screenheight() // 2) - (config.APP_HEIGHT // 2)
    root.geometry(f"{config.APP_WIDTH}x{config.APP_HEIGHT}+{x}+{y}")

    # Tab container
    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    # Tab 1: Image Resizer
    resizer_frame = ttk.Frame(notebook)
    notebook.add(resizer_frame, text="이미지 크기 조정")
    resizer_app = ImageResizerGUI(resizer_frame)

    # Tab 2: WORKS Uploader
    uploader_frame = ttk.Frame(notebook)
    notebook.add(uploader_frame, text="홈페이지 자동 업로더")
    uploader_app = WorksUploaderTab(uploader_frame)

    # Cleanup on window close
    def on_closing():
        resizer_app.cleanup()
        uploader_app.cleanup()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)

    root.mainloop()


if __name__ == "__main__":
    main()
