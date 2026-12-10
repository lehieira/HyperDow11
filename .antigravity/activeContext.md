# Active Context — HyperDow11 v1.2.0 (Fluent Desktop UI + Terminal TUI + 27 Global / 7 Plugins)

## Current Focus
- Đã tích hợp có chọn lọc **26 skill sạch & phòng thủ** từ `https://github.com/ptn1411/skill` (loại bỏ tuyệt đối 8 skill bypass/keygen/patcher/decryptor), nâng tổng hệ sinh thái `antigravity/` trong **HyperDow11** lên **27 Global Core Skills + 7 Plugins (42 skills) + 10 Rules**:
  - **1 Global Skill mới**: `antigravity/skills/windows-disk-cleanup/`.
  - **Plugin mới 1 — `security-audit-ops` (12 skills)**: `api-security-tester`, `container-cloud-auditor`, `license-robustness-audit`, `network-scanner`, `orchestrator-plugin-sdk`, `pentest-script-generator`, `sbom-supply-chain-auditor`, `searching-exploit-db`, `vulnerability-lookup`, `web-app-scanner`, `web-logic-auditor`, `windows-log-hunter`.
  - **Plugin mới 2 — `artifact-static-audit` (13 skills)**: `binary-identifier`, `dotnet-decompiler`, `electron-app-analyzer`, `electron-builder-repacker`, `electron-builder-unpacker`, `ida-nuitka-reconstructor`, `java-decompiler`, `javascript-deobfuscator`, `pyinstaller-unpacker`, `rust-binary-analyzer`, `symbolic-execution-tools`, `tauri-unpacker`, `vm-and-bytecode-reverse`.
- Đã đồng bộ trực tiếp lên `~/.gemini/` cục bộ (`validate_skills.ps1`: `27 global + 42 plugin skills (7 plugins), 0 errors`, SHA-256 mirror parity 100%), cập nhật `hyperdow11/gui/window.py` nhận `log_path` tùy chọn để test không tạo log thừa trong `logs/`, và đẩy lên `https://github.com/lehieira/HyperDow11` (`main`).
- Kiểm định toàn diện: **31/31 Python `unittest` PASS**, **12/12 Pester `BetterSkill.Tests.ps1` PASS** (gồm AC-08 Secret/PII Hygiene Scan).

## Hot Files
- `antigravity/skills/windows-disk-cleanup/`, `antigravity/plugins/security-audit-ops/`, `antigravity/plugins/artifact-static-audit/`
- `app.py`, `run_gui.cmd`, `hyperdow11/gui/{window,pages,widgets,workers}.py`
- `hyperdow11.py`, `run.cmd`, `hyperdow11/catalog.json`, `tests/BetterSkill.Tests.ps1`, `tests/test_better_skill_and_cli.py`, `tests/test_gui_headless.py`

## Next Steps
1. Thảo luận và triển khai danh sách các tùy chọn **Windows 11 LTSC Debloat** (phân loại rủi ro, auto-backup & rollback) vào `hyperdow11/modules/debloat.py` + `DebloatPage` trên Fluent UI & Tab 8 trên Terminal TUI.
