"""Fluent Design Pages for HyperDow11 (modeled after pyBlackPearl's SmoothScrollArea + CardWidget layout)."""

from __future__ import annotations

import datetime
import html
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    ComboBox,
    FluentIcon,
    LineEdit,
    PrimaryPushButton,
    PushButton,
    SearchLineEdit,
    SimpleCardWidget,
    SmoothScrollArea,
    StrongBodyLabel,
    SubtitleLabel,
    SwitchButton,
    TitleLabel,
    TransparentToolButton,
    isDarkTheme,
)

from hyperdow11 import __app_name__, __version__
from hyperdow11.gui.widgets import (
    EmptyStateCard,
    ErrorBannerCard,
    OptionToggleCard,
    SkeletonCard,
    StatusBadge,
)


def _init_scroll_page(parent_widget: QFrame, object_name: str) -> QVBoxLayout:
    """Creates a transparent SmoothScrollArea layout identical to pyBlackPearl's Fluent pages."""
    parent_widget.setObjectName(object_name)
    outer = QVBoxLayout(parent_widget)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    scroll = SmoothScrollArea(parent_widget)
    scroll.setWidgetResizable(True)
    scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
    scroll.viewport().setStyleSheet("background: transparent;")

    container = QWidget()
    container.setObjectName(f"{object_name}_container")
    container.setStyleSheet(f"#{object_name}_container {{ background: transparent; }}")
    layout = QVBoxLayout(container)
    layout.setContentsMargins(24, 20, 24, 24)
    layout.setSpacing(12)
    layout.setAlignment(Qt.AlignTop)

    scroll.setWidget(container)
    outer.addWidget(scroll)
    return layout


