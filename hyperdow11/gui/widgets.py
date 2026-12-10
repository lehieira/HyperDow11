"""Reusable WinUI 3 Fluent Design widgets for HyperDow11 (4px/8px grid & WCAG AA contrast)."""

from __future__ import annotations

from typing import Any, Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    CardWidget,
    FluentIcon,
    IconWidget,
    IndeterminateProgressBar,
    PrimaryPushButton,
    PushButton,
    SimpleCardWidget,
    StrongBodyLabel,
    SubtitleLabel,
    SwitchButton,
    isDarkTheme,
)


STATUS_LABELS = {
    "INSTALLED": "Đã cài",
    "MISSING": "Chưa cài",
    "READY": "Sẵn sàng",
    "SOON": "Sắp ra mắt",
    "PASS": "ĐẠT",
    "WARN": "CẢNH BÁO",
    "FAIL": "THIẾU",
}


class StatusBadge(QLabel):
    """Compact high-contrast rounded status pill (WCAG AA compliant for both Dark & Light modes)."""

    def __init__(self, text: str = "", variant: str = "neutral", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._variant = variant
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(22)
        self.apply_variant(variant, text)

    def apply_variant(self, variant: str, text: str | None = None) -> None:
        self._variant = variant
        if text is not None:
            self.setText(text)
        dark = isDarkTheme()

        # Semantic token palette (Dark / Light pairs meeting WCAG AA >= 4.5:1)
        styles = {
            "success": ("#153B27", "#6EE7B7", "#245E3E") if dark else ("#DCFCE7", "#166534", "#86EFAC"),
            "warning": ("#422C0A", "#FCD34D", "#784E12") if dark else ("#FEF3C7", "#92400E", "#FDE68A"),
            "danger":  ("#45181C", "#FCA5A5", "#7F232A") if dark else ("#FEE2E2", "#991B1B", "#FECACA"),
            "info":    ("#12314A", "#7DD3FC", "#1D4E75") if dark else ("#E0F2FE", "#075985", "#BAE6FD"),
            "purple":  ("#331D4D", "#D8B4FE", "#573085") if dark else ("#F3E8FF", "#6B21A8", "#E9D5FF"),
            "neutral": ("#2B2B2B", "#D4D4D8", "#3F3F46") if dark else ("#F4F4F5", "#3F3F46", "#D4D4D8"),
        }
        bg, fg, border = styles.get(variant, styles["neutral"])
        self.setStyleSheet(
            f"QLabel {{ background-color: {bg}; color: {fg}; border: 1px solid {border}; "
            f"border-radius: 6px; padding: 0px 8px; font-size: 11px; font-weight: 600; }}"
        )

    def refresh_theme(self) -> None:
        self.apply_variant(self._variant)


class OptionToggleCard(SimpleCardWidget):
    """WinUI 3 Settings-style option card with title, description, scope/status badges & SwitchButton."""

    toggled_option = Signal(str, bool)

    def __init__(self, option_data: Dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.option_data = option_data
        self.option_id: str = option_data["id"]
        self.selectable: bool = bool(option_data.get("selectable", True))
        self.current_status: str = "SOON" if not self.selectable else "READY"
        self._suppress_signal = False

        self.setMinimumHeight(72)
        self.setToolTip(option_data.get("description", option_data.get("label", "")))

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(16)
        root.setAlignment(Qt.AlignVCenter)

        # Left text & badges column
        text_col = QVBoxLayout()
        text_col.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        self.title_label = StrongBodyLabel(option_data.get("short_label", option_data["label"]), self)
        top_row.addWidget(self.title_label)

        self.id_caption = CaptionLabel(self.option_id, self)
        top_row.addWidget(self.id_caption)

        role_variant = "warning" if option_data.get("requires_admin", False) else "info"
        role_text = "ADMIN" if option_data.get("requires_admin", False) else "USER"
        self.role_badge = StatusBadge(role_text, variant=role_variant, parent=self)
        top_row.addWidget(self.role_badge)

        self.status_badge = StatusBadge(STATUS_LABELS[self.current_status], variant="neutral", parent=self)
        top_row.addWidget(self.status_badge)
        top_row.addStretch(1)

        self.desc_label = CaptionLabel(option_data.get("description", option_data.get("label", "")), self)
        self.desc_label.setWordWrap(True)

        text_col.addLayout(top_row)
        text_col.addWidget(self.desc_label)
        root.addLayout(text_col, stretch=1)

        # Right SwitchButton (touch/click target spacious & clean)
        self.switch_btn = SwitchButton(self)
        self.switch_btn.setOnText("")
        self.switch_btn.setOffText("")
        if not self.selectable:
            self.switch_btn.setEnabled(False)
        self.switch_btn.checkedChanged.connect(self._on_switch_changed)
        root.addWidget(self.switch_btn, alignment=Qt.AlignVCenter)

        self.set_status(self.current_status)

    def _on_switch_changed(self, checked: bool) -> None:
        if self._suppress_signal or not self.selectable:
            return
        self.toggled_option.emit(self.option_id, bool(checked))

    def is_checked(self) -> bool:
        return bool(self.switch_btn.isChecked())

    def set_checked(self, checked: bool, emit_signal: bool = False) -> None:
        if not self.selectable:
            return
        if not emit_signal:
            self._suppress_signal = True
        try:
            self.switch_btn.setChecked(bool(checked))
        finally:
            self._suppress_signal = False

    def set_status(self, status_code: str) -> None:
        self.current_status = status_code
        variant_map = {
            "INSTALLED": "success",
            "MISSING": "warning",
            "READY": "info",
            "SOON": "purple",
        }
        label = STATUS_LABELS.get(status_code, status_code)
        self.status_badge.apply_variant(variant_map.get(status_code, "neutral"), label)

    def matches_query(self, query: str) -> bool:
        q = query.strip().lower()
        if not q:
            return True
        haystack = " ".join(
            [
                self.option_id,
                str(self.option_data.get("short_label", "")),
                str(self.option_data.get("label", "")),
                str(self.option_data.get("description", "")),
                str(self.option_data.get("badge", "")),
            ]
        ).lower()
        return q in haystack

    def set_interactive(self, enabled: bool) -> None:
        self.switch_btn.setEnabled(enabled and self.selectable)

    def refresh_theme(self) -> None:
        self.role_badge.refresh_theme()
        self.status_badge.refresh_theme()


class SkeletonCard(SimpleCardWidget):
    """Fixed-height loading placeholder card preventing layout shift during async system probing."""

    def __init__(self, message: str = "Đang quét thông tin hệ thống và trạng thái ứng dụng...", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(76)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        self.label = BodyLabel(message, self)
        self.bar = IndeterminateProgressBar(self)
        layout.addWidget(self.label)
        layout.addWidget(self.bar)


class EmptyStateCard(CardWidget):
    """Complete Empty State (Icon + Clear Message + Actionable CTA) per ui-ux-pro-architect."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(180)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 32, 24, 32)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignCenter)

        icon = IconWidget(FluentIcon.SEARCH, self)
        icon.setFixedSize(36, 36)
        self.title_lbl = SubtitleLabel("Không tìm thấy tùy chọn phù hợp", self)
        self.subtitle_lbl = CaptionLabel("Hãy thử từ khóa khác hoặc nhấn nút bên dưới để hiển thị lại toàn bộ danh sách.", self)
        self.cta_button = PrimaryPushButton("Xóa bộ lọc tìm kiếm", self)
        self.cta_button.setFixedHeight(36)

        layout.addWidget(icon, alignment=Qt.AlignCenter)
        layout.addWidget(self.title_lbl, alignment=Qt.AlignCenter)
        layout.addWidget(self.subtitle_lbl, alignment=Qt.AlignCenter)
        layout.addSpacing(4)
        layout.addWidget(self.cta_button, alignment=Qt.AlignCenter)


class ErrorBannerCard(CardWidget):
    """User-friendly Error State banner with explicit Retry CTA (never exposes raw stack traces)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(64)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        self.icon_widget = IconWidget(FluentIcon.INFO, self)
        self.icon_widget.setFixedSize(22, 22)

        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        self.title_lbl = StrongBodyLabel("Đã xảy ra sự cố khi tải dữ liệu", self)
        self.msg_lbl = CaptionLabel("", self)
        self.msg_lbl.setWordWrap(True)
        text_col.addWidget(self.title_lbl)
        text_col.addWidget(self.msg_lbl)

        self.retry_button = PushButton(FluentIcon.SYNC, "Thử lại", self)
        self.retry_button.setFixedHeight(36)

        layout.addWidget(self.icon_widget)
        layout.addLayout(text_col, stretch=1)
        layout.addWidget(self.retry_button)
        self.hide()

    def set_error(self, message: str) -> None:
        self.msg_lbl.setText(message)
        self.show()
