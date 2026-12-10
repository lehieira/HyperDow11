"""Main FluentWindow for HyperDow11 (PySide6-Fluent-Widgets — modeled after pyBlackPearl)."""

from __future__ import annotations

import datetime
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QWidget
from qfluentwidgets import (
    CaptionLabel,
    FluentIcon,
    FluentWindow,
    IndeterminateProgressBar,
    InfoBar,
    InfoBarPosition,
    MessageBox,
    NavigationItemPosition,
    PrimaryPushButton,
    PushButton,
    StrongBodyLabel,
    Theme,
    isDarkTheme,
    qconfig,
    setTheme,
    setThemeColor,
)

try:
    from qframelesswindow.utils import getSystemAccentColor
except Exception:  # pragma: no cover
    getSystemAccentColor = None  # type: ignore[assignment]

from hyperdow11 import __app_name__, __version__
from hyperdow11.core import configure_logger
from hyperdow11.gui.pages import (
    ConsoleVerifyPage,
    DashboardPage,
    DebloatPage,
    OptionListPage,
    SettingsPage,
)
from hyperdow11.gui.widgets import OptionToggleCard, StatusBadge
from hyperdow11.gui.workers import ExecuteWorker, ProbeWorker, RollbackWorker, VerifyWorker
from hyperdow11.selector import OptionSelector, load_catalog


def _resolve_repo_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent.parent


