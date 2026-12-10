"""Modern Tabbed Terminal TUI for HyperDow11 v1.1 (100% Python 3 Standard Library).
Features:
  - Zero-flicker alternate screen rendering with ANSI-aware pixel-exact Unicode/ASCII box alignment
  - Arrow keys (Up/Down/Left/Right) + Space toggle + Tab/1-8 group switching via native Windows msvcrt.getwch
  - Live batch installation status badges (INSTALLED / MISSING / READY / SOON) + scope badges (ADMIN / USER)
  - Vietnamese detail description card, Preset picker overlay, Selected Summary review & Confirm Run gate
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from hyperdow11 import __app_name__, __version__
from hyperdow11.core import run_powershell
from hyperdow11.selector import OptionSelector

try:
    import msvcrt
except ImportError:  # pragma: no cover - non-Windows fallback
    msvcrt = None  # type: ignore[assignment]


ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


@dataclass(frozen=True)
class BoxChars:
    tl: str
    tr: str
    bl: str
    br: str
    h: str
    v: str
    ml: str
    mr: str
    ptr: str
    check: str
    uncheck: str
    locked: str
    dot: str


UNICODE_BOX = BoxChars(
    tl="╭", tr="╮", bl="╰", br="╯",
    h="─", v="│", ml="├", mr="┤",
    ptr="▸", check="✓", uncheck=" ", locked="-", dot="·",
)

ASCII_BOX = BoxChars(
    tl="+", tr="+", bl="+", br="+",
    h="-", v="|", ml="+", mr="+",
    ptr=">", check="x", uncheck=" ", locked="-", dot=".",
)


class Palette:
    """High-contrast terminal ANSI palette designed for dark Windows Terminal / PowerShell / CMD."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def c(self, code: str, text: str) -> str:
        if not self.enabled or not text:
            return text
        return f"\033[{code}m{text}\033[0m"

    def border(self, text: str) -> str:
        return self.c("38;5;240", text)

    def accent(self, text: str) -> str:
        return self.c("96;1", text)

    def cyan(self, text: str) -> str:
        return self.c("96", text)

    def title(self, text: str) -> str:
        return self.c("97;1", text)

    def green(self, text: str) -> str:
        return self.c("92;1", text)

    def soft_green(self, text: str) -> str:
        return self.c("92", text)

    def yellow(self, text: str) -> str:
        return self.c("93;1", text)

    def soft_yellow(self, text: str) -> str:
        return self.c("93", text)

    def red(self, text: str) -> str:
        return self.c("91;1", text)

    def blue(self, text: str) -> str:
        return self.c("94", text)

    def magenta(self, text: str) -> str:
        return self.c("95", text)

    def dim(self, text: str) -> str:
        return self.c("90", text)

    def text(self, text: str) -> str:
        return self.c("37", text)

    def active_tab(self, text: str) -> str:
        return self.c("30;106;1", text)

    def cursor_row(self, text: str) -> str:
        if not self.enabled:
            return text
        # Re-apply subtle dark slate background (48;5;236) after inner resets so row highlight spans cleanly
        repatched = text.replace("\033[0m", "\033[0m\033[48;5;236m")
        return f"\033[48;5;236m{repatched}\033[0m"

    def keycap(self, text: str) -> str:
        return self.c("97;1", text)


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def visible_width(text: str) -> int:
    return len(strip_ansi(text))


def truncate_visible(text: str, max_width: int) -> str:
    """Truncates plain text cleanly to fit inside max_width columns."""
    if max_width <= 0:
        return ""
    plain = strip_ansi(text)
    if len(plain) <= max_width:
        return plain
    if max_width <= 3:
        return plain[:max_width]
    return plain[: max_width - 3] + "..."


def pad_right(text: str, target_width: int) -> str:
    """Pads ANSI-colored text on the right to exact visible width (truncating safely if over)."""
    cur = visible_width(text)
    if cur == target_width:
        return text
    if cur < target_width:
        return text + (" " * (target_width - cur))
    return truncate_visible(text, target_width)


def supports_unicode_console() -> bool:
    enc = (getattr(sys.stdout, "encoding", None) or "").lower()
    return "utf" in enc


def box_top(width: int, box: BoxChars, pal: Palette) -> str:
    return pal.border(box.tl + (box.h * (width - 2)) + box.tr)


def box_mid(width: int, box: BoxChars, pal: Palette) -> str:
    return pal.border(box.ml + (box.h * (width - 2)) + box.mr)


def box_bottom(width: int, box: BoxChars, pal: Palette) -> str:
    return pal.border(box.bl + (box.h * (width - 2)) + box.br)


def box_line(inner: str, width: int, box: BoxChars, pal: Palette, highlight: bool = False) -> str:
    inner_width = width - 4
    fitted = pad_right(inner, inner_width)
    content = f" {fitted} "
    if highlight:
        content = pal.cursor_row(content)
    return pal.border(box.v) + content + pal.border(box.v)


