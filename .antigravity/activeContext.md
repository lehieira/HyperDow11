# Active Context — HyperDow11 (Python 3 Terminal TUI v1.1.0)

## Current Focus
- Đã nâng cấp **HyperDow11 v1.1.0** lên giao diện **Modern Tabbed Terminal TUI** (Zero-GUI, 100% Python 3 Standard Library `msvcrt` + ANSI màu + khung bo góc Unicode `╭─╮│╰─╯`, fallback ASCII & non-TTY sạch) và đẩy lên `https://github.com/lehieira/HyperDow11.git` (`main`).
- Điểm nhấn TUI v1.1 (`hyperdow11/tui.py`):
  - **8 Tab nhóm gọn 1 màn hình** (4 Tab/dòng với bộ đếm `selected/total` và pill nổi bật trên Tab đang mở).
  - **Điều khiển tức thì bằng bàn phím**: `↑`/`↓` (`k`/`j`), `Space` tick `[✓]`/`[ ]`, `←`/`→`/`Tab`/`1..8` đổi Tab, `A` chọn cả Tab, `P` Preset Picker overlay, `S` Summary Review, `W` Workspace, `R` Confirm & Run, `D` Dry-Run, `V` Verify, `U` Rollback, `Q`/`Esc` thoát; vẽ trong Alternate Screen Buffer chống giật nháy và luôn khôi phục con trỏ trong `finally`.
  - **Live Status Badges**: quét batch 1 lần gắn `INSTALLED` / `MISSING` / `READY` / `SOON` + `ADMIN` / `USER` + khung mô tả tiếng Việt chi tiết cho từng option.
  - Đồng bộ khung hộp bo góc có màu cho `--list-options` và `--verify`.
- Kiểm định: **27/27 Python `unittest` PASS**, **12/12 Pester `BetterSkill.Tests.ps1` PASS**, `SECRET_PII_HITS=0`.

## Hot Files
- `hyperdow11/tui.py`, `hyperdow11/cli.py`, `hyperdow11/verify.py`, `hyperdow11/catalog.json`
- `hyperdow11/modules/{preflight,winget,store,windows_apps,better_skill,debloat}.py`
- `tests/{test_tui,test_core_and_selector,test_ltsc_modules,test_better_skill_and_cli}.py`

## Next Steps
1. Thảo luận và chốt danh sách các tùy chọn **Windows 11 LTSC Debloat** (phân loại mức rủi ro, auto-backup & rollback) để gắn trực tiếp vào Tab 8 (`hyperdow11/modules/debloat.py` + `hyperdow11/catalog.json`).
