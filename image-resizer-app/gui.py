"""
GUI Layer: Interface adapter for the Image Resizer application.
Handles user interaction through tkinter and delegates business logic to ImageProcessor.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk
from typing import Optional
import os

from image_processor import ImageProcessor, ImageProcessingError
import config


class ImageResizerGUI:
    """
    GUI controller for image resizing application.
    Adapts user interactions to domain operations via ImageProcessor.
    Can be embedded as a tab in ttk.Notebook.
    """

    def __init__(self, parent: ttk.Frame):
        self.parent = parent
        self.processor: Optional[ImageProcessor] = None
        self.preview_photo: Optional[ImageTk.PhotoImage] = None
        self._is_updating_dimensions = False

        self._create_widgets()
        self._layout_widgets()

    def _create_widgets(self) -> None:
        # Main container
        self.main_frame = ttk.Frame(self.parent, padding="10")

        # File selection section
        self.file_frame = ttk.LabelFrame(self.main_frame, text="파일 선택", padding="10")
        self.select_button = ttk.Button(
            self.file_frame, text="이미지 파일 선택", command=self._select_image
        )
        self.file_info_label = ttk.Label(
            self.file_frame, text="선택된 파일 없음", foreground="gray"
        )

        # Preview section
        self.preview_frame = ttk.LabelFrame(self.main_frame, text="미리보기", padding="10")
        self.preview_canvas = tk.Canvas(
            self.preview_frame,
            width=config.PREVIEW_MAX_WIDTH,
            height=config.PREVIEW_MAX_HEIGHT,
            bg=config.COLOR_PREVIEW_BG,
            relief="sunken",
            borderwidth=2,
        )

        # Right panel (parent for dimensions, presets, save button)
        self.right_panel = ttk.Frame(self.main_frame)

        # Dimensions section
        self.dimensions_frame = ttk.LabelFrame(self.right_panel, text="크기 설정", padding="10")
        self.original_info_label = ttk.Label(
            self.dimensions_frame, text="원본 크기: -", font=("Arial", 9, "bold")
        )

        self.width_label = ttk.Label(self.dimensions_frame, text="너비 (px):")
        self.width_var = tk.StringVar()
        self.width_var.trace_add("write", self._on_width_changed)
        self.width_entry = ttk.Entry(self.dimensions_frame, textvariable=self.width_var, width=15)

        self.height_label = ttk.Label(self.dimensions_frame, text="높이 (px):")
        self.height_var = tk.StringVar()
        self.height_var.trace_add("write", self._on_height_changed)
        self.height_entry = ttk.Entry(self.dimensions_frame, textvariable=self.height_var, width=15)

        self.aspect_ratio_label = ttk.Label(
            self.dimensions_frame, text="비율 유지", foreground="green", font=("Arial", 8)
        )
        self.percentage_label = ttk.Label(
            self.dimensions_frame, text="배율: -", font=("Arial", 9)
        )

        # Preset buttons section
        self.preset_frame = ttk.LabelFrame(self.right_panel, text="프리셋 배율", padding="10")
        self.preset_buttons = []
        for percentage in config.PRESET_PERCENTAGES:
            btn = ttk.Button(
                self.preset_frame,
                text=f"{percentage}%",
                command=lambda p=percentage: self._apply_preset(p),
                width=8,
            )
            self.preset_buttons.append(btn)

        # Save button
        self.save_button = ttk.Button(
            self.right_panel, text="크기 조정 후 저장", command=self._save_resized_image, state="disabled"
        )

        # Status bar
        self.status_label = ttk.Label(
            self.main_frame, text="이미지 파일을 선택하세요", relief="sunken", anchor="w", padding=(5, 2)
        )

    def _layout_widgets(self) -> None:
        self.main_frame.grid(row=0, column=0, sticky="nsew")

        self.parent.grid_rowconfigure(0, weight=1)
        self.parent.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # File selection
        self.file_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.select_button.grid(row=0, column=0, padx=(0, 10))
        self.file_info_label.grid(row=0, column=1, sticky="w")

        # Preview
        self.preview_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self.preview_canvas.pack()

        # Right panel
        self.right_panel.grid(row=1, column=1, sticky="nsew")

        # Dimensions (pack inside right_panel)
        self.dimensions_frame.pack(fill="x", pady=(0, 10))
        self.original_info_label.grid(row=0, column=0, columnspan=2, pady=(0, 10))
        self.width_label.grid(row=1, column=0, sticky="e", padx=(0, 5), pady=5)
        self.width_entry.grid(row=1, column=1, sticky="w", pady=5)
        self.height_label.grid(row=2, column=0, sticky="e", padx=(0, 5), pady=5)
        self.height_entry.grid(row=2, column=1, sticky="w", pady=5)
        self.aspect_ratio_label.grid(row=3, column=0, columnspan=2, pady=5)
        self.percentage_label.grid(row=4, column=0, columnspan=2, pady=5)

        # Presets (pack inside right_panel)
        self.preset_frame.pack(fill="x", pady=(0, 10))
        for i, btn in enumerate(self.preset_buttons):
            btn.grid(row=i // 2, column=i % 2, padx=5, pady=5, sticky="ew")

        # Save button (pack inside right_panel)
        self.save_button.pack(fill="x", pady=(0, 10))

        # Status bar
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))

    def _select_image(self) -> None:
        file_path = filedialog.askopenfilename(
            title="이미지 파일 선택", filetypes=config.SUPPORTED_FORMATS
        )
        if not file_path:
            return

        try:
            if self.processor:
                self.processor.close()

            self.processor = ImageProcessor(file_path)
            self._update_file_info()
            self._update_preview()
            self._initialize_dimensions()
            self._enable_controls()
            self._set_status(f"이미지 로드 완료: {self.processor.filename}")
        except ImageProcessingError as e:
            messagebox.showerror("오류", str(e))
            self._set_status("이미지 로드 실패")

    def _update_file_info(self) -> None:
        if not self.processor:
            return
        info_text = (
            f"{self.processor.filename} | "
            f"{self.processor.original_width}x{self.processor.original_height}px | "
            f"{self.processor.file_size_mb:.2f} MB"
        )
        self.file_info_label.config(text=info_text, foreground="black")

    def _update_preview(self) -> None:
        if not self.processor:
            return
        try:
            preview_image = self.processor.get_preview_image(
                config.PREVIEW_MAX_WIDTH, config.PREVIEW_MAX_HEIGHT
            )
            self.preview_photo = ImageTk.PhotoImage(preview_image)
            self.preview_canvas.delete("all")
            x = config.PREVIEW_MAX_WIDTH // 2
            y = config.PREVIEW_MAX_HEIGHT // 2
            self.preview_canvas.create_image(x, y, image=self.preview_photo, anchor="center")
        except Exception as e:
            self._set_status(f"미리보기 오류: {str(e)}")

    def _initialize_dimensions(self) -> None:
        if not self.processor:
            return
        self.original_info_label.config(
            text=f"원본 크기: {self.processor.original_width} x {self.processor.original_height} px"
        )
        self._is_updating_dimensions = True
        self.width_var.set(str(self.processor.original_width))
        self.height_var.set(str(self.processor.original_height))
        self._is_updating_dimensions = False
        self._update_percentage_display()

    def _on_width_changed(self, *args) -> None:
        if self._is_updating_dimensions or not self.processor:
            return
        try:
            width = int(self.width_var.get())
            if width <= 0:
                return
            height = self.processor.calculate_height_from_width(width)
            self._is_updating_dimensions = True
            self.height_var.set(str(height))
            self._is_updating_dimensions = False
            self._update_percentage_display()
        except ValueError:
            pass

    def _on_height_changed(self, *args) -> None:
        if self._is_updating_dimensions or not self.processor:
            return
        try:
            height = int(self.height_var.get())
            if height <= 0:
                return
            width = self.processor.calculate_width_from_height(height)
            self._is_updating_dimensions = True
            self.width_var.set(str(width))
            self._is_updating_dimensions = False
            self._update_percentage_display()
        except ValueError:
            pass

    def _update_percentage_display(self) -> None:
        if not self.processor:
            return
        try:
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            percentage = self.processor.calculate_percentage(width, height)
            self.percentage_label.config(text=f"배율: {percentage}%")
        except ValueError:
            self.percentage_label.config(text="배율: -")

    def _apply_preset(self, percentage: int) -> None:
        if not self.processor:
            return
        width, height = self.processor.calculate_dimensions_from_percentage(percentage)
        self._is_updating_dimensions = True
        self.width_var.set(str(width))
        self.height_var.set(str(height))
        self._is_updating_dimensions = False
        self._update_percentage_display()
        self._set_status(f"{percentage}% 프리셋 적용됨")

    def _save_resized_image(self) -> None:
        if not self.processor:
            return
        try:
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            if width <= 0 or height <= 0:
                messagebox.showerror("오류", "너비와 높이는 0보다 커야 합니다.")
                return

            default_name = f"resized_{self.processor.filename}"
            file_path = filedialog.asksaveasfilename(
                title="크기 조정된 이미지 저장",
                defaultextension=".jpg",
                initialfile=default_name,
                filetypes=config.SAVE_FORMATS,
            )
            if not file_path:
                return

            self.processor.save_resized_image(
                width, height, file_path, jpeg_quality=config.DEFAULT_JPEG_QUALITY
            )
            saved_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            messagebox.showinfo(
                "완료",
                f"이미지가 저장되었습니다!\n\n"
                f"크기: {width}x{height}px\n"
                f"파일 크기: {saved_size_mb:.2f} MB\n"
                f"저장 위치: {file_path}",
            )
            self._set_status(f"저장 완료: {os.path.basename(file_path)}")
        except ValueError:
            messagebox.showerror("오류", "올바른 숫자를 입력하세요.")
        except ImageProcessingError as e:
            messagebox.showerror("오류", str(e))
        except Exception as e:
            messagebox.showerror("오류", f"저장 중 오류 발생: {str(e)}")

    def _enable_controls(self) -> None:
        self.width_entry.config(state="normal")
        self.height_entry.config(state="normal")
        self.save_button.config(state="normal")
        for btn in self.preset_buttons:
            btn.config(state="normal")

    def _set_status(self, message: str) -> None:
        self.status_label.config(text=message)

    def cleanup(self) -> None:
        if self.processor:
            self.processor.close()