def decode_key_sequence(first_char: str, second_char: Optional[str] = None) -> str:
    """Maps Windows msvcrt.getwch() sequences into semantic TUI navigation/action tokens."""
    if first_char in ("\x00", "\xe0") and second_char is not None:
        ext_map = {
            "H": "UP",
            "P": "DOWN",
            "K": "LEFT",
            "M": "RIGHT",
            "G": "HOME",
            "O": "END",
        }
        return ext_map.get(second_char, "NOOP")

    if first_char == " ":
        return "SPACE"
    if first_char in ("\r", "\n"):
        return "ENTER"
    if first_char == "\t":
        return "TAB"
    if first_char == "\x1b":
        return "ESC"
    if first_char == "\x03":
        return "QUIT"

    if len(first_char) == 1 and first_char in "12345678":
        return f"DIGIT:{first_char}"

    low = first_char.lower()
    key_map = {
        "k": "UP",
        "j": "DOWN",
        "h": "LEFT",
        "l": "RIGHT",
        "a": "TOGGLE_TAB",
        "p": "PRESET",
        "s": "SUMMARY",
        "w": "WORKSPACE",
        "r": "RUN",
        "d": "DRYRUN",
        "v": "VERIFY",
        "u": "ROLLBACK",
        "q": "QUIT",
        "y": "YES",
        "n": "NO",
    }
    return key_map.get(low, "NOOP")


def read_key_windows() -> str:
    if msvcrt is None:
        return "QUIT"
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"):
        ch2 = msvcrt.getwch()
        return decode_key_sequence(ch, ch2)
    return decode_key_sequence(ch)


def probe_installed_states(
    catalog: Dict[str, Any],
    wg_status: Dict[str, Any],
    st_status: Dict[str, Any],
    target_home: Optional[Path] = None,
) -> Dict[str, str]:
    """Fast single-batch detector returning INSTALLED / MISSING / READY / SOON per option ID."""
    states: Dict[str, str] = {}
    home = Path(target_home) if target_home else Path.home()

    # Single fast PowerShell query for all Microsoft.* Appx package names
    installed_appx: set[str] = set()
    try:
        proc = run_powershell(
            "(Get-AppxPackage -Name 'Microsoft.*' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name -Unique) -join \"`n\"",
            timeout=25,
        )
        if proc.returncode == 0 and proc.stdout:
            installed_appx = {line.strip().lower() for line in proc.stdout.splitlines() if line.strip()}
    except Exception:
        pass

    sys_fonts = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Fonts"
    user_fonts = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"
    has_font = (sys_fonts / "FiraCodeNerdFont-Regular.ttf").exists() or (user_fonts / "FiraCodeNerdFont-Regular.ttf").exists()

    skills_dir = home / ".gemini" / "config" / "skills"
    has_skills = skills_dir.exists() and any(p.is_dir() for p in skills_dir.iterdir())
    omp_exe = shutil.which("oh-my-posh") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "oh-my-posh" / "bin" / "oh-my-posh.exe")
    has_omp = bool(shutil.which("oh-my-posh")) or Path(omp_exe).exists()

    for opt in catalog["options"]:
        oid = opt["id"]
        kind = opt.get("kind", "")

        if not opt.get("selectable", True):
            states[oid] = "SOON"
        elif oid == "ltsc.preflight":
            states[oid] = "READY"
        elif oid == "ltsc.winget":
            states[oid] = "INSTALLED" if wg_status.get("installed") else "MISSING"
        elif oid == "ltsc.store":
            states[oid] = "INSTALLED" if st_status.get("store_installed") else "MISSING"
        elif oid == "ltsc.store_core":
            both = bool(st_status.get("purchase_installed")) and bool(st_status.get("xbox_id_installed"))
            states[oid] = "INSTALLED" if both else "MISSING"
        elif kind == "store_app":
            pat = str(opt.get("package_pattern", "")).lower()
            states[oid] = "INSTALLED" if pat and pat in installed_appx else "MISSING"
        elif oid == "bs.skills":
            states[oid] = "INSTALLED" if has_skills else "MISSING"
        elif oid == "bs.git":
            states[oid] = "INSTALLED" if shutil.which("git") else "MISSING"
        elif oid == "bs.wt":
            states[oid] = "INSTALLED" if "microsoft.windowsterminal" in installed_appx else "MISSING"
        elif oid == "bs.pwsh7":
            states[oid] = "INSTALLED" if (shutil.which("pwsh") or "microsoft.powershell" in installed_appx) else "MISSING"
        elif oid == "bs.omp":
            states[oid] = "INSTALLED" if has_omp and (home / ".config" / "oh-my-posh" / "custom.omp.json").exists() else "MISSING"
        elif oid == "bs.font":
            states[oid] = "INSTALLED" if has_font else "MISSING"
        elif oid in ("sys.tweaks", "sys.wsl2", "bs.ide_font", "rt.vcredist", "rt.dotnet8"):
            states[oid] = "READY"
        else:
            states[oid] = "READY"

    return states