class HyperDow11Window(FluentWindow):
    """WinUI 3 FluentWindow hosting all HyperDow11 modular pages and persistent bottom Action Bar."""

    def __init__(
        self,
        catalog: Optional[Dict[str, Any]] = None,
        auto_probe: bool = True,
        log_path: Optional[Path] = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.repo_root = _resolve_repo_root()
        self.catalog = catalog or load_catalog()
        self.selector = OptionSelector(self.catalog, initial_preset="standard")
        self.option_cards: Dict[str, OptionToggleCard] = {}
        self.workspace_path: Optional[Path] = None
        self.force_mode: bool = False
        self.last_probe_data: Dict[str, Any] = {}
        self._active_worker: Optional[Any] = None

        if log_path is not None:
            self.log_path = Path(log_path)
        else:
            ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            self.log_path = self.repo_root / "logs" / f"hyperdow11-gui-{ts}.log"
        configure_logger(log_path=self.log_path, quiet=True)

        self.setWindowTitle(f"{__app_name__} v{__version__} — Windows 11 LTSC 2024 & Better-Skill")
        self.resize(1080, 740)
        self.setMinimumSize(880, 620)

        # Build navigation pages
        self.dashboard_page = DashboardPage(self.catalog, self)
        self.apps_page = OptionListPage(
            object_name="apps_page",
            page_title="Ứng dụng mặc định Win 11 & Media Codecs",
            page_subtitle="Chọn riêng từng ứng dụng Windows 11 và bộ giải mã ảnh/video (HEIC, WebP, RAW, AV1, VP9, MPEG-2).",
            catalog=self.catalog,
            group_ids=["apps", "codecs"],
            parent=self,
        )
        self.gaming_page = OptionListPage(
            object_name="gaming_page",
            page_title="Xbox, Gaming, Runtimes & Hệ thống",
            page_subtitle="Bật hệ sinh thái Xbox / Game Pass, thư viện VC++ / .NET 8, thiết lập Win+V và WSL2.",
            catalog=self.catalog,
            group_ids=["xbox", "runtimes", "system"],
            parent=self,
        )
        self.better_skill_page = OptionListPage(
            object_name="better_skill_page",
            page_title="Better-Skill (Chọn Option riêng biệt)",
            page_subtitle="Bật/tắt độc lập từng thành phần Antigravity Skills, Terminal, PowerShell 7, Oh My Posh và FiraCode Nerd Font.",
            catalog=self.catalog,
            group_ids=["better_skill"],
            include_workspace_picker=True,
            parent=self,
        )
        self.debloat_page = DebloatPage(self.catalog, self)
        self.console_page = ConsoleVerifyPage(self)
        self.settings_page = SettingsPage(self)

        # Register all OptionToggleCard instances into unified map
        for page in (self.dashboard_page, self.apps_page, self.gaming_page, self.better_skill_page, self.debloat_page):
            for oid, card in page.cards.items():
                self.option_cards[oid] = card
                card.toggled_option.connect(self._on_option_card_toggled)

        # Mount pages in Fluent Navigation Sidebar
        debloat_icon = getattr(FluentIcon, "BROOM", FluentIcon.DELETE)
        self.addSubInterface(self.dashboard_page, FluentIcon.HOME, "Dashboard & LTSC")
        self.addSubInterface(self.apps_page, FluentIcon.APPLICATION, "Apps & Codecs")
        self.addSubInterface(self.gaming_page, FluentIcon.GAME, "Gaming & System")
        self.addSubInterface(self.better_skill_page, FluentIcon.COMMAND_PROMPT, "Better-Skill")
        self.addSubInterface(self.debloat_page, debloat_icon, "Debloat (Soon)")
        self.addSubInterface(self.console_page, FluentIcon.DEVELOPER_TOOLS, "Console & Verify")
        self.addSubInterface(self.settings_page, FluentIcon.SETTING, "Cài đặt", NavigationItemPosition.BOTTOM)

        # Mount persistent bottom Action Bar under stacked pages
        self._build_action_bar()

        # Connect page & control signals
        self.dashboard_page.refresh_requested.connect(self.start_probe)
        self.dashboard_page.preset_selected.connect(self.apply_preset_by_key)
        self.dashboard_page.select_all_requested.connect(self._select_all_options)
        self.dashboard_page.clear_all_requested.connect(self._clear_all_options)

        self.apps_page.toggle_page_requested.connect(self._toggle_option_list)
        self.gaming_page.toggle_page_requested.connect(self._toggle_option_list)
        self.better_skill_page.toggle_page_requested.connect(self._toggle_option_list)
        self.better_skill_page.workspace_changed.connect(self._on_workspace_changed)

        self.console_page.verify_requested.connect(self.start_verify)
        self.console_page.rollback_requested.connect(self.confirm_and_rollback)

        self.settings_page.theme_mode_changed.connect(self._apply_theme_mode)
        self.settings_page.accent_sync_requested.connect(self._sync_windows_accent)
        self.settings_page.force_mode_changed.connect(lambda v: setattr(self, "force_mode", bool(v)))

        # Sync Windows Dark/Light Theme & Accent Color (same hook pattern as pyBlackPearl)
        app_inst = QApplication.instance()
        if app_inst is not None and hasattr(app_inst.styleHints(), "colorSchemeChanged"):
            app_inst.styleHints().colorSchemeChanged.connect(self._on_os_color_scheme_changed)
        qconfig.themeChanged.connect(self._refresh_all_custom_styles)
        self._sync_windows_accent(silent=True)

        # Initial UI sync from default 'standard' preset
        self._sync_cards_from_selector()

        if auto_probe:
            QTimer.singleShot(250, self.start_probe)

    def _build_action_bar(self) -> None:
        self.action_bar = QFrame(self)
        self.action_bar.setFixedHeight(64)
        bar_lay = QHBoxLayout(self.action_bar)
        bar_lay.setContentsMargins(20, 10, 20, 10)
        bar_lay.setSpacing(12)

        self.selected_count_label = StrongBodyLabel("", self.action_bar)
        bar_lay.addWidget(self.selected_count_label)

        self.admin_req_badge = StatusBadge("USER", variant="info", parent=self.action_bar)
        bar_lay.addWidget(self.admin_req_badge)

        self.action_status_lbl = CaptionLabel("", self.action_bar)
        bar_lay.addWidget(self.action_status_lbl)

        bar_lay.addStretch(1)

        self.action_progress = IndeterminateProgressBar(self.action_bar)
        self.action_progress.setFixedWidth(160)
        self.action_progress.hide()
        bar_lay.addWidget(self.action_progress)

        self.dry_run_button = PushButton(FluentIcon.VIEW, "Dry-Run (Xem trước)", self.action_bar)
        self.dry_run_button.setFixedHeight(36)
        self.dry_run_button.clicked.connect(lambda: self.start_execution(dry_run=True))
        bar_lay.addWidget(self.dry_run_button)

        self.run_button = PrimaryPushButton(FluentIcon.PLAY, "Cài đặt ngay", self.action_bar)
        self.run_button.setFixedHeight(36)
        self.run_button.clicked.connect(self.confirm_and_run)
        bar_lay.addWidget(self.run_button)

        # Place bottom bar cleanly inside FluentWindow's right content layout
        if hasattr(self, "widgetLayout"):
            self.widgetLayout.addWidget(self.action_bar)
        self._refresh_action_bar_theme()

    # ---------------- Selection & Preset Synchronization ----------------

    def _sync_cards_from_selector(self) -> None:
        chosen = set(self.selector.selected_ids())
        for oid, card in self.option_cards.items():
            if card.selectable:
                card.set_checked(oid in chosen, emit_signal=False)
        self._update_selection_counter()

    def _update_selection_counter(self) -> None:
        chosen = self.selector.selected_options()
        total = len(self.selector.selectable_options)
        self.selected_count_label.setText(f"Đã chọn: {len(chosen)} / {total} mục")

        needs_admin = any(bool(o.get("requires_admin")) for o in chosen)
        if needs_admin:
            self.admin_req_badge.apply_variant("warning", "Cần Admin")
        else:
            self.admin_req_badge.apply_variant("info", "User Mode")

    def _on_option_card_toggled(self, option_id: str, checked: bool) -> None:
        if checked:
            self.selector._selected.add(option_id)
        else:
            self.selector._selected.discard(option_id)
        self.dashboard_page.set_preset_display("custom")
        self._update_selection_counter()

    def apply_preset_by_key(self, preset_key: str) -> None:
        self.selector.apply_preset(preset_key)
        self.dashboard_page.set_preset_display(preset_key)
        self._sync_cards_from_selector()
        InfoBar.success(
            title="Đã nạp Preset",
            content=f"Đã chọn {len(self.selector.selected_ids())} mục theo cấu hình '{preset_key}'.",
            orient=Qt.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP_RIGHT,
            duration=2800,
            parent=self,
        )

    def _select_all_options(self) -> None:
        self.selector.select_all()
        self.dashboard_page.set_preset_display("custom")
        self._sync_cards_from_selector()

    def _clear_all_options(self) -> None:
        self.selector.clear()
        self.dashboard_page.set_preset_display("custom")
        self._sync_cards_from_selector()

    def _toggle_option_list(self, option_ids: List[str]) -> None:
        selectable_ids = [oid for oid in option_ids if oid in self.option_cards and self.option_cards[oid].selectable]
        if not selectable_ids:
            return
        cur_selected = set(self.selector.selected_ids())
        all_on = all(oid in cur_selected for oid in selectable_ids)
        for oid in selectable_ids:
            if all_on:
                self.selector._selected.discard(oid)
            else:
                self.selector._selected.add(oid)
        self.dashboard_page.set_preset_display("custom")
        self._sync_cards_from_selector()

    def _on_workspace_changed(self, text: str) -> None:
        cleaned = text.strip().strip('"')
        self.workspace_path = Path(cleaned) if cleaned else None

    # ---------------- UI States: Loading, Busy (Anti Double-Submit), Probe Data ----------------

    def set_probing(self, loading: bool) -> None:
        self.dashboard_page.set_loading(loading)

    def set_busy(self, busy: bool, status_text: str = "") -> None:
        """Anti Double-Submit enforcement across all interactive controls while a background worker runs."""
        self.run_button.setEnabled(not busy)
        self.dry_run_button.setEnabled(not busy)
        self.dashboard_page.preset_combo.setEnabled(not busy)
        self.dashboard_page.select_all_btn.setEnabled(not busy)
        self.dashboard_page.clear_all_btn.setEnabled(not busy)
        self.dashboard_page.refresh_btn.setEnabled(not busy)
        self.console_page.verify_button.setEnabled(not busy)
        self.console_page.rollback_button.setEnabled(not busy)

        for card in self.option_cards.values():
            card.set_interactive(not busy)

        self.action_progress.setVisible(busy)
        self.action_status_lbl.setText(status_text if busy else "")
        self.run_button.setText("Đang xử lý..." if busy else "Cài đặt ngay")

    def start_probe(self) -> None:
        if self._active_worker is not None and self._active_worker.isRunning():
            return
        self.dashboard_page.clear_error()
        self.set_probing(True)

        worker = ProbeWorker(self.catalog, self)
        worker.finished_probe.connect(self._on_probe_finished)
        worker.failed.connect(self._on_probe_failed)
        self._active_worker = worker
        worker.start()

    def _on_probe_finished(self, data: Dict[str, Any]) -> None:
        self.set_probing(False)
        self.apply_probe_results(data)

    def _on_probe_failed(self, err_msg: str) -> None:
        self.set_probing(False)
        self.dashboard_page.show_error(err_msg)
        InfoBar.error(
            title="Lỗi quét hệ thống",
            content=err_msg,
            isClosable=True,
            position=InfoBarPosition.TOP_RIGHT,
            duration=4500,
            parent=self,
        )

    def apply_probe_results(self, data: Dict[str, Any]) -> None:
        self.last_probe_data = data
        self.dashboard_page.update_system_info(data)
        for oid, st_code in data.get("item_states", {}).items():
            if oid in self.option_cards:
                self.option_cards[oid].set_status(st_code)

    # ---------------- Confirm Gates & Background Execution ----------------

    def confirm_and_run(self) -> None:
        chosen = self.selector.selected_ids()
        if not chosen:
            InfoBar.warning(
                title="Chưa chọn mục nào",
                content="Vui lòng bật ít nhất một công tắc tính năng trước khi cài đặt.",
                isClosable=True,
                position=InfoBarPosition.TOP_RIGHT,
                duration=3500,
                parent=self,
            )
            return

        needs_admin = any(bool(o.get("requires_admin")) for o in self.selector.selected_options())
        is_admin = bool(self.last_probe_data.get("env_info", {}).get("is_admin", False))
        admin_warn = (
            "\n\nLưu ý: Có tính năng yêu cầu quyền Administrator nhưng ứng dụng đang chạy ở quyền User — hãy mở bằng run_gui.cmd!"
            if (needs_admin and not is_admin)
            else "\n\nHệ thống sẽ tự động sao lưu Services & Registry trước khi chỉnh sửa (hỗ trợ Rollback)."
        )

        box = MessageBox(
            "Xác nhận cài đặt HyperDow11",
            f"Bạn sắp thực thi {len(chosen)} tùy chọn đã chọn:\n{', '.join(chosen[:12])}"
            + (" ..." if len(chosen) > 12 else "")
            + admin_warn,
            self,
        )
        box.yesButton.setText("Cài đặt ngay")
        box.cancelButton.setText("Quay lại")
        if box.exec():
            self.start_execution(dry_run=False)

    def start_execution(self, dry_run: bool = False) -> None:
        chosen = self.selector.selected_ids()
        if not chosen:
            InfoBar.warning(
                title="Chưa chọn mục nào",
                content="Vui lòng bật ít nhất một tùy chọn để chạy Dry-Run.",
                isClosable=True,
                position=InfoBarPosition.TOP_RIGHT,
                duration=3000,
                parent=self,
            )
            return

        self.switchTo(self.console_page)
        self.console_page.append_log("STEP", f"Bắt đầu {'Dry-Run' if dry_run else 'Cài đặt'} {len(chosen)} mục...")
        self.set_busy(True, status_text="Đang mô phỏng Dry-Run..." if dry_run else "Đang cài đặt các mục đã chọn...")

        worker = ExecuteWorker(
            catalog=self.catalog,
            selected_ids=chosen,
            source_root=self.repo_root,
            backup_root=self.repo_root / "backups",
            work_root=self.repo_root / "temp",
            workspace=self.workspace_path,
            dry_run=dry_run,
            force=self.force_mode,
            parent=self,
        )
        worker.log_emitted.connect(self.console_page.append_log)
        worker.finished_exec.connect(self._on_exec_finished)
        worker.failed.connect(self._on_worker_error)
        self._active_worker = worker
        worker.start()

    def _on_exec_finished(self, rc: int, was_dry_run: bool) -> None:
        self.set_busy(False)
        if rc == 0:
            InfoBar.success(
                title="Dry-Run hoàn tất" if was_dry_run else "Cài đặt hoàn tất",
                content="Mô phỏng xong với 0 thay đổi hệ thống." if was_dry_run else "Tất cả tác vụ đã hoàn thành sạch sẽ!",
                isClosable=True,
                position=InfoBarPosition.TOP_RIGHT,
                duration=4500,
                parent=self,
            )
            if not was_dry_run:
                self.start_probe()
        else:
            InfoBar.warning(
                title="Kết thúc có cảnh báo / lỗi",
                content="Vui lòng xem chi tiết trong khung Nhật ký thực thi.",
                isClosable=True,
                position=InfoBarPosition.TOP_RIGHT,
                duration=5000,
                parent=self,
            )

    def start_verify(self) -> None:
        if self._active_worker is not None and self._active_worker.isRunning():
            return
        self.set_busy(True, status_text="Đang kiểm định sức khỏe hệ thống...")
        worker = VerifyWorker(self.catalog, self)
        worker.finished_verify.connect(self._on_verify_finished)
        worker.failed.connect(self._on_worker_error)
        self._active_worker = worker
        worker.start()

    def _on_verify_finished(self, result: Dict[str, Any]) -> None:
        self.set_busy(False)
        self.console_page.render_verify_result(result)
        InfoBar.success(
            title="Kiểm định hoàn tất",
            content=f"Kết quả: {result.get('overall')} (Đạt={result.get('pass_count')}, Cảnh báo={result.get('warn_count')}, Thiếu={result.get('fail_count')})",
            isClosable=True,
            position=InfoBarPosition.TOP_RIGHT,
            duration=4000,
            parent=self,
        )

    def confirm_and_rollback(self) -> None:
        box = MessageBox(
            "Xác nhận hoàn tác (Rollback)",
            "Thao tác này sẽ khôi phục Windows Services và Store Policies về bản sao lưu gần nhất trong thư mục backups/. Bạn chắc chắn muốn tiếp tục?",
            self,
        )
        box.yesButton.setText("Hoàn tác ngay")
        box.cancelButton.setText("Hủy")
        if not box.exec():
            return

        self.set_busy(True, status_text="Đang khôi phục bản sao lưu gần nhất...")
        worker = RollbackWorker(self.catalog, self.repo_root / "backups", force=self.force_mode, parent=self)
        worker.log_emitted.connect(self.console_page.append_log)
        worker.finished_rollback.connect(self._on_rollback_finished)
        worker.failed.connect(self._on_worker_error)
        self._active_worker = worker
        worker.start()

    def _on_rollback_finished(self, rc: int) -> None:
        self.set_busy(False)
        if rc == 0:
            InfoBar.success("Rollback thành công", "Đã khôi phục cấu hình từ bản sao lưu gần nhất.", isClosable=True, position=InfoBarPosition.TOP_RIGHT, duration=4000, parent=self)
            self.start_probe()
        else:
            InfoBar.error("Rollback không thành công", "Không tìm thấy bản backup hoặc thiếu quyền Administrator. Xem chi tiết ở Nhật ký.", isClosable=True, position=InfoBarPosition.TOP_RIGHT, duration=5000, parent=self)

    def _on_worker_error(self, err_msg: str) -> None:
        self.set_busy(False)
        self.console_page.append_log("ERROR", err_msg)
        InfoBar.error("Lỗi thực thi", err_msg, isClosable=True, position=InfoBarPosition.TOP_RIGHT, duration=5000, parent=self)

    # ---------------- Theme & Windows Accent Sync ----------------

    def _apply_theme_mode(self, mode: str) -> None:
        if mode == "dark":
            setTheme(Theme.DARK)
        elif mode == "light":
            setTheme(Theme.LIGHT)
        else:
            setTheme(Theme.AUTO)
        self._refresh_all_custom_styles()

    def _on_os_color_scheme_changed(self, scheme: Any) -> None:
        if self.settings_page.theme_combo.currentIndex() == 0:
            setTheme(Theme.DARK if scheme == Qt.ColorScheme.Dark else Theme.LIGHT)
            self._sync_windows_accent(silent=True)
            self._refresh_all_custom_styles()

    def _sync_windows_accent(self, silent: bool = False) -> None:
        if sys.platform == "win32" and getSystemAccentColor is not None:
            try:
                setThemeColor(getSystemAccentColor(), save=False)
                if not silent:
                    InfoBar.success("Đã đồng bộ màu", "Đã áp dụng màu Accent hệ thống của Windows.", isClosable=True, position=InfoBarPosition.TOP_RIGHT, duration=2500, parent=self)
            except Exception:
                pass

    def _refresh_action_bar_theme(self) -> None:
        dark = isDarkTheme()
        bg = "#1F1F23" if dark else "#F3F4F6"
        border = "#2E2E33" if dark else "#E2E8F0"
        self.action_bar.setStyleSheet(f"QFrame {{ background-color: {bg}; border-top: 1px solid {border}; }}")
        self.admin_req_badge.refresh_theme()

    def _refresh_all_custom_styles(self, *_args: Any) -> None:
        self._refresh_action_bar_theme()
        self.console_page.refresh_theme()
        for card in self.option_cards.values():
            card.refresh_theme()
