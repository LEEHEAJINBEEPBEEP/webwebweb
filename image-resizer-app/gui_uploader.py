"""
GUI tab for WORKS board uploader.
Provides folder selection, memo preview, login, and upload controls.
Selenium runs in a separate thread to keep the UI responsive.
"""

import os
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox

try:
    from tkinterdnd2 import DND_FILES
except Exception:
    DND_FILES = None

from memo_parser import MemoParser, MemoData
from uploader_image_service import UploaderImageService, PreparedImages
from works_uploader import WorksUploader, WorksUploaderError


class WorksUploaderTab:
    """WORKS uploader GUI as a Frame that can be embedded in a ttk.Notebook tab."""

    def __init__(self, parent: ttk.Frame):
        self.parent = parent
        self.memo: MemoData | None = None
        self.memo_file_path: str = ""
        self.folder_path: str = ""
        self.manual_list_image: str = ""
        self.manual_detail_image: str = ""
        self.manual_content_images: list[str] = []
        self.manual_news_list_image: str = ""
        self.manual_news_content_images: list[str] = []
        self.manual_news_press_file: str = ""
        self.uploader: WorksUploader | None = None
        self._upload_thread: threading.Thread | None = None
        self._prepared: PreparedImages | None = None
        self._prepared_news: PreparedImages | None = None

        self._create_widgets()
        self._layout_widgets()

    def _create_widgets(self):
        # Scrollable root container for the whole uploader UI
        self.scroll_container = ttk.Frame(self.parent)
        self.scroll_canvas = tk.Canvas(self.scroll_container, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.scroll_container, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=self.scrollbar.set)
        self.main_frame = ttk.Frame(self.scroll_canvas, padding="10")
        self._canvas_window = self.scroll_canvas.create_window((0, 0), window=self.main_frame, anchor="nw")
        self.main_frame.bind("<Configure>", self._on_main_frame_configure)
        self.scroll_canvas.bind("<Configure>", self._on_canvas_configure)

        # ── Input mode panel ──
        self.folder_frame = ttk.LabelFrame(self.main_frame, text="메뉴 입력 방식", padding="10")
        self.input_mode = tk.StringVar(value="browse")
        self.menu_works_var = tk.BooleanVar(value=True)
        self.menu_news_var = tk.BooleanVar(value=False)
        self.menu_home_var = tk.BooleanVar(value=False)
        self.input_panel = tk.Frame(self.folder_frame, bd=0, relief="flat")
        self.left_mode_frame = tk.Frame(self.input_panel, bd=0, relief="flat")
        self.right_mode_frame = tk.Frame(self.input_panel, bd=0, relief="flat")
        self.mode_divider = tk.Frame(self.input_panel, width=1, bg="#b9b9b9")
        self.mode_drop = ttk.Radiobutton(
            self.left_mode_frame,
            text="드래그 앤 드롭",
            value="drop",
            variable=self.input_mode,
            command=self._on_input_mode_changed,
        )
        self.mode_browse = ttk.Radiobutton(
            self.right_mode_frame,
            text="프로젝트 폴더 선택",
            value="browse",
            variable=self.input_mode,
            command=self._on_input_mode_changed,
        )
        self.drag_menu_frame = tk.Frame(self.left_mode_frame)
        self.menu_works = ttk.Checkbutton(
            self.drag_menu_frame, text="WORKS", variable=self.menu_works_var, command=self._on_menu_selection_changed
        )
        self.menu_news = ttk.Checkbutton(
            self.drag_menu_frame, text="NEWS", variable=self.menu_news_var, command=self._on_menu_selection_changed
        )
        self.menu_home = ttk.Checkbutton(
            self.drag_menu_frame, text="HOME", variable=self.menu_home_var, command=self._on_menu_selection_changed
        )

        self.drag_columns_frame = tk.Frame(self.left_mode_frame)
        self.works_col_frame = tk.Frame(self.drag_columns_frame, bd=0, relief="flat")
        self.news_col_frame = tk.Frame(self.drag_columns_frame, bd=0, relief="flat")
        self.home_col_frame = tk.Frame(self.drag_columns_frame, bd=0, relief="flat")
        self.zone_font = tkfont.nametofont("TkDefaultFont")

        self.drop_memo_zone = tk.Label(
            self.left_mode_frame,
            text="메모 텍스트(.txt)\n(파일 1개 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=8,
            justify="center",
            font=self.zone_font,
            height=2,
        )
        self.drop_memo_zone.bind("<Button-1>", lambda _e: self._pick_memo_file())
        self.drop_list_zone = tk.Label(
            self.works_col_frame,
            text="리스트 이미지\n(이미지 파일 1개 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=20,
            justify="center",
            font=self.zone_font,
            height=3,
        )
        self.drop_detail_zone = tk.Label(
            self.works_col_frame,
            text="상세 이미지\n(이미지 파일 1개 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=20,
            justify="center",
            font=self.zone_font,
            height=3,
        )
        self.drop_content_zone = tk.Label(
            self.works_col_frame,
            text="내용 이미지\n(여러 이미지 파일 드롭가능)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=20,
            justify="center",
            font=self.zone_font,
            height=3,
        )

        self.news_drop_list_zone = tk.Label(
            self.news_col_frame,
            text="리스트 이미지\n(이미지 파일 1개 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=18,
            justify="center",
            font=self.zone_font,
            height=3,
        )
        self.news_youtube_box = tk.Frame(self.news_col_frame, relief="ridge", bd=1)
        self.news_youtube_zone = tk.Label(
            self.news_youtube_box,
            text="유튜브\n(영상ID)",
            padx=8,
            pady=4,
            width=18,
            justify="center",
            font=self.zone_font,
        )
        self.news_youtube_entry = ttk.Entry(self.news_youtube_box, width=20)
        self.news_press_zone = tk.Label(
            self.news_col_frame,
            text="언론보도내용(.txt)\n(파일 1개 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=18,
            justify="center",
            font=self.zone_font,
            height=3,
        )
        self.news_drop_content_zone = tk.Label(
            self.news_col_frame,
            text="내용 이미지\n(여러 이미지 파일 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=18,
            justify="center",
            font=self.zone_font,
            height=3,
        )

        self.home_drop_image_zone = tk.Label(
            self.home_col_frame,
            text="이미지\n(이미지 파일 1개 드롭)\n↓",
            relief="ridge",
            bd=1,
            padx=8,
            pady=10,
            width=18,
            justify="center",
            font=self.zone_font,
            height=11,
        )
        self.panel_bg_default = self.input_panel.cget("bg")
        self.drop_memo_default_bg = self.drop_memo_zone.cget("bg")
        self.drop_list_default_bg = self.drop_list_zone.cget("bg")
        self.drop_detail_default_bg = self.drop_detail_zone.cget("bg")
        self.drop_content_default_bg = self.drop_content_zone.cget("bg")
        self.news_drop_list_default_bg = self.news_drop_list_zone.cget("bg")
        self.news_youtube_default_bg = self.news_youtube_zone.cget("bg")
        self.news_press_default_bg = self.news_press_zone.cget("bg")
        self.news_drop_content_default_bg = self.news_drop_content_zone.cget("bg")
        self.home_drop_image_default_bg = self.home_drop_image_zone.cget("bg")
        self.drop_list_zone.bind("<Button-1>", lambda _e: self._pick_manual_single("list"))
        self.drop_detail_zone.bind("<Button-1>", lambda _e: self._pick_manual_single("detail"))
        self.drop_content_zone.bind("<Button-1>", lambda _e: self._pick_manual_content())
        self.news_drop_list_zone.bind("<Button-1>", lambda _e: self._pick_manual_single("news_list"))
        self.news_drop_content_zone.bind("<Button-1>", lambda _e: self._pick_manual_content("news"))
        self.news_press_zone.bind("<Button-1>", lambda _e: self._pick_news_press_file())
        self.home_drop_image_zone.bind("<Button-1>", lambda _e: self._append_log("HOME 입력 규칙은 다음 단계에서 연결 예정입니다."))
        self.folder_btn = ttk.Button(
            self.right_mode_frame, text="폴더 선택", command=self._select_folder
        )
        self.folder_label = ttk.Label(
            self.right_mode_frame, text="선택된 폴더 없음", foreground="gray", anchor="center"
        )

        # ── Memo preview ──
        self.memo_frame = ttk.LabelFrame(self.main_frame, text="메모 내용 미리보기", padding="5")
        self.memo_text = tk.Text(self.memo_frame, height=10, width=80, state="disabled", wrap="word")
        self.memo_scroll = ttk.Scrollbar(self.memo_frame, orient="vertical", command=self.memo_text.yview)
        self.memo_text.configure(yscrollcommand=self.memo_scroll.set)

        # ── Image list ──
        self.image_frame = ttk.LabelFrame(self.main_frame, text="검색된 이미지", padding="5")
        self.image_listbox = tk.Listbox(self.image_frame, height=5, width=80)
        self.image_scroll = ttk.Scrollbar(self.image_frame, orient="vertical", command=self.image_listbox.yview)
        self.image_listbox.configure(yscrollcommand=self.image_scroll.set)

        # ── Login ──
        self.login_frame = ttk.LabelFrame(self.main_frame, text="관리자 로그인", padding="10")
        self.id_label = ttk.Label(self.login_frame, text="아이디:")
        self.id_entry = ttk.Entry(self.login_frame, width=25)
        self.pw_label = ttk.Label(self.login_frame, text="비밀번호:")
        self.pw_entry = ttk.Entry(self.login_frame, width=25, show="*")
        self.id_entry.insert(0, "admin")
        self.pw_entry.insert(0, "Hm34623047!")

        # ── Action button ──
        self.upload_btn = ttk.Button(
            self.main_frame,
            text="홈페이지 업로드 시작",
            command=self._start_upload,
            state="disabled",
        )

        # ── Progress ──
        self.progress_frame = ttk.Frame(self.main_frame)
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode="determinate", length=600)
        self.progress_label = ttk.Label(self.progress_frame, text="대기 중", foreground="gray")

        # ── Log ──
        self.log_frame = ttk.LabelFrame(self.main_frame, text="진행 로그", padding="5")
        self.log_text = tk.Text(self.log_frame, height=6, width=80, state="disabled", wrap="word")
        self.log_scroll = ttk.Scrollbar(self.log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=self.log_scroll.set)

    def _layout_widgets(self):
        self.scroll_container.pack(fill="both", expand=True)
        self.scroll_canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Input mode panel
        self.folder_frame.pack(fill="x", pady=(0, 5))
        self.input_panel.pack(fill="x")
        self.left_mode_frame.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)
        self.mode_divider.pack(side="left", fill="y", padx=8, pady=2)
        self.right_mode_frame.pack(side="left", fill="both", expand=True, padx=(0, 4), pady=4)

        self.mode_drop.pack(anchor="n", pady=(2, 6))
        self.drag_menu_frame.pack(fill="x", pady=(0, 4))
        self.menu_works.pack(side="left", expand=True)
        self.menu_news.pack(side="left", expand=True)
        self.menu_home.pack(side="left", expand=True)

        self.drag_columns_frame.pack(fill="x", pady=(0, 4))
        self.drag_columns_frame.grid_columnconfigure(0, weight=1, uniform="dragcol")
        self.drag_columns_frame.grid_columnconfigure(1, weight=1, uniform="dragcol")
        self.drag_columns_frame.grid_columnconfigure(2, weight=1, uniform="dragcol")
        self.works_col_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.news_col_frame.grid(row=0, column=1, sticky="nsew", padx=4)
        self.home_col_frame.grid(row=0, column=2, sticky="nsew", padx=(4, 0))

        self.works_col_frame.grid_rowconfigure(0, weight=1, uniform="workrow")
        self.works_col_frame.grid_rowconfigure(1, weight=1, uniform="workrow")
        self.works_col_frame.grid_rowconfigure(2, weight=1, uniform="workrow")
        self.drop_list_zone.grid(row=0, column=0, sticky="nsew", pady=(0, 4))
        self.drop_detail_zone.grid(row=1, column=0, sticky="nsew", pady=(0, 4))
        self.drop_content_zone.grid(row=2, column=0, sticky="nsew")

        self.news_col_frame.grid_rowconfigure(0, weight=1, uniform="newsrow")
        self.news_col_frame.grid_rowconfigure(1, weight=1, uniform="newsrow")
        self.news_col_frame.grid_rowconfigure(2, weight=1, uniform="newsrow")
        self.news_col_frame.grid_rowconfigure(3, weight=1, uniform="newsrow")
        self.news_drop_list_zone.grid(row=0, column=0, sticky="nsew", pady=(0, 4))
        self.news_drop_content_zone.grid(row=1, column=0, sticky="nsew", pady=(0, 4))
        self.news_youtube_box.grid(row=2, column=0, sticky="nsew", pady=(0, 4))
        self.news_youtube_zone.pack(fill="x", pady=(6, 4))
        self.news_youtube_entry.pack(fill="x", padx=8, pady=(0, 6))
        self.news_press_zone.grid(row=3, column=0, sticky="nsew")

        self.home_col_frame.grid_rowconfigure(0, weight=1)
        self.home_drop_image_zone.grid(row=0, column=0, sticky="nsew")
        self.drop_memo_zone.pack(fill="x", pady=(4, 0))

        self.mode_browse.pack(anchor="n", pady=(2, 6))
        self.folder_btn.pack(expand=True, pady=(72, 6))
        self.folder_label.pack(fill="x")

        self._refresh_manual_drop_labels()
        self._setup_drop_support()
        self._on_input_mode_changed()
        self._on_menu_selection_changed()

        # Login
        self.login_frame.pack(fill="x", pady=(0, 5))
        self.id_label.grid(row=0, column=0, padx=(0, 5), pady=2, sticky="e")
        self.id_entry.grid(row=0, column=1, padx=(0, 15), pady=2)
        self.pw_label.grid(row=0, column=2, padx=(0, 5), pady=2, sticky="e")
        self.pw_entry.grid(row=0, column=3, pady=2)

        # Upload button
        self.upload_btn.pack(fill="x", pady=(0, 5))

        # Progress
        self.progress_frame.pack(fill="x", pady=(0, 5))
        self.progress_bar.pack(fill="x")
        self.progress_label.pack(fill="x", pady=(2, 0))

        # Memo preview
        self.memo_frame.pack(fill="x", pady=(0, 5))
        self.memo_text.pack(side="left", fill="both", expand=True)
        self.memo_scroll.pack(side="right", fill="y")

        # Image list
        self.image_frame.pack(fill="x", pady=(0, 5))
        self.image_listbox.pack(side="left", fill="x", expand=True)
        self.image_scroll.pack(side="right", fill="y")

        # Log
        self.log_frame.pack(fill="x")
        self.log_text.pack(side="left", fill="both", expand=True)
        self.log_scroll.pack(side="right", fill="y")

    def _on_main_frame_configure(self, _event=None):
        """Update scroll region when content size changes."""
        self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        """Keep inner content width in sync with canvas width."""
        self.scroll_canvas.itemconfigure(self._canvas_window, width=event.width)

    # ── Actions ──

    def _select_folder(self):
        """Open folder dialog and scan for memo + images."""
        path = filedialog.askdirectory(title="프로젝트 폴더 선택")
        if not path:
            return
        self._use_folder_path(path)

    def _on_input_mode_changed(self):
        is_browse = self.input_mode.get() == "browse"
        self._left_mode_active = not is_browse
        self._apply_mode_glow(is_browse)
        self._set_mode_side_enabled(left_enabled=not is_browse, right_enabled=is_browse)
        if is_browse:
            self.folder_btn.config(state="normal")
            self.folder_label.config(text=self.folder_path or "선택된 폴더 없음", foreground="black" if self.folder_path else "gray")
            self.drop_memo_zone.config(bg=self.drop_memo_default_bg, cursor="arrow")
            self.drop_list_zone.config(bg=self.drop_list_default_bg, cursor="arrow")
            self.drop_detail_zone.config(bg=self.drop_detail_default_bg, cursor="arrow")
            self.drop_content_zone.config(bg=self.drop_content_default_bg, cursor="arrow")
            self.news_drop_list_zone.config(bg=self.news_drop_list_default_bg, cursor="arrow")
            self.news_youtube_zone.config(bg=self.news_youtube_default_bg, cursor="arrow")
            self.news_press_zone.config(bg=self.news_press_default_bg, cursor="arrow")
            self.news_drop_content_zone.config(bg=self.news_drop_content_default_bg, cursor="arrow")
            self.home_drop_image_zone.config(bg=self.home_drop_image_default_bg, cursor="arrow")
            if self.folder_path:
                self._scan_images(self.folder_path)
        else:
            self.folder_btn.config(state="disabled")
            self.folder_label.config(text=self.folder_path or "선택된 폴더 없음", foreground="black" if self.folder_path else "gray")
            self.drop_memo_zone.config(bg=self.drop_memo_default_bg, cursor="hand2")
            self.drop_list_zone.config(bg=self.drop_list_default_bg, cursor="hand2")
            self.drop_detail_zone.config(bg=self.drop_detail_default_bg, cursor="hand2")
            self.drop_content_zone.config(bg=self.drop_content_default_bg, cursor="hand2")
            self.news_drop_list_zone.config(bg=self.news_drop_list_default_bg, cursor="hand2")
            self.news_youtube_zone.config(bg=self.news_youtube_default_bg, cursor="hand2")
            self.news_press_zone.config(bg=self.news_press_default_bg, cursor="hand2")
            self.news_drop_content_zone.config(bg=self.news_drop_content_default_bg, cursor="hand2")
            self.home_drop_image_zone.config(bg=self.home_drop_image_default_bg, cursor="hand2")
            self._show_manual_images()
        self._on_menu_selection_changed()

    def _set_mode_side_enabled(self, left_enabled: bool, right_enabled: bool):
        left_fg = "black" if left_enabled else "#9a9a9a"
        right_fg = "black" if right_enabled else "#9a9a9a"
        self.menu_works.config(state="normal" if left_enabled else "disabled")
        self.menu_news.config(state="normal" if left_enabled else "disabled")
        self.menu_home.config(state="normal" if left_enabled else "disabled")
        self.mode_drop.config(state="normal")
        self.mode_browse.config(state="normal")
        self.folder_btn.config(state="normal" if right_enabled else "disabled")
        self.folder_label.config(foreground=right_fg)

        self.drop_memo_zone.config(fg=left_fg)
        self.drop_list_zone.config(fg=left_fg)
        self.drop_detail_zone.config(fg=left_fg)
        self.drop_content_zone.config(fg=left_fg)
        self.news_drop_list_zone.config(fg=left_fg)
        self.news_youtube_zone.config(fg=left_fg)
        self.news_press_zone.config(fg=left_fg)
        self.news_drop_content_zone.config(fg=left_fg)
        self.home_drop_image_zone.config(fg=left_fg)

    def _on_menu_selection_changed(self):
        if not getattr(self, "_left_mode_active", True):
            self._set_menu_enabled(enabled=False, labels=[self.drop_list_zone, self.drop_detail_zone, self.drop_content_zone], entry=None)
            self._set_menu_enabled(enabled=False, labels=[self.drop_memo_zone], entry=None)
            self._set_menu_enabled(enabled=False, labels=[self.news_drop_list_zone, self.news_youtube_zone, self.news_press_zone, self.news_drop_content_zone], entries=[self.news_youtube_entry])
            self._set_menu_enabled(enabled=False, labels=[self.home_drop_image_zone], entry=None)
            return

        self._set_menu_enabled(
            enabled=self.menu_works_var.get(),
            labels=[self.drop_list_zone, self.drop_detail_zone, self.drop_content_zone],
            entry=None,
        )
        self._set_menu_enabled(
            enabled=(self.menu_works_var.get() or self.menu_news_var.get()),
            labels=[self.drop_memo_zone],
            entry=None,
        )
        self._set_menu_enabled(
            enabled=self.menu_news_var.get(),
            labels=[self.news_drop_list_zone, self.news_youtube_zone, self.news_press_zone, self.news_drop_content_zone],
            entries=[self.news_youtube_entry],
        )
        self._set_menu_enabled(
            enabled=self.menu_home_var.get(),
            labels=[self.home_drop_image_zone],
            entry=None,
        )

    def _set_menu_enabled(self, enabled: bool, labels: list[tk.Label], entry: ttk.Entry | None = None, entries: list[ttk.Entry] | None = None):
        disabled_bg = "#eeeeee"
        disabled_fg = "#8f8f8f"
        is_drop_mode = self.input_mode.get() == "drop"
        active_cursor = "hand2" if is_drop_mode else "arrow"
        for lbl in labels:
            if enabled:
                lbl.config(bg=self._default_bg_for_label(lbl), fg="black", cursor=active_cursor)
            else:
                lbl.config(bg=disabled_bg, fg=disabled_fg, cursor="arrow")
        if entry:
            entry.config(state="normal" if enabled else "disabled")
        if entries:
            for widget in entries:
                widget.config(state="normal" if enabled else "disabled")

    def _default_bg_for_label(self, lbl: tk.Label) -> str:
        mapping = {
            self.drop_memo_zone: self.drop_memo_default_bg,
            self.drop_list_zone: self.drop_list_default_bg,
            self.drop_detail_zone: self.drop_detail_default_bg,
            self.drop_content_zone: self.drop_content_default_bg,
            self.news_drop_list_zone: self.news_drop_list_default_bg,
            self.news_youtube_zone: self.news_youtube_default_bg,
            self.news_press_zone: self.news_press_default_bg,
            self.news_drop_content_zone: self.news_drop_content_default_bg,
            self.home_drop_image_zone: self.home_drop_image_default_bg,
        }
        return mapping.get(lbl, self.panel_bg_default)

    def _apply_mode_glow(self, is_browse: bool):
        left_bg = "#eef6ff" if not is_browse else self.panel_bg_default
        right_bg = "#eef6ff" if is_browse else self.panel_bg_default

        self.left_mode_frame.config(bg=left_bg)
        self.right_mode_frame.config(bg=right_bg)
        self.drag_menu_frame.config(bg=left_bg)
        self.drag_columns_frame.config(bg=left_bg)
        self.works_col_frame.config(bg=left_bg)
        self.news_col_frame.config(bg=left_bg)
        self.home_col_frame.config(bg=left_bg)

    def _setup_drop_support(self):
        self._drop_enabled = False
        if not DND_FILES:
            self._set_drop_unsupported_text()
            return
        if not hasattr(self.parent, "drop_target_register"):
            self._set_drop_unsupported_text()
            return
        try:
            self.drop_memo_zone.drop_target_register(DND_FILES)
            self.drop_list_zone.drop_target_register(DND_FILES)
            self.drop_detail_zone.drop_target_register(DND_FILES)
            self.drop_content_zone.drop_target_register(DND_FILES)
            self.news_drop_list_zone.drop_target_register(DND_FILES)
            self.news_drop_content_zone.drop_target_register(DND_FILES)
            self.news_press_zone.drop_target_register(DND_FILES)
            self.home_drop_image_zone.drop_target_register(DND_FILES)
            self.drop_memo_zone.dnd_bind("<<Drop>>", self._on_drop_memo)
            self.drop_list_zone.dnd_bind("<<Drop>>", lambda e: self._on_drop_images(e, "list"))
            self.drop_detail_zone.dnd_bind("<<Drop>>", lambda e: self._on_drop_images(e, "detail"))
            self.drop_content_zone.dnd_bind("<<Drop>>", lambda e: self._on_drop_images(e, "content"))
            self.news_drop_list_zone.dnd_bind("<<Drop>>", lambda e: self._on_drop_images(e, "news_list"))
            self.news_drop_content_zone.dnd_bind("<<Drop>>", lambda e: self._on_drop_images(e, "news_content"))
            self.news_press_zone.dnd_bind("<<Drop>>", self._on_drop_news_press)
            self.home_drop_image_zone.dnd_bind("<<Drop>>", lambda _e: self._append_log("HOME 입력 규칙은 다음 단계에서 연결 예정입니다."))
            self._drop_enabled = True
        except Exception:
            self._set_drop_unsupported_text()

    def _set_drop_unsupported_text(self):
        self.drop_memo_zone.config(text="메모 텍스트(.txt)\n(미지원 환경 - 클릭 선택)\n↓")
        self.drop_list_zone.config(text="리스트 이미지\n(미지원 환경 - 클릭 선택)\n↓")
        self.drop_detail_zone.config(text="상세 이미지\n(미지원 환경 - 클릭 선택)\n↓")
        self.drop_content_zone.config(text="내용 이미지\n(미지원 환경 - 클릭 선택)\n↓")
        self.news_drop_list_zone.config(text="리스트 이미지\n(미지원 환경 - 클릭 선택)\n↓")
        self.news_drop_content_zone.config(text="내용 이미지\n(미지원 환경 - 클릭 선택)\n↓")
        self.news_press_zone.config(text="언론보도내용(.txt)\n(미지원 환경 - 클릭 선택)\n↓")
        self.home_drop_image_zone.config(text="이미지\n(미지원 환경 - 클릭 선택)\n↓")

    def _on_drop_memo(self, event):
        if self.input_mode.get() != "drop":
            return
        if not (self.menu_works_var.get() or self.menu_news_var.get()):
            return
        paths = self._parse_dnd_paths(getattr(event, "data", ""))
        if not paths:
            self._append_log("드롭된 메모 경로를 인식하지 못했습니다.")
            return
        memo_path = paths[0]
        self._set_memo_from_file(memo_path)

    def _on_drop_images(self, event, target: str):
        if self.input_mode.get() != "drop":
            return
        if target in ("list", "detail", "content") and not self.menu_works_var.get():
            return
        if target in ("news_list", "news_content") and not self.menu_news_var.get():
            return
        paths = self._parse_dnd_paths(getattr(event, "data", ""))
        if not paths:
            self._append_log("드롭된 경로를 인식하지 못했습니다.")
            return
        image_paths = [p for p in paths if self._is_supported_image(p)]
        if not image_paths:
            self._append_log("이미지 파일만 드롭할 수 있습니다.")
            return

        if target == "list":
            self.manual_list_image = image_paths[0]
            self._append_log(f"리스트 이미지 선택: {os.path.basename(self.manual_list_image)}")
        elif target == "detail":
            self.manual_detail_image = image_paths[0]
            self._append_log(f"상세 이미지 선택: {os.path.basename(self.manual_detail_image)}")
        elif target == "news_list":
            self.manual_news_list_image = image_paths[0]
            self._append_log(f"NEWS 리스트 이미지 선택: {os.path.basename(self.manual_news_list_image)}")
        elif target == "news_content":
            self.manual_news_content_images.extend(image_paths)
            self.manual_news_content_images = self._dedupe_keep_order(self.manual_news_content_images)
            self._append_log(f"NEWS 내용 이미지 {len(image_paths)}개 추가됨")
        else:
            self.manual_content_images.extend(image_paths)
            self.manual_content_images = self._dedupe_keep_order(self.manual_content_images)
            self._append_log(f"내용 이미지 {len(image_paths)}개 추가됨")

        self._refresh_manual_drop_labels()
        self._show_manual_images()

    def _parse_dnd_paths(self, data: str) -> list[str]:
        text = (data or "").strip()
        if not text:
            return []
        try:
            parts = list(self.parent.tk.splitlist(text))
        except Exception:
            parts = [text]
        normalized = []
        for p in parts:
            p = p.strip().strip("{}")
            if p:
                normalized.append(p)
        return normalized

    def _is_supported_image(self, path: str) -> bool:
        if not os.path.isfile(path):
            return False
        ext = os.path.splitext(path)[1].lower()
        return ext in UploaderImageService.IMAGE_EXTENSIONS

    def _dedupe_keep_order(self, paths: list[str]) -> list[str]:
        seen = set()
        result = []
        for p in paths:
            if p not in seen:
                seen.add(p)
                result.append(p)
        return result

    def _pick_manual_single(self, target: str):
        if target in ("list", "detail") and not self.menu_works_var.get():
            return
        if target == "news_list" and not self.menu_news_var.get():
            return
        file_path = filedialog.askopenfilename(
            title="이미지 파일 선택",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")],
        )
        if not file_path:
            return
        if target == "list":
            self.manual_list_image = file_path
            self._append_log(f"리스트 이미지 선택: {os.path.basename(file_path)}")
        elif target == "news_list":
            self.manual_news_list_image = file_path
            self._append_log(f"NEWS 리스트 이미지 선택: {os.path.basename(file_path)}")
        else:
            self.manual_detail_image = file_path
            self._append_log(f"상세 이미지 선택: {os.path.basename(file_path)}")
        self._refresh_manual_drop_labels()
        self._show_manual_images()

    def _pick_memo_file(self):
        if not (self.menu_works_var.get() or self.menu_news_var.get()):
            return
        file_path = filedialog.askopenfilename(
            title="메모 텍스트 파일 선택",
            filetypes=[("Text Files", "*.txt")],
        )
        if not file_path:
            return
        self._set_memo_from_file(file_path)

    def _set_memo_from_file(self, file_path: str):
        if not os.path.isfile(file_path):
            self._append_log(f"유효한 메모 파일이 아닙니다: {file_path}")
            return
        if not file_path.lower().endswith(".txt"):
            self._append_log("메모는 .txt 파일만 사용할 수 있습니다.")
            return
        try:
            self.memo = MemoParser.parse(file_path)
            self.memo_file_path = file_path
            self._show_memo_preview()
            self._refresh_manual_drop_labels()
            self.upload_btn.config(state="normal")
            self._append_log(f"메모 파일 선택: {os.path.basename(file_path)}")
        except Exception as e:
            self.memo = None
            self.memo_file_path = ""
            self._append_log(f"메모 파싱 오류: {e}")

    def _pick_manual_content(self, menu: str = "works"):
        if menu == "works" and not self.menu_works_var.get():
            return
        if menu == "news" and not self.menu_news_var.get():
            return
        files = filedialog.askopenfilenames(
            title="내용 이미지 선택(복수 선택 가능)",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")],
        )
        if not files:
            return
        if menu == "news":
            self.manual_news_content_images.extend(list(files))
            self.manual_news_content_images = self._dedupe_keep_order(self.manual_news_content_images)
            self._append_log(f"NEWS 내용 이미지 {len(files)}개 추가됨")
        else:
            self.manual_content_images.extend(list(files))
            self.manual_content_images = self._dedupe_keep_order(self.manual_content_images)
            self._append_log(f"내용 이미지 {len(files)}개 추가됨")
        self._refresh_manual_drop_labels()
        self._show_manual_images()

    def _pick_news_press_file(self):
        if not self.menu_news_var.get():
            return
        file_path = filedialog.askopenfilename(
            title="언론보도내용 텍스트 파일 선택",
            filetypes=[("Text Files", "*.txt")],
        )
        if not file_path:
            return
        self._set_news_press_file(file_path)

    def _set_news_press_file(self, file_path: str):
        if not os.path.isfile(file_path):
            self._append_log(f"유효한 텍스트 파일이 아닙니다: {file_path}")
            return
        if not file_path.lower().endswith(".txt"):
            self._append_log("언론보도내용은 .txt 파일만 사용할 수 있습니다.")
            return
        self.manual_news_press_file = file_path
        self._refresh_manual_drop_labels()
        self._append_log(f"NEWS 언론보도내용 파일 선택: {os.path.basename(file_path)}")

    def _on_drop_news_press(self, event):
        if self.input_mode.get() != "drop":
            return
        if not self.menu_news_var.get():
            return
        paths = self._parse_dnd_paths(getattr(event, "data", ""))
        if not paths:
            self._append_log("드롭된 경로를 인식하지 못했습니다.")
            return
        txt_paths = [p for p in paths if os.path.isfile(p) and p.lower().endswith(".txt")]
        if not txt_paths:
            self._append_log("언론보도내용은 .txt 파일만 드롭할 수 있습니다.")
            return
        self._set_news_press_file(txt_paths[0])

    def _clear_manual_images(self):
        self.manual_list_image = ""
        self.manual_detail_image = ""
        self.manual_content_images = []
        self.manual_news_list_image = ""
        self.manual_news_content_images = []
        self.manual_news_press_file = ""
        self._refresh_manual_drop_labels()
        if self.input_mode.get() == "drop":
            self.image_listbox.delete(0, "end")
        self._append_log("드롭 이미지 선택을 초기화했습니다.")

    def _refresh_manual_drop_labels(self):
        memo_text = "메모 텍스트(.txt)\n(파일 1개 드롭)\n↓"
        list_text = "리스트 이미지\n(이미지 파일 1개 드롭)\n↓"
        detail_text = "상세 이미지\n(이미지 파일 1개 드롭)\n↓"
        content_text = "내용 이미지\n(여러 이미지 파일 드롭가능)\n↓"
        news_list_text = "리스트 이미지\n(이미지 파일 1개 드롭)\n↓"
        news_content_text = "내용 이미지\n(여러 이미지 파일 드롭)\n↓"
        news_press_text = "언론보도내용(.txt)\n(파일 1개 드롭)\n↓"
        if self.memo_file_path:
            memo_text = f"메모 텍스트(.txt)\n{os.path.basename(self.memo_file_path)}\n↓"
        if self.manual_list_image:
            list_text = f"리스트 이미지\n{os.path.basename(self.manual_list_image)}\n↓"
        if self.manual_detail_image:
            detail_text = f"상세 이미지\n{os.path.basename(self.manual_detail_image)}\n↓"
        if self.manual_content_images:
            content_text = f"내용 이미지\n{len(self.manual_content_images)}개 선택됨\n↓"
        if self.manual_news_list_image:
            news_list_text = f"리스트 이미지\n{os.path.basename(self.manual_news_list_image)}\n↓"
        if self.manual_news_content_images:
            news_content_text = f"내용 이미지\n{len(self.manual_news_content_images)}개 선택됨\n↓"
        if self.manual_news_press_file:
            news_press_text = f"언론보도내용(.txt)\n{os.path.basename(self.manual_news_press_file)}\n↓"
        self.drop_memo_zone.config(text=memo_text)
        self.drop_list_zone.config(text=list_text)
        self.drop_detail_zone.config(text=detail_text)
        self.drop_content_zone.config(text=content_text)
        self.news_drop_list_zone.config(text=news_list_text)
        self.news_drop_content_zone.config(text=news_content_text)
        self.news_press_zone.config(text=news_press_text)

    def _use_folder_path(self, path: str):
        self.folder_path = path
        self.folder_label.config(text=path, foreground="black")

        memo_file = self._find_memo_file(path)
        if memo_file:
            try:
                self.memo = MemoParser.parse(memo_file)
                self.memo_file_path = memo_file
                self._show_memo_preview()
                self._refresh_manual_drop_labels()
            except Exception as e:
                self._append_log(f"메모 파싱 오류: {e}")
                self.memo = None
                self.memo_file_path = ""
        else:
            self._append_log("메모 파일(.txt)을 찾지 못했습니다.")
            self.memo = None
            self.memo_file_path = ""

        self._scan_images(path)
        if self.memo:
            self.upload_btn.config(state="normal")

    def _find_memo_file(self, folder_path: str) -> str | None:
        """Find the first .txt file in the folder."""
        for f in os.listdir(folder_path):
            if f.lower().endswith(".txt"):
                return os.path.join(folder_path, f)
        return None

    def _show_memo_preview(self):
        """Display parsed memo data in the preview text widget."""
        if not self.memo:
            return
        self.memo_text.config(state="normal")
        self.memo_text.delete("1.0", "end")

        # Import detection methods from WorksUploader
        from works_uploader import WorksUploader
        
        # Auto-detect MARKET, LOCATION and Year
        works_title = self.memo.제목 or self.memo.프로젝트명
        detected_market = WorksUploader._detect_market(self.memo.용도, works_title)
        detected_location = WorksUploader._detect_location(self.memo.대지위치)
        detected_year = WorksUploader._detect_year_range(self.memo.설계준공)

        lines = [
            f"노출여부: {self.memo.노출여부}",
            f"카테고리: {self.memo.카테고리}",
            f"[자동감지] MARKET: {', '.join(detected_market) if detected_market else '(감지 실패)'} ← 용도: {self.memo.용도}",
            f"[자동감지] LOCATION: {detected_location or '(감지 실패)'} ← 대지위치: {self.memo.대지위치}",
            f"[자동감지] Year: {detected_year or '(감지 실패)'} ← 설계/준공: {self.memo.설계준공}",
            "",
            f"제목(자동추출): {self.memo.제목}",
            f"프로젝트명: {self.memo.프로젝트명}",
            f"고객사: {self.memo.고객사}",
            f"대지위치: {self.memo.대지위치}",
            f"용도: {self.memo.용도}",
            f"대지면적: {self.memo.대지면적}",
            f"건축면적: {self.memo.건축면적}",
            f"연면적: {self.memo.연면적}",
            f"규모: {self.memo.규모}",
            f"세대: {self.memo.세대}",
            f"설계/준공: {self.memo.설계준공}",
            "",
            f"설계소묘:",
            self.memo.설계소묘,
        ]
        self.memo_text.insert("1.0", "\n".join(lines))
        self.memo_text.config(state="disabled")

    def _scan_images(self, folder_path: str):
        """Scan and display classified images."""
        self.image_listbox.delete(0, "end")
        try:
            classified = UploaderImageService.scan_images(folder_path)

            if classified["list_image"]:
                self.image_listbox.insert("end", f"[리스트] {os.path.basename(classified['list_image'])}")

            if classified["detail_image"]:
                self.image_listbox.insert("end", f"[상세]   {os.path.basename(classified['detail_image'])}")

            for img in classified["content_images"]:
                self.image_listbox.insert("end", f"[내용]   {os.path.basename(img)}")

            self.image_listbox.insert("end", "── 에디터 삽입 순서 ──")
            for img in classified["editor_images"]:
                self.image_listbox.insert("end", f"  [에디터] {os.path.basename(img)}")

            total = (
                (1 if classified["list_image"] else 0)
                + (1 if classified["detail_image"] else 0)
                + len(classified["content_images"])
            )
            self._append_log(f"이미지 {total}개 검색됨 (에디터용 {len(classified['editor_images'])}개)")
        except Exception as e:
            self._append_log(f"이미지 스캔 오류: {e}")

    def _show_manual_images(self):
        """Display manually selected drop-mode images."""
        self.image_listbox.delete(0, "end")
        if self.manual_news_list_image or self.manual_news_content_images:
            self.image_listbox.insert("end", "[NEWS]")
            if self.manual_news_list_image:
                self.image_listbox.insert("end", f"[리스트] {os.path.basename(self.manual_news_list_image)}")
            for img in self.manual_news_content_images:
                self.image_listbox.insert("end", f"[내용]   {os.path.basename(img)}")
            self.image_listbox.insert("end", "")

        if self.manual_list_image:
            self.image_listbox.insert("end", "[WORKS]")
            self.image_listbox.insert("end", f"[리스트] {os.path.basename(self.manual_list_image)}")
        if self.manual_detail_image:
            if not self.manual_list_image:
                self.image_listbox.insert("end", "[WORKS]")
            self.image_listbox.insert("end", f"[상세]   {os.path.basename(self.manual_detail_image)}")
        works_header_drawn_for_content = self.manual_list_image or self.manual_detail_image
        for img in self.manual_content_images:
            if not works_header_drawn_for_content:
                self.image_listbox.insert("end", "[WORKS]")
                works_header_drawn_for_content = True
            self.image_listbox.insert("end", f"[내용]   {os.path.basename(img)}")

        if self.manual_list_image or self.manual_content_images:
            self.image_listbox.insert("end", "── 에디터 삽입 순서(WORKS) ──")
            if self.manual_list_image:
                self.image_listbox.insert("end", f"  [에디터] {os.path.basename(self.manual_list_image)}")
            for img in self.manual_content_images:
                self.image_listbox.insert("end", f"  [에디터] {os.path.basename(img)}")

    # ── Upload process ──

    def _is_news_upload_requested(self) -> bool:
        if not self.menu_news_var.get():
            return False
        youtube_id = self.news_youtube_entry.get().strip()
        return bool(self.manual_news_list_image or self.manual_news_content_images or youtube_id)

    def _is_works_upload_requested(self) -> bool:
        if not self.menu_works_var.get():
            return False
        if self.input_mode.get() == "browse":
            return bool(self.folder_path)
        return bool(self.memo or self.manual_list_image or self.manual_detail_image or self.manual_content_images)

    def _start_upload(self):
        """Start the upload process in a background thread."""
        user_id = self.id_entry.get().strip()
        password = self.pw_entry.get().strip()
        works_requested = self._is_works_upload_requested()
        news_requested = self._is_news_upload_requested()

        if not user_id or not password:
            messagebox.showwarning("입력 필요", "아이디와 비밀번호를 입력해주세요.")
            return

        if not works_requested and not news_requested:
            messagebox.showwarning("입력 없음", "WORKS 또는 NEWS 업로드 대상을 먼저 선택해주세요.")
            return

        if works_requested:
            if not self.memo:
                messagebox.showwarning("메모 없음", "메모(.txt)가 포함된 프로젝트 폴더를 먼저 선택해주세요.")
                return
            if self.input_mode.get() == "browse":
                if not self.folder_path:
                    messagebox.showwarning("폴더 없음", "프로젝트 폴더를 선택해주세요.")
                    return
            else:
                if not self.manual_list_image:
                    messagebox.showwarning("리스트 이미지 없음", "리스트 이미지를 드래그 앤 드롭 해주세요.")
                    return
                if not self.manual_detail_image:
                    messagebox.showwarning("상세 이미지 없음", "상세 이미지를 드래그 앤 드롭 해주세요.")
                    return

        if news_requested and self.input_mode.get() == "drop" and not self.manual_news_list_image:
            messagebox.showwarning("NEWS 리스트 이미지 없음", "NEWS 리스트 이미지를 드래그 앤 드롭 해주세요.")
            return

        self.upload_btn.config(state="disabled")
        self.progress_bar["value"] = 0
        self._set_progress_label("업로드 준비 중...")

        self._upload_thread = threading.Thread(
            target=self._upload_worker,
            args=(user_id, password),
            daemon=True,
        )
        self._upload_thread.start()

    def _upload_worker(self, user_id: str, password: str):
        """Background worker for the upload process."""
        try:
            works_requested = self._is_works_upload_requested()
            news_requested = self._is_news_upload_requested()

            # Clean up previous temp files if any
            if self._prepared:
                self._prepared.cleanup()
                self._prepared = None
            if self._prepared_news:
                self._prepared_news.cleanup()
                self._prepared_news = None

            # Step 1: Prepare images (20%)
            self._update_progress(5, "이미지 리사이즈 중...")
            if works_requested:
                if self.input_mode.get() == "browse":
                    self._prepared = UploaderImageService.prepare_images(self.folder_path)
                else:
                    self._prepared = UploaderImageService.prepare_images_from_manual(
                        list_image=self.manual_list_image,
                        detail_image=self.manual_detail_image,
                        content_images=self.manual_content_images,
                    )

            if news_requested and self.input_mode.get() == "drop" and (self.manual_news_list_image or self.manual_news_content_images):
                self._prepared_news = UploaderImageService.prepare_news_images_from_manual(
                    list_image=self.manual_news_list_image,
                    content_images=self.manual_news_content_images,
                )
                if self._prepared_news.list_image:
                    self._thread_safe_log("NEWS 리스트 이미지 400px 리사이즈 완료")
            self._update_progress(20, "이미지 준비 완료")

            # Step 2: Start browser (30%)
            self._update_progress(25, "브라우저 시작 중...")
            self.uploader = WorksUploader(log_callback=self._thread_safe_log)
            self.uploader.start_browser()
            self._update_progress(35, "브라우저 시작됨")

            # Step 3: Login (50%)
            self._update_progress(40, "로그인 중...")
            self.uploader.login(user_id, password)
            self._update_progress(50, "로그인 완료")

            if works_requested and self._prepared:
                # Step 4: Navigate to WORKS register page
                self._update_progress(55, "WORKS 등록 페이지로 이동 중...")
                self.uploader.navigate_to_register()
                self._update_progress(65, "WORKS 등록 페이지 도착")

                # Step 5: Fill WORKS form
                self._update_progress(70, "WORKS 폼 작성 중...")
                self.uploader.fill_form(self.memo, self._prepared)
                self._update_progress(90, "WORKS 폼 작성 완료")

            if news_requested:
                # Open NEWS register in a new window after login
                self._update_progress(92, "NEWS 등록 페이지 새 창 여는 중...")
                self.uploader.open_news_register_in_new_window()
                self._update_progress(95, "NEWS 폼 작성 중...")

                news_title = ""
                news_category_name = ""
                news_category_checkbox = "HAEMA NEWS"
                if self.memo:
                    news_title = (self.memo.뉴스제목 or self.memo.제목 or self.memo.프로젝트명 or "").strip()
                    news_category_name = (self.memo.뉴스카테고리명 or news_title).strip()
                    news_category_checkbox = (self.memo.뉴스카테고리체크 or "HAEMA NEWS").strip()

                self.uploader.fill_news_form(
                    title=news_title,
                    category_name=news_category_name,
                    category_checkbox=news_category_checkbox,
                    youtube_id=self.news_youtube_entry.get().strip(),
                    list_image=self._prepared_news.list_image if self._prepared_news else None,
                    content_images=self._prepared_news.content_images if self._prepared_news else [],
                )
                self._update_progress(97, "NEWS 등록 페이지 작성 완료")

            # Done
            self._update_progress(100, "완료! 브라우저에서 내용을 확인 후 등록 버튼을 눌러주세요.")

        except WorksUploaderError as e:
            self._thread_safe_log(f"오류: {e}")
            self._update_progress(0, f"오류: {e}")
        except Exception as e:
            self._thread_safe_log(f"예상치 못한 오류: {e}")
            self._update_progress(0, f"오류 발생")
        finally:
            # Re-enable button (don't clean up browser or temp files - user needs to submit first)
            self.parent.after(0, lambda: self.upload_btn.config(state="normal"))

    # ── UI update helpers (thread-safe) ──

    def _update_progress(self, value: int, message: str):
        """Update progress bar and label from any thread."""
        self.parent.after(0, lambda: self._set_progress(value, message))

    def _set_progress(self, value: int, message: str):
        """Set progress bar value and label text (main thread only)."""
        self.progress_bar["value"] = value
        self.progress_label.config(text=message)

    def _set_progress_label(self, message: str):
        """Set just the progress label text."""
        self.progress_label.config(text=message)

    def _thread_safe_log(self, message: str):
        """Append to log from any thread."""
        self.parent.after(0, lambda: self._append_log(message))

    def _append_log(self, message: str):
        """Append a message to the log text widget."""
        self.log_text.config(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def cleanup(self):
        """Clean up resources."""
        if self._prepared:
            self._prepared.cleanup()
            self._prepared = None
        if self._prepared_news:
            self._prepared_news.cleanup()
            self._prepared_news = None
        if self.uploader:
            self.uploader.close_browser()