class TUIState:
    """Pure testable state machine governing HyperDow11 Tabbed TUI interactions."""

    def __init__(
        self,
        catalog: Dict[str, Any],
        initial_preset: Optional[str] = "standard",
        workspace: Optional[Path] = None,
    ) -> None:
        self.catalog = catalog
        self.groups: List[Dict[str, Any]] = list(catalog["groups"])
        self.selector = OptionSelector(catalog, initial_preset=initial_preset)
        self.active_tab: int = 0
        self.cursor_index: int = 0
        self.overlay: str = "none"  # none | preset | summary | confirm_run | confirm_rollback
        self.preset_cursor: int = 1  # Default highlight: Standard
        self.workspace: Optional[Path] = workspace
        self.toast: str = ""
        self.active_preset_label: str = self._preset_title(initial_preset) if initial_preset else "Custom"
        self.preset_choices: List[Tuple[str, str, str]] = [
            ("minimal", "Minimal LTSC", catalog["presets"]["minimal"]["label"]),
            ("standard", "Standard (Recommended)", catalog["presets"]["standard"]["label"]),
            ("full", "Full Stack", catalog["presets"]["full"]["label"]),
            ("better_skill", "Better-Skill", catalog["presets"]["better_skill"]["label"]),
            ("__all__", "Select All Options", "Chọn toàn bộ 35 tính năng (trừ Debloat sắp ra mắt)"),
            ("__none__", "Clear All Selections", "Bỏ chọn toàn bộ để tự tick thủ công từ đầu"),
        ]

    def _preset_title(self, key: str) -> str:
        meta = self.catalog.get("presets", {}).get(key)
        if not meta:
            return "Custom"
        return str(meta.get("title", key.title()))

    def current_group(self) -> Dict[str, Any]:
        return self.groups[self.active_tab]

    def current_tab_options(self) -> List[Dict[str, Any]]:
        gid = self.current_group()["id"]
        return [opt for opt in self.catalog["options"] if opt["group"] == gid]

    def current_option(self) -> Optional[Dict[str, Any]]:
        opts = self.current_tab_options()
        if not opts:
            return None
        idx = max(0, min(self.cursor_index, len(opts) - 1))
        self.cursor_index = idx
        return opts[idx]

    def tab_selected_count(self, group_id: str) -> Tuple[int, int]:
        opts = [opt for opt in self.catalog["options"] if opt["group"] == group_id and opt.get("selectable", True)]
        selected_set = set(self.selector.selected_ids())
        chosen = sum(1 for opt in opts if opt["id"] in selected_set)
        return (chosen, len(opts))

    def set_tab(self, tab_idx: int) -> None:
        self.active_tab = tab_idx % len(self.groups)
        self.cursor_index = 0
        self.toast = ""

    def handle_key(self, key: str) -> Optional[str]:
        """Processes a semantic key; returns external action ('RUN', 'DRYRUN', 'VERIFY', 'ROLLBACK', 'WORKSPACE', 'QUIT') or None."""
        if self.overlay == "preset":
            return self._handle_preset_key(key)
        if self.overlay == "summary":
            if key in ("ESC", "ENTER", "SUMMARY", "QUIT", "SPACE"):
                self.overlay = "none"
            elif key == "RUN":
                self.overlay = "confirm_run"
            elif key == "DRYRUN":
                self.overlay = "none"
                return "DRYRUN"
            return None
        if self.overlay == "confirm_run":
            if key in ("ENTER", "YES", "RUN"):
                self.overlay = "none"
                return "RUN"
            if key in ("ESC", "NO", "QUIT"):
                self.overlay = "none"
                self.toast = "Đã hủy chạy — tiếp tục tinh chỉnh option."
            return None
        if self.overlay == "confirm_rollback":
            if key in ("ENTER", "YES", "ROLLBACK"):
                self.overlay = "none"
                return "ROLLBACK"
            if key in ("ESC", "NO", "QUIT"):
                self.overlay = "none"
                self.toast = "Đã hủy Rollback."
            return None

        # Main tabbed checklist view
        self.toast = ""
        opts = self.current_tab_options()

        if key == "UP":
            if self.cursor_index > 0:
                self.cursor_index -= 1
        elif key == "DOWN":
            if self.cursor_index < len(opts) - 1:
                self.cursor_index += 1
        elif key == "HOME":
            self.cursor_index = 0
        elif key == "END":
            self.cursor_index = max(0, len(opts) - 1)
        elif key in ("RIGHT", "TAB"):
            self.set_tab(self.active_tab + 1)
        elif key == "LEFT":
            self.set_tab(self.active_tab - 1)
        elif key.startswith("DIGIT:"):
            digit = int(key.split(":", 1)[1])
            if 1 <= digit <= len(self.groups):
                self.set_tab(digit - 1)
        elif key == "SPACE":
            opt = self.current_option()
            if opt is None:
                return None
            if not opt.get("selectable", True):
                self.toast = "Tính năng Debloat sẽ được bổ sung sau khi bàn bạc ở bước tiếp theo."
                return None
            oid = opt["id"]
            if oid in self.selector.selected_ids():
                self.selector._selected.discard(oid)
            else:
                self.selector._selected.add(oid)
            self.active_preset_label = "Custom"
        elif key == "TOGGLE_TAB":
            gid = self.current_group()["id"]
            if gid == "debloat":
                self.toast = "Tab Debloat đang ở trạng thái Coming Soon."
                return None
            turned_on = self.selector.toggle_group(gid)
            self.active_preset_label = "Custom"
            self.toast = f"{'Đã chọn' if turned_on else 'Đã bỏ chọn'} toàn bộ nhóm '{self.current_group()['tab_title']}'."
        elif key == "PRESET":
            self.overlay = "preset"
        elif key == "SUMMARY":
            self.overlay = "summary"
        elif key == "WORKSPACE":
            return "WORKSPACE"
        elif key == "RUN":
            if not self.selector.selected_ids():
                self.toast = "Chưa có mục nào được chọn! Nhấn Space hoặc P để chọn trước."
                return None
            self.overlay = "confirm_run"
        elif key == "DRYRUN":
            if not self.selector.selected_ids():
                self.toast = "Chưa có mục nào được chọn để chạy Dry-Run."
                return None
            return "DRYRUN"
        elif key == "VERIFY":
            return "VERIFY"
        elif key == "ROLLBACK":
            self.overlay = "confirm_rollback"
        elif key in ("QUIT", "ESC"):
            return "QUIT"

        return None

    def _handle_preset_key(self, key: str) -> Optional[str]:
        if key == "UP":
            self.preset_cursor = (self.preset_cursor - 1) % len(self.preset_choices)
        elif key == "DOWN":
            self.preset_cursor = (self.preset_cursor + 1) % len(self.preset_choices)
        elif key in ("ESC", "QUIT", "PRESET"):
            self.overlay = "none"
        elif key in ("ENTER", "SPACE"):
            pkey, ptitle, _ = self.preset_choices[self.preset_cursor]
            if pkey == "__all__":
                self.selector.select_all()
                self.active_preset_label = "All (35)"
                self.toast = "Đã chọn toàn bộ 35 tính năng."
            elif pkey == "__none__":
                self.selector.clear()
                self.active_preset_label = "Empty"
                self.toast = "Đã bỏ chọn toàn bộ."
            else:
                self.selector.apply_preset(pkey)
                self.active_preset_label = self._preset_title(pkey)
                self.toast = f"Đã nạp Preset '{ptitle}' ({len(self.selector.selected_ids())} mục)."
            self.overlay = "none"
        return None