class DashboardPage(QFrame):
    """Home Dashboard: System Overview Card + Preset Selector + LTSC 2024 Core Options."""

    refresh_requested = Signal()
    preset_selected = Signal(str)
    select_all_requested = Signal()
    clear_all_requested = Signal()

    def __init__(self, catalog: Dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.catalog = catalog
        self.cards: Dict[str, OptionToggleCard] = {}
        self._suppress_preset = False

        layout = _init_scroll_page(self, "dashboard_page")

        # Header row (mirrors pyBlackPearl Hardware Info header + Sync button)
        header = QHBoxLayout()
        header.setSpacing(12)
        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        title_col.addWidget(TitleLabel(f"{__app_name__}", self))
        title_col.addWidget(CaptionLabel("Công cụ khôi phục trọn bộ Windows 11 LTSC 2024 & Better-Skill chọn option riêng biệt", self))
        header.addLayout(title_col, stretch=1)

        self.refresh_btn = TransparentToolButton(FluentIcon.SYNC, self)
        self.refresh_btn.setToolTip("Quét lại trạng thái máy & gói đã cài")
        self.refresh_btn.setFixedSize(36, 36)
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn, alignment=Qt.AlignVCenter)
        layout.addLayout(header)

        # Error State Banner (hidden by default)
        self.error_banner = ErrorBannerCard(self)
        self.error_banner.retry_button.clicked.connect(self.refresh_requested.emit)
        layout.addWidget(self.error_banner)

        # Loading State Skeleton Card
        self.loading_skeleton = SkeletonCard("Đang quét hệ điều hành, WinGet, Microsoft Store và các gói đã cài...", self)
        self.loading_skeleton.hide()
        layout.addWidget(self.loading_skeleton)

        # System Overview Card (2x3 clean grid like pyBlackPearl info_card)
        layout.addWidget(SubtitleLabel("Thông tin hệ thống", self))
        self.info_card = CardWidget(self)
        info_grid = QGridLayout(self.info_card)
        info_grid.setContentsMargins(16, 16, 16, 16)
        info_grid.setHorizontalSpacing(24)
        info_grid.setVerticalSpacing(8)

        self.lbl_os = BodyLabel("Hệ điều hành: Đang tải...", self.info_card)
        self.lbl_role = BodyLabel("Quyền hiện tại: Đang tải...", self.info_card)
        self.lbl_winget = BodyLabel("WinGet CLI: Đang tải...", self.info_card)
        self.lbl_store = BodyLabel("Microsoft Store: Đang tải...", self.info_card)
        self.lbl_disk = BodyLabel("Ổ hệ thống trống: —", self.info_card)
        self.lbl_bs = BodyLabel("Better-Skill: Đang tải...", self.info_card)

        info_grid.addWidget(self.lbl_os, 0, 0)
        info_grid.addWidget(self.lbl_role, 0, 1)
        info_grid.addWidget(self.lbl_winget, 1, 0)
        info_grid.addWidget(self.lbl_store, 1, 1)
        info_grid.addWidget(self.lbl_disk, 2, 0)
        info_grid.addWidget(self.lbl_bs, 2, 1)
        layout.addWidget(self.info_card)

        # Quick Preset Card
        layout.addSpacing(4)
        layout.addWidget(SubtitleLabel("Chọn nhanh cấu hình (Preset)", self))
        preset_card = SimpleCardWidget(self)
        preset_row = QHBoxLayout(preset_card)
        preset_row.setContentsMargins(16, 12, 16, 12)
        preset_row.setSpacing(12)

        preset_text = QVBoxLayout()
        preset_text.setSpacing(4)
        preset_text.addWidget(StrongBodyLabel("Nạp nhanh gói cấu hình mẫu", preset_card))
        preset_text.addWidget(CaptionLabel("Sau khi chọn Preset, bạn vẫn có thể bật/tắt tự do từng mục riêng ở các trang bên trái.", preset_card))
        preset_row.addLayout(preset_text, stretch=1)

        self.preset_combo = ComboBox(preset_card)
        self.preset_combo.setMinimumWidth(220)
        self._preset_keys = ["minimal", "standard", "full", "better_skill", "custom"]
        self.preset_combo.addItems(
            [
                "Minimal LTSC (Cốt lõi)",
                "Standard (Khuyến nghị)",
                "Full Stack (Toàn diện)",
                "Better-Skill Suite",
                "Tùy chỉnh thủ công",
            ]
        )
        self.preset_combo.setCurrentIndex(1)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_index_changed)
        preset_row.addWidget(self.preset_combo)

        self.select_all_btn = PushButton("Chọn hết", preset_card)
        self.select_all_btn.clicked.connect(self.select_all_requested.emit)
        preset_row.addWidget(self.select_all_btn)

        self.clear_all_btn = PushButton("Bỏ hết", preset_card)
        self.clear_all_btn.clicked.connect(self.clear_all_requested.emit)
        preset_row.addWidget(self.clear_all_btn)
        layout.addWidget(preset_card)

        # LTSC 2024 Core Options Section
        layout.addSpacing(4)
        layout.addWidget(SubtitleLabel("Lõi Windows 11 Enterprise LTSC 2024", self))
        for opt in catalog["options"]:
            if opt["group"] == "ltsc_core":
                card = OptionToggleCard(opt, self)
                self.cards[opt["id"]] = card
                layout.addWidget(card)

        layout.addStretch(1)

    def _on_preset_index_changed(self, idx: int) -> None:
        if self._suppress_preset or idx < 0 or idx >= len(self._preset_keys):
            return
        key = self._preset_keys[idx]
        if key != "custom":
            self.preset_selected.emit(key)

    def set_preset_display(self, key: str) -> None:
        self._suppress_preset = True
        try:
            idx = self._preset_keys.index(key) if key in self._preset_keys else self._preset_keys.index("custom")
            self.preset_combo.setCurrentIndex(idx)
        finally:
            self._suppress_preset = False

    def set_loading(self, loading: bool) -> None:
        self.loading_skeleton.setVisible(loading)
        self.refresh_btn.setEnabled(not loading)

    def show_error(self, message: str) -> None:
        self.error_banner.set_error(message)

    def clear_error(self) -> None:
        self.error_banner.hide()

    def update_system_info(self, probe_data: Dict[str, Any]) -> None:
        env = probe_data.get("env_info", {})
        wg = probe_data.get("wg_status", {})
        st = probe_data.get("st_status", {})
        states = probe_data.get("item_states", {})

        ltsc_tag = "LTSC" if env.get("is_ltsc") else "Non-LTSC"
        self.lbl_os.setText(f"Hệ điều hành: {env.get('os_caption', 'Windows')} (Build {env.get('build_number', 0)}, {env.get('architecture', 'x64')}, {ltsc_tag})")
        self.lbl_role.setText("Quyền hiện tại: Administrator (Đã nâng quyền)" if env.get("is_admin") else "Quyền hiện tại: User thường (Cần Admin cho lõi LTSC)")
        self.lbl_winget.setText(f"WinGet CLI: Đã cài ({wg.get('version')})" if wg.get("installed") else "WinGet CLI: Chưa cài đặt")
        self.lbl_store.setText(f"Microsoft Store: Đã cài ({st.get('store_version')})" if st.get("store_installed") else "Microsoft Store: Chưa cài đặt")
        self.lbl_disk.setText(f"Ổ hệ thống trống: {env.get('free_disk_gb', 0.0)} GB")
        self.lbl_bs.setText("Better-Skill: Đã đồng bộ vào ~/.gemini/" if states.get("bs.skills") == "INSTALLED" else "Better-Skill: Chưa đồng bộ")


