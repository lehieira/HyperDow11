# Tasks: Installer Hardening & New Skills Sync

## Phase A: Sync New Skills & Rules
- [x] T001 [AC-05] Copy `ponytail/SKILL.md`, `ponytail-review/SKILL.md`, và `rules/ponytail.md` từ `~/.gemini/config/` vào `antigravity/`

## Phase B: TDD Red (Write Failing Tests First)
- [x] T002 [AC-01, AC-03, AC-04, AC-05] Cập nhật `tests/BetterSkill.Tests.ps1` (26 skills / 10 rules) và bổ sung test tái hiện `ExecutionPolicy = Restricted` via `iex`, test `.NET ZipFile` dưới `Restricted`, test `Get-TrueTypeFontFullName`, và test `Register-FontFiles`/`Test-FiraCodeFontRegistered` self-healing; chạy xác nhận FAIL (Red)
- [x] T003 [P] [AC-05] Cập nhật `tests/test_linux.sh` kiểm tra 26 global skills & 10 rules

## Phase C: Implementation (TDD Green & Refactor)
- [x] T004 [AC-01, AC-02] Nâng cấp `install.ps1`: `[CmdletBinding()]`, bật TLS 1.2, `Expand-ZipArchiveNative` (.NET ZipFile + Zip-Slip guard), `Unblock-TreeFiles`, `Invoke-ScriptInMemory`, `Invoke-ExternalScriptBypassPolicy`, `Ensure-CurrentUserExecutionPolicy`, `$env:BETTER_SKILL_SOURCE_DIR`, và cờ `-LoadFunctionsOnly`
- [x] T005 [AC-03, AC-04] Viết lại hoàn toàn `Install-FiraCodeNerdFont` trong `install.ps1` (binary TTF Full Name parser, Admin HKLM / Standard User HKCU + AppContainer/FontCache ACL `S-1-15-2-1`/`S-1-15-2-2`/`S-1-5-19`, dọn key lỗi, lock-safe copy, `AddFontResourceW` + `SendMessageTimeoutW`, self-healing verification)
- [x] T006 [AC-05] Cập nhật dynamic skill/rule counts và tài liệu trong `install.ps1`, `install.sh`, `README.md`, `antigravity/README.md`

## Phase D: Verification, Hygiene & GitHub Push
- [x] T007 [AC-01..AC-06] Chạy toàn bộ Pester test suite (Windows PowerShell 5.1: 12/12 PASS & PowerShell 7: 12/12 PASS), live Windows font self-healing verification (18 faces repaired), và `tests/test_linux.sh` (ALL LINUX TESTS PASSED)
- [x] T008 [AC-07] Quét Secret/PII (`secret-leak-prevention`), kiểm tra `git status`/`git diff`, cập nhật `.antigravity/activeContext.md` & `.antigravity/progress.md`, commit & push lên GitHub `main`