def _render_status_pill(status: str, pal: Palette) -> str:
    if status == "INSTALLED":
        return pal.soft_green("INSTALLED")
    if status == "MISSING":
        return pal.soft_yellow("MISSING  ")
    if status == "SOON":
        return pal.magenta("SOON     ")
    return pal.cyan("READY    ")


def _render_scope_pill(requires_admin: bool, pal: Palette) -> str:
    return pal.soft_yellow("ADMIN") if requires_admin else pal.blue("USER ")


def _render_header(
    env_info: Dict[str, Any],
    wg_status: Dict[str, Any],
    st_status: Dict[str, Any],
    width: int,
    box: BoxChars,
    pal: Palette,
) -> List[str]:
    lines: List[str] = [box_top(width, box, pal)]

    left_title = pal.accent(f"{__app_name__.upper()} v{__version__}") + pal.dim("  Windows 11 LTSC 2024 & Better-Skill CLI")
    right_tag = pal.dim("github.com/lehieira/HyperDow11")
    inner_w = width - 4
    gap = inner_w - visible_width(left_title) - visible_width(right_tag)
    if gap >= 2:
        header_row = left_title + (" " * gap) + right_tag
    else:
        header_row = left_title
    lines.append(box_line(header_row, width, box, pal))

    admin_pill = pal.green("ADMIN") if env_info.get("is_admin") else pal.yellow("USER")
    wg_pill = pal.soft_green(wg_status["version"]) if wg_status.get("installed") else pal.soft_yellow("MISSING")
    st_pill = pal.soft_green("OK") if st_status.get("store_installed") else pal.soft_yellow("MISSING")
    os_short = truncate_visible(str(env_info.get("os_caption", "Windows")).replace("Microsoft ", ""), 28)
    sep = pal.dim(f" {box.v} ")

    info_row = (
        pal.dim("OS: ") + pal.text(f"{os_short} {env_info.get('build_number', 0)} ({env_info.get('architecture', 'x64')})")
        + sep + pal.dim("Role: ") + admin_pill
        + sep + pal.dim("WinGet: ") + wg_pill
        + sep + pal.dim("Store: ") + st_pill
    )
    lines.append(box_line(info_row, width, box, pal))
    lines.append(box_mid(width, box, pal))
    return lines