class OptionListPage(QFrame):
    """Searchable, grouped Fluent option page (used for Apps/Codecs, Gaming/System, and Better-Skill)."""

    toggle_page_requested = Signal(list)
    workspace_changed = Signal(str)

    def __init__(
        self,
        object_name: str,
        page_title: str,
        page_subtitle: str,
        catalog: Dict[str, Any],
        group_ids: Sequence[str],
        include_workspace_picker: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.group_ids = list(group_ids)
        self.cards: Dict[str, OptionToggleCard] = {}
        self._section_widgets: List[Tuple[QWidget, List[OptionToggleCard]]] = []
        self.workspace_edit: Optional[LineEdit] = None

        layout = _init_scroll_page(self, object_name)

        # Header + Search + Toggle All Row
        layout.addWidget(TitleLabel(page_title, self))
        layout.addWidget(CaptionLabel(page_subtitle, self))

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)
        self.search_edit = SearchLineEdit(self)
        self.search_edit.setPlaceholderText("Tìm theo tên, ID hoặc mô tả tính năng...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._apply_filter)
        toolbar.addWidget(self.search_edit, stretch=1)

        self.toggle_all_btn = PushButton("Chọn / Bỏ cả trang", self)
        self.toggle_all_btn.clicked.connect(lambda: self.toggle_page_requested.emit(list(self.cards.keys())))
        toolbar.addWidget(self.toggle_all_btn)
        layout.addLayout(toolbar)

        # Optional Workspace Picker Card (for Better-Skill .agents/ injection)
        if include_workspace_picker:
            ws_card = SimpleCardWidget(self)
            ws_row = QHBoxLayout(ws_card)
            ws_row.setContentsMargins(16, 12, 16, 12)
            ws_row.setSpacing(12)

            ws_col = QVBoxLayout()
            ws_col.setSpacing(4)
            ws_col.addWidget(StrongBodyLabel("Thư mục dự án (.agents/ Workspace — Tùy chọn)", ws_card))
            ws_col.addWidget(CaptionLabel("Nếu chọn thư mục dự án, bs.skills sẽ tự động đồng bộ thêm thư mục .agents/ vào đó.", ws_card))
            ws_row.addLayout(ws_col, stretch=1)

            self.workspace_edit = LineEdit(ws_card)
            self.workspace_edit.setPlaceholderText("Để trống nếu chỉ cài Global (~/.gemini/)")
            self.workspace_edit.setMinimumWidth(240)
            self.workspace_edit.textChanged.connect(self.workspace_changed.emit)
            ws_row.addWidget(self.workspace_edit)

            browse_btn = PushButton(FluentIcon.FOLDER, "Chọn...", ws_card)
            browse_btn.clicked.connect(self._browse_workspace)
            ws_row.addWidget(browse_btn)

            clear_ws_btn = TransparentToolButton(FluentIcon.CLOSE, ws_card)
            clear_ws_btn.setToolTip("Xóa thư mục Workspace")
            clear_ws_btn.clicked.connect(lambda: self.workspace_edit.clear() if self.workspace_edit else None)
            ws_row.addWidget(clear_ws_btn)
            layout.addWidget(ws_card)

        # Grouped Option Sections
        grp_meta = {g["id"]: g for g in catalog["groups"]}
        for gid in self.group_ids:
            g_opts = [opt for opt in catalog["options"] if opt["group"] == gid]
            if not g_opts:
                continue
            sec_title = SubtitleLabel(grp_meta[gid]["title"], self)
            layout.addSpacing(4)
            layout.addWidget(sec_title)

            sec_cards: List[OptionToggleCard] = []
            for opt in g_opts:
                card = OptionToggleCard(opt, self)
                self.cards[opt["id"]] = card
                sec_cards.append(card)
                layout.addWidget(card)
            self._section_widgets.append((sec_title, sec_cards))

        # Empty State Card (hidden unless filter yields 0 items)
        self.empty_state_card = EmptyStateCard(self)
        self.empty_state_card.cta_button.clicked.connect(self.search_edit.clear)
        self.empty_state_card.hide()
        layout.addWidget(self.empty_state_card)

        layout.addStretch(1)

    def _browse_workspace(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục dự án cho Better-Skill (.agents/)")
        if folder and self.workspace_edit is not None:
            self.workspace_edit.setText(folder)

    def _apply_filter(self, query: str) -> None:
        any_visible = False
        for sec_title, sec_cards in self._section_widgets:
            sec_any = False
            for card in sec_cards:
                matched = card.matches_query(query)
                card.setVisible(matched)
                if matched:
                    sec_any = True
                    any_visible = True
            sec_title.setVisible(sec_any)
        self.empty_state_card.setVisible(not any_visible)


class DebloatPage(QFrame):
    """Clean preview page for upcoming Windows 11 LTSC Debloat module."""

    def __init__(self, catalog: Dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.cards: Dict[str, OptionToggleCard] = {}
        layout = _init_scroll_page(self, "debloat_page")

        layout.addWidget(TitleLabel("Windows 11 LTSC Debloat", self))
        layout.addWidget(CaptionLabel("Kiến trúc plugin tối ưu hóa & giảm tải an toàn có Backup/Rollback từng mục", self))

        banner = CardWidget(self)
        b_lay = QVBoxLayout(banner)
        b_lay.setContentsMargins(20, 20, 20, 20)
        b_lay.setSpacing(8)
        b_lay.addWidget(SubtitleLabel("Sẵn sàng cho bước thiết kế Debloat tiếp theo", banner))
        b_lay.addWidget(
            BodyLabel(
                "Module Debloat (hyperdow11/modules/debloat.py) đã được thiết kế sẵn giao diện mở rộng với "
                "cơ chế phân loại mức rủi ro (An toàn / Trung bình / Nâng cao), sao lưu tự động trước khi áp dụng "
                "và hỗ trợ hoàn tác 1-click. Các tùy chọn cụ thể sẽ xuất hiện tại đây ngay sau khi chốt danh sách Debloat.",
                banner,
            )
        )
        layout.addWidget(banner)

        for opt in catalog["options"]:
            if opt["group"] == "debloat":
                card = OptionToggleCard(opt, self)
                self.cards[opt["id"]] = card
                layout.addWidget(card)

        layout.addStretch(1)


class ConsoleVerifyPage(QFrame):
    """Live Execution Console + Visual System Health Verification + Rollback controls."""

    verify_requested = Signal()
    rollback_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._verify_badges: List[StatusBadge] = []
        layout = _init_scroll_page(self, "console_page")

        header = QHBoxLayout()
        header.setSpacing(12)
        t_col = QVBoxLayout()
        t_col.setSpacing(4)
        t_col.addWidget(TitleLabel("Kiểm định & Nhật ký thực thi", self))
        t_col.addWidget(CaptionLabel("Theo dõi tiến trình cài đặt trực tiếp, kiểm tra sức khỏe WinGet/Store và hoàn tác Backup", self))
        header.addLayout(t_col, stretch=1)

        self.verify_button = PrimaryPushButton(FluentIcon.COMPLETED, "Kiểm tra sức khỏe", self)
        self.verify_button.clicked.connect(self.verify_requested.emit)
        header.addWidget(self.verify_button)

        self.rollback_button = PushButton(FluentIcon.HISTORY, "Hoàn tác (Rollback)", self)
        self.rollback_button.clicked.connect(self.rollback_requested.emit)
        header.addWidget(self.rollback_button)
        layout.addLayout(header)

        # Verify Health Summary Card
        layout.addWidget(SubtitleLabel("Kết quả kiểm định hệ thống (Verify)", self))
        self.verify_card = CardWidget(self)
        self.verify_layout = QVBoxLayout(self.verify_card)
        self.verify_layout.setContentsMargins(16, 16, 16, 16)
        self.verify_layout.setSpacing(8)
        self.verify_placeholder = CaptionLabel("Nhấn 'Kiểm tra sức khỏe' để đối soát WinGet, Microsoft Store, 9 Services, Store Policies và Better-Skill.", self.verify_card)
        self.verify_layout.addWidget(self.verify_placeholder)
        layout.addWidget(self.verify_card)

        # Live Execution Console Card
        log_hdr = QHBoxLayout()
        log_hdr.addWidget(SubtitleLabel("Nhật ký thực thi thời gian thực", self))
        log_hdr.addStretch(1)
        self.clear_log_btn = PushButton("Xóa nhật ký", self)
        log_hdr.addWidget(self.clear_log_btn)
        layout.addLayout(log_hdr)

        log_card = CardWidget(self)
        log_lay = QVBoxLayout(log_card)
        log_lay.setContentsMargins(12, 12, 12, 12)
        self.log_view = QTextEdit(log_card)
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(260)
        mono = QFont("Cascadia Mono", 9)
        mono.setStyleHint(QFont.Monospace)
        self.log_view.setFont(mono)
        self.log_view.setPlaceholderText("Nhật ký cài đặt / Dry-Run / Rollback sẽ hiển thị trực tiếp tại đây...")
        log_lay.addWidget(self.log_view)
        layout.addWidget(log_card, stretch=1)

        self.clear_log_btn.clicked.connect(self.log_view.clear)
        self.refresh_theme()

    def append_log(self, level: str, message: str) -> None:
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        dark = isDarkTheme()
        colors = {
            "OK": "#6EE7B7" if dark else "#15803D",
            "WARN": "#FCD34D" if dark else "#B45309",
            "ERROR": "#FCA5A5" if dark else "#B91C1C",
            "DRYRUN": "#7DD3FC" if dark else "#0369A1",
            "STEP": "#E4E4E7" if dark else "#18181B",
            "INFO": "#A1A1AA" if dark else "#52525B",
        }
        color = colors.get(level.upper(), colors["INFO"])
        safe_msg = html.escape(message)
        safe_lvl = html.escape(level.upper())
        line_html = f'<span style="color:#71717A;">[{ts}]</span> <span style="color:{color}; font-weight:600;">[{safe_lvl}]</span> <span style="color:{color};">{safe_msg}</span>'
        self.log_view.append(line_html)
        cursor = self.log_view.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_view.setTextCursor(cursor)

    def render_verify_result(self, result: Dict[str, Any]) -> None:
        while self.verify_layout.count():
            item = self.verify_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._verify_badges.clear()

        variant_map = {"PASS": "success", "WARN": "warning", "FAIL": "danger"}
        for chk in result.get("checks", []):
            row_w = QWidget(self.verify_card)
            row = QHBoxLayout(row_w)
            row.setContentsMargins(0, 2, 0, 2)
            row.setSpacing(12)

            badge = StatusBadge(chk["status"], variant=variant_map.get(chk["status"], "neutral"), parent=row_w)
            badge.setFixedWidth(74)
            self._verify_badges.append(badge)
            row.addWidget(badge)
            row.addWidget(StrongBodyLabel(chk["component"], row_w))
            row.addWidget(CaptionLabel(chk["detail"], row_w), stretch=1)
            self.verify_layout.addWidget(row_w)

        summary = BodyLabel(
            f"Tổng kết: {result.get('overall')}  (Đạt={result.get('pass_count', 0)}, Cảnh báo={result.get('warn_count', 0)}, Thiếu={result.get('fail_count', 0)})",
            self.verify_card,
        )
        self.verify_layout.addSpacing(4)
        self.verify_layout.addWidget(summary)

    def refresh_theme(self) -> None:
        dark = isDarkTheme()
        bg = "#141416" if dark else "#F8FAFC"
        fg = "#E4E4E7" if dark else "#18181B"
        border = "#2E2E32" if dark else "#CBD5E1"
        self.log_view.setStyleSheet(
            f"QTextEdit {{ background-color: {bg}; color: {fg}; border: 1px solid {border}; border-radius: 8px; padding: 8px; }}"
        )
        for badge in self._verify_badges:
            badge.refresh_theme()


class SettingsPage(QFrame):
    """Appearance (Dark/Light/Auto + Windows Accent Sync), Execution Force toggle & About HyperDow11."""

    theme_mode_changed = Signal(str)
    accent_sync_requested = Signal()
    force_mode_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = _init_scroll_page(self, "settings_page")

        layout.addWidget(TitleLabel("Cài đặt ứng dụng", self))
        layout.addWidget(CaptionLabel("Tùy biến giao diện Fluent Design và hành vi thực thi của HyperDow11", self))

        # Appearance Card
        layout.addWidget(SubtitleLabel("Giao diện (Fluent Design)", self))
        theme_card = SimpleCardWidget(self)
        t_row = QHBoxLayout(theme_card)
        t_row.setContentsMargins(16, 12, 16, 12)
        t_row.setSpacing(12)
        t_col = QVBoxLayout()
        t_col.setSpacing(4)
        t_col.addWidget(StrongBodyLabel("Chế độ màu (Theme)", theme_card))
        t_col.addWidget(CaptionLabel("Tự động đồng bộ Dark / Light và màu Accent theo Windows 11 giống pyBlackPearl.", theme_card))
        t_row.addLayout(t_col, stretch=1)

        self.theme_combo = ComboBox(theme_card)
        self.theme_combo.addItems(["Theo hệ thống (Auto)", "Tối (Dark)", "Sáng (Light)"])
        self.theme_combo.currentIndexChanged.connect(self._on_theme_selected)
        t_row.addWidget(self.theme_combo)

        accent_btn = PushButton("Đồng bộ màu Windows", theme_card)
        accent_btn.clicked.connect(self.accent_sync_requested.emit)
        t_row.addWidget(accent_btn)
        layout.addWidget(theme_card)

        # Advanced Execution Card
        layout.addSpacing(4)
        layout.addWidget(SubtitleLabel("Tùy chọn nâng cao", self))
        force_card = SimpleCardWidget(self)
        f_row = QHBoxLayout(force_card)
        f_row.setContentsMargins(16, 12, 16, 12)
        f_row.setSpacing(12)
        f_col = QVBoxLayout()
        f_col.setSpacing(4)
        f_col.addWidget(StrongBodyLabel("Bỏ qua kiểm tra Windows Build 26100+ (--force)", force_card))
        f_col.addWidget(CaptionLabel("Chỉ bật nếu bạn cố ý chạy lõi LTSC trên phiên bản Windows cũ hơn hoặc muốn cài lại gói đã có.", force_card))
        f_row.addLayout(f_col, stretch=1)

        self.force_switch = SwitchButton(force_card)
        self.force_switch.setOnText("")
        self.force_switch.setOffText("")
        self.force_switch.checkedChanged.connect(self.force_mode_changed.emit)
        f_row.addWidget(self.force_switch)
        layout.addWidget(force_card)

        # About Card
        layout.addSpacing(4)
        layout.addWidget(SubtitleLabel("Giới thiệu", self))
        about_card = CardWidget(self)
        a_lay = QVBoxLayout(about_card)
        a_lay.setContentsMargins(16, 16, 16, 16)
        a_lay.setSpacing(6)
        a_lay.addWidget(StrongBodyLabel(f"{__app_name__} v{__version__} — Fluent Desktop & CLI Suite", about_card))
        a_lay.addWidget(BodyLabel("Repository: https://github.com/lehieira/HyperDow11", about_card))
        a_lay.addWidget(
            CaptionLabel(
                "Xây dựng bằng Python + PySide6-Fluent-Widgets. 100% gói cài đặt tải từ nguồn chính chủ Microsoft & GitHub, "
                "xác minh chữ ký Authenticode, chống Zip-Slip và hỗ trợ Backup/Rollback an toàn.",
                about_card,
            )
        )
        layout.addWidget(about_card)
        layout.addStretch(1)

    def _on_theme_selected(self, idx: int) -> None:
        modes = ["auto", "dark", "light"]
        if 0 <= idx < len(modes):
            self.theme_mode_changed.emit(modes[idx])