def _render_tab_bar(state: TUIState, width: int, box: BoxChars, pal: Palette) -> List[str]:
    """Renders 8 clean category tabs across 2 balanced rows (4 tabs/row) with live selected badges."""
    inner_w = width - 4
    col_w = max(17, inner_w // 4)
    rows: List[List[Dict[str, Any]]] = [state.groups[:4], state.groups[4:8]]
    lines: List[str] = []

    for row_idx, grp_row in enumerate(rows):
        cells: List[str] = []
        for col_idx, grp in enumerate(grp_row):
            global_idx = row_idx * 4 + col_idx
            gid = grp["id"]
            is_active = global_idx == state.active_tab
            num = global_idx + 1
            title = grp.get("tab_title", gid)

            if gid == "debloat":
                badge = "(Soon)"
            else:
                sel_cnt, tot_cnt = state.tab_selected_count(gid)
                badge = f"{sel_cnt}/{tot_cnt}"

            raw_label = f"[{num} {title} {badge}]" if is_active else f" {num} {title} {badge} "
            if is_active:
                styled = pal.active_tab(raw_label)
            else:
                if gid != "debloat" and state.tab_selected_count(gid)[0] > 0:
                    styled = pal.dim(f" {num} ") + pal.text(title) + " " + pal.soft_green(badge) + " "
                else:
                    styled = pal.dim(raw_label)

            cells.append(pad_right(styled, col_w))
        lines.append(box_line("".join(cells), width, box, pal))

    lines.append(box_mid(width, box, pal))
    return lines


def render_tui_frame(
    state: TUIState,
    env_info: Dict[str, Any],
    wg_status: Dict[str, Any],
    st_status: Dict[str, Any],
    item_states: Dict[str, str],
    width: int = 92,
    unicode_box: bool = True,
    use_color: bool = True,
) -> str:
    """Renders the complete TUI frame (header + tabs + active view/overlay + detail + keybinds)."""
    width = max(78, min(width, 124))
    box = UNICODE_BOX if unicode_box else ASCII_BOX
    pal = Palette(enabled=use_color)
    inner_w = width - 4

    lines: List[str] = []
    lines.extend(_render_header(env_info, wg_status, st_status, width, box, pal))

    if state.overlay == "preset":
        lines.append(box_line(pal.accent("CHON NHANH PRESET (↑/↓ Di chuyen  Enter Ap dung  Esc Quay lai)"), width, box, pal))
        lines.append(box_mid(width, box, pal))
        for idx, (_, ptitle, pdesc) in enumerate(state.preset_choices):
            is_cur = idx == state.preset_cursor
            ptr = pal.accent(box.ptr) if is_cur else " "
            name_col = pad_right(pal.title(ptitle) if is_cur else pal.text(ptitle), 24)
            desc_w = max(20, inner_w - 28)
            desc_col = pal.dim(truncate_visible(pdesc, desc_w))
            lines.append(box_line(f"{ptr} {name_col}  {desc_col}", width, box, pal, highlight=is_cur))
        lines.append(box_mid(width, box, pal))
        lines.append(box_line(pal.dim("Meo: Sau khi nap Preset, ban van co the dung Space bat/tat tung muc rieng."), width, box, pal))
        lines.append(box_bottom(width, box, pal))
        return "\n".join(lines)

    if state.overlay == "summary":
        chosen = state.selector.selected_options()
        needs_admin = any(bool(o.get("requires_admin")) for o in chosen)
        lines.append(
            box_line(
                pal.accent(f"TOM TAT CAC MUC DA CHON ({len(chosen)} muc)")
                + pal.dim("  |  Quyen can: ")
                + (pal.yellow("ADMIN") if needs_admin else pal.blue("USER")),
                width, box, pal,
            )
        )
        lines.append(box_mid(width, box, pal))
        if not chosen:
            lines.append(box_line(pal.soft_yellow("Chua co option nao duoc chon."), width, box, pal))
        else:
            for grp in state.groups:
                g_items = [o for o in chosen if o["group"] == grp["id"]]
                if not g_items:
                    continue
                g_names = ", ".join(o.get("short_label", o["id"]) for o in g_items)
                prefix = pad_right(pal.cyan(f"{grp['tab_title']} ({len(g_items)})"), 18)
                wrapped = textwrap.wrap(g_names, width=max(30, inner_w - 20)) or [""]
                lines.append(box_line(f"{prefix}  {pal.text(wrapped[0])}", width, box, pal))
                for cont in wrapped[1:3]:
                    lines.append(box_line((" " * 20) + pal.text(cont), width, box, pal))
        lines.append(box_mid(width, box, pal))
        lines.append(
            box_line(
                pal.keycap("[R]") + pal.dim(" Chay cai dat   ")
                + pal.keycap("[D]") + pal.dim(" Chay thu Dry-Run   ")
                + pal.keycap("[Esc/Enter]") + pal.dim(" Quay lai danh sach"),
                width, box, pal,
            )
        )
        lines.append(box_bottom(width, box, pal))
        return "\n".join(lines)

    if state.overlay == "confirm_run":
        chosen = state.selector.selected_options()
        needs_admin = any(bool(o.get("requires_admin")) for o in chosen)
        lines.append(box_line(pal.yellow(f"XAC NHAN CHAY CAI DAT ({len(chosen)} OPTION DA CHON)"), width, box, pal))
        lines.append(box_mid(width, box, pal))
        lines.append(box_line(pal.text("HyperDow11 se thuc thi chinh xac cac muc ban da danh dau [") + pal.green(box.check) + pal.text("]:"), width, box, pal))
        preview_ids = ", ".join(o["id"] for o in chosen)
        for chunk in textwrap.wrap(preview_ids, width=inner_w - 2)[:4]:
            lines.append(box_line("  " + pal.cyan(chunk), width, box, pal))
        if needs_admin and not env_info.get("is_admin"):
            lines.append(box_line(pal.red("CANH BAO: Co muc yeu cau quyen Administrator nhung Terminal hien chua co quyen Admin!"), width, box, pal))
        else:
            lines.append(box_line(pal.soft_green("He thong se tu dong sao luu cau hinh goc truoc khi chinh sua (ho tro Rollback)."), width, box, pal))
        lines.append(box_mid(width, box, pal))
        lines.append(
            box_line(
                pal.green("[Enter / Y]") + pal.text(" Xac nhan chay ngay     ")
                + pal.red("[Esc / N]") + pal.text(" Huy va quay lai menu"),
                width, box, pal,
            )
        )
        lines.append(box_bottom(width, box, pal))
        return "\n".join(lines)

    if state.overlay == "confirm_rollback":
        lines.append(box_line(pal.yellow("XAC NHAN HOAN TAC (ROLLBACK) BAN SAO LUU GAN NHAT"), width, box, pal))
        lines.append(box_mid(width, box, pal))
        lines.append(box_line(pal.text("Se phuc hoi lai trang thai Windows Services & Store Policies tu backups/<moi-nhat>/backup-state.json."), width, box, pal))
        lines.append(box_mid(width, box, pal))
        lines.append(
            box_line(
                pal.green("[Enter / Y]") + pal.text(" Tien hanh Rollback     ")
                + pal.red("[Esc / N]") + pal.text(" Huy bo"),
                width, box, pal,
            )
        )
        lines.append(box_bottom(width, box, pal))
        return "\n".join(lines)

    # Standard Main Tabbed View
    lines.extend(_render_tab_bar(state, width, box, pal))

    # Column header for active tab
    grp = state.current_group()
    col_id_w = 17
    col_badge_w = 8
    col_scope_w = 5
    col_state_w = 9
    col_name_w = max(20, inner_w - (7 + col_id_w + col_badge_w + col_scope_w + col_state_w + 8))

    hdr = (
        "      "
        + pad_right(pal.dim("OPTION"), col_name_w) + "  "
        + pad_right(pal.dim("ID"), col_id_w) + "  "
        + pad_right(pal.dim("TYPE"), col_badge_w) + "  "
        + pad_right(pal.dim("ROLE"), col_scope_w) + "  "
        + pad_right(pal.dim("STATUS"), col_state_w)
    )
    lines.append(box_line(hdr, width, box, pal))

    tab_opts = state.current_tab_options()
    selected_set = set(state.selector.selected_ids())

    for idx, opt in enumerate(tab_opts):
        oid = opt["id"]
        is_cur = idx == state.cursor_index
        selectable = opt.get("selectable", True)
        is_sel = oid in selected_set

        ptr = pal.accent(box.ptr) if is_cur else " "
        if not selectable:
            chk = pal.dim(f"[{box.locked}]")
        elif is_sel:
            chk = pal.green(f"[{box.check}]")
        else:
            chk = pal.dim(f"[{box.uncheck}]")

        short_name = truncate_visible(opt.get("short_label", opt["label"]), col_name_w)
        name_styled = pal.title(short_name) if is_cur else (pal.text(short_name) if is_sel else pal.dim(short_name))
        id_styled = pal.cyan(oid) if is_cur else pal.dim(oid)
        badge_styled = pal.dim(opt.get("badge", "OPT")[:col_badge_w])
        scope_styled = _render_scope_pill(bool(opt.get("requires_admin", False)), pal)
        st_styled = _render_status_pill(item_states.get(oid, "READY"), pal)

        row = (
            f"{ptr} {chk} "
            + pad_right(name_styled, col_name_w) + "  "
            + pad_right(id_styled, col_id_w) + "  "
            + pad_right(badge_styled, col_badge_w) + "  "
            + pad_right(scope_styled, col_scope_w) + "  "
            + pad_right(st_styled, col_state_w)
        )
        lines.append(box_line(row, width, box, pal, highlight=is_cur))

    # Keep consistent visual height (min 7 rows in option panel so layout doesn't jump between tabs!)
    for _ in range(max(0, 7 - len(tab_opts))):
        lines.append(box_line("", width, box, pal))

    # Detail Description Box for focused option
    lines.append(box_mid(width, box, pal))
    focused = state.current_option()
    desc_text = focused.get("description", "") if focused else ""
    detail_lbl = "Chi tiết: " if unicode_box else "Chi tiet: "
    wrapped_desc = textwrap.wrap(desc_text, width=max(30, inner_w - 11)) or [""]
    lines.append(box_line(pal.cyan(detail_lbl) + pal.text(wrapped_desc[0]), width, box, pal))
    second_line = wrapped_desc[1] if len(wrapped_desc) > 1 else ""
    lines.append(box_line((" " * 10) + pal.text(second_line), width, box, pal))

    # Status / Toast + Keybind Bar
    lines.append(box_mid(width, box, pal))
    sel_count = len(state.selector.selected_ids())
    total_selectable = len(state.selector.selectable_options)
    ws_part = f"  {box.v}  WS: {truncate_visible(str(state.workspace), 16)}" if state.workspace else ""

    if state.toast:
        status_line = pal.soft_yellow(truncate_visible(state.toast, inner_w))
    else:
        chosen_lbl = f"Đã chọn: {sel_count}/{total_selectable}" if unicode_box else f"Selected: {sel_count}/{total_selectable}"
        arrows_lbl = "↑↓" if unicode_box else "j/k"
        tabs_lbl = "←→/1-8" if unicode_box else "1-8"
        status_line = (
            pal.green(chosen_lbl)
            + pal.dim(f" (Preset: {state.active_preset_label}{ws_part})  {box.v}  ")
            + pal.keycap(arrows_lbl) + pal.dim(" Move  ")
            + pal.keycap("Space") + pal.dim(" Tick  ")
            + pal.keycap(tabs_lbl) + pal.dim(" Tab")
        )
    lines.append(box_line(status_line, width, box, pal))

    keys_line = (
        pal.keycap("[A]") + pal.dim("Tab ")
        + pal.keycap("[P]") + pal.dim("Preset ")
        + pal.keycap("[S]") + pal.dim("Sum ")
        + pal.keycap("[W]") + pal.dim("WS ")
        + pal.keycap("[R]") + pal.green("Run ")
        + pal.keycap("[D]") + pal.cyan("DryRun ")
        + pal.keycap("[V]") + pal.dim("Verify ")
        + pal.keycap("[U]") + pal.dim("Undo ")
        + pal.keycap("[Q]") + pal.dim("Quit")
    )
    lines.append(box_line(keys_line, width, box, pal))
    lines.append(box_bottom(width, box, pal))
    return "\n".join(lines)


def render_catalog_overview(
    catalog: Dict[str, Any],
    width: int = 92,
    unicode_box: Optional[bool] = None,
    use_color: bool = True,
) -> str:
    """Clean boxed categorized table output for `hyperdow11 --list-options`."""
    if unicode_box is None:
        unicode_box = supports_unicode_console()
    width = max(78, min(width, 114))
    box = UNICODE_BOX if unicode_box else ASCII_BOX
    pal = Palette(enabled=use_color)
    inner_w = width - 4

    lines: List[str] = [
        box_top(width, box, pal),
        box_line(pal.accent(f"{__app_name__.upper()} v{__version__}") + pal.text(" - Danh muc tuy chon rieng biet (--select <id1,id2,...>)"), width, box, pal),
        box_mid(width, box, pal),
    ]

    id_w = 19
    role_w = 5
    badge_w = 8
    name_w = max(20, inner_w - (id_w + role_w + badge_w + 8))

    for grp in catalog["groups"]:
        gid = grp["id"]
        grp_opts = [o for o in catalog["options"] if o["group"] == gid]
        if not grp_opts:
            continue
        lines.append(box_line(pal.cyan(grp["title"]) + pal.dim(f"  [group:{gid}]"), width, box, pal))
        for opt in grp_opts:
            oid = opt["id"]
            role = _render_scope_pill(bool(opt.get("requires_admin", False)), pal)
            badge = pal.magenta(f"{opt.get('badge', 'SOON'):<{badge_w}}") if not opt.get("selectable", True) else pal.dim(f"{opt.get('badge', 'OPT'):<{badge_w}}")
            label = truncate_visible(opt.get("short_label", opt["label"]), name_w)
            row = (
                "  "
                + pad_right(pal.title(oid) if opt.get("selectable", True) else pal.dim(oid), id_w) + "  "
                + pad_right(pal.text(label) if opt.get("selectable", True) else pal.dim(label), name_w) + "  "
                + badge + "  "
                + role
            )
            lines.append(box_line(row, width, box, pal))

    lines.append(box_mid(width, box, pal))
    lines.append(box_line(pal.accent("PRESETS (--profile <name>):"), width, box, pal))
    for pname, pmeta in catalog["presets"].items():
        row = "  " + pad_right(pal.green(pname), 14) + "  " + pal.text(truncate_visible(pmeta["label"], inner_w - 18))
        lines.append(box_line(row, width, box, pal))
    lines.append(box_bottom(width, box, pal))
    return "\n".join(lines)


class HyperDow11TUI:
    """Interactive Zero-Flicker Windows Terminal TUI Runner (pure Python msvcrt + ANSI)."""

    def __init__(
        self,
        catalog: Dict[str, Any],
        get_env_fn: Callable[[], Dict[str, Any]],
        get_wg_fn: Callable[[], Dict[str, Any]],
        get_st_fn: Callable[[], Dict[str, Any]],
        execute_fn: Callable[[List[str], Optional[Path], bool], int],
        verify_fn: Callable[[Dict[str, Any]], Any],
        rollback_fn: Callable[[Dict[str, Any]], int],
        initial_workspace: Optional[Path] = None,
    ) -> None:
        self.catalog = catalog
        self.get_env_fn = get_env_fn
        self.get_wg_fn = get_wg_fn
        self.get_st_fn = get_st_fn
        self.execute_fn = execute_fn
        self.verify_fn = verify_fn
        self.rollback_fn = rollback_fn
        self.state = TUIState(catalog, initial_preset="standard", workspace=initial_workspace)
        self._unicode = supports_unicode_console()

    @staticmethod
    def _enter_alt_screen() -> None:
        sys.stdout.write("\033[?1049h\033[?25l\033[2J\033[H")
        sys.stdout.flush()

    @staticmethod
    def _exit_alt_screen() -> None:
        sys.stdout.write("\033[?25h\033[?1049l")
        sys.stdout.flush()

    def _terminal_width(self) -> int:
        try:
            cols = shutil.get_terminal_size(fallback=(96, 30)).columns
        except Exception:
            cols = 96
        return max(78, min(cols - 2, 118))

    def _refresh_probes(self) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any], Dict[str, str]]:
        env_info = self.get_env_fn()
        wg_status = self.get_wg_fn()
        st_status = self.get_st_fn()
        item_states = probe_installed_states(self.catalog, wg_status, st_status)
        return (env_info, wg_status, st_status, item_states)

    def run(self) -> int:
        if msvcrt is None or not sys.stdin.isatty() or not sys.stdout.isatty():
            return self._run_fallback_text_menu()

        env_info, wg_status, st_status, item_states = self._refresh_probes()
        in_alt = False

        try:
            self._enter_alt_screen()
            in_alt = True

            while True:
                width = self._terminal_width()
                frame = render_tui_frame(
                    state=self.state,
                    env_info=env_info,
                    wg_status=wg_status,
                    st_status=st_status,
                    item_states=item_states,
                    width=width,
                    unicode_box=self._unicode,
                    use_color=True,
                )
                sys.stdout.write("\033[H" + frame + "\033[J")
                sys.stdout.flush()

                key = read_key_windows()
                action = self.state.handle_key(key)
                if action is None:
                    continue
                if action == "QUIT":
                    return 0

                # Temporarily leave alternate screen so logs & prompts scroll cleanly in real terminal
                self._exit_alt_screen()
                in_alt = False

                if action == "WORKSPACE":
                    print("\nNhap duong dan thu muc du an de sync Better-Skill .agents/ (de trong de xoa):")
                    val = input("  Workspace> ").strip().strip('"')
                    self.state.workspace = Path(val) if val else None
                    self.state.toast = f"Workspace: {self.state.workspace or 'Da xoa'}"
                elif action in ("RUN", "DRYRUN"):
                    self.execute_fn(self.state.selector.selected_ids(), self.state.workspace, action == "DRYRUN")
                    input("\n  Nhan Enter de quay lai giao dien HyperDow11...")
                    if action == "RUN":
                        env_info, wg_status, st_status, item_states = self._refresh_probes()
                elif action == "VERIFY":
                    self.verify_fn(env_info)
                    input("\n  Nhan Enter de quay lai giao dien HyperDow11...")
                elif action == "ROLLBACK":
                    self.rollback_fn(env_info)
                    input("\n  Nhan Enter de quay lai giao dien HyperDow11...")
                    env_info, wg_status, st_status, item_states = self._refresh_probes()

                self._enter_alt_screen()
                in_alt = True
        finally:
            if in_alt:
                self._exit_alt_screen()

    def _run_fallback_text_menu(self) -> int:
        """Non-TTY fallback using the same clean boxed renderer."""
        env_info, wg_status, st_status, item_states = self._refresh_probes()
        while True:
            print(
                render_tui_frame(
                    state=self.state,
                    env_info=env_info,
                    wg_status=wg_status,
                    st_status=st_status,
                    item_states=item_states,
                    width=self._terminal_width(),
                    unicode_box=self._unicode,
                    use_color=False,
                )
            )
            try:
                raw = input("HyperDow11 (1-8 tab | r run | d dry-run | v verify | q quit)> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return 0
            if raw in ("q", "quit", "0"):
                return 0
            if raw == "r":
                self.execute_fn(self.state.selector.selected_ids(), self.state.workspace, False)
            elif raw == "d":
                self.execute_fn(self.state.selector.selected_ids(), self.state.workspace, True)
            elif raw == "v":
                self.verify_fn(env_info)
            elif raw in "12345678" and len(raw) == 1:
                self.state.set_tab(int(raw) - 1)
