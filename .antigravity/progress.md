# Project Progress

## Completed
- [x] Clone repo gốc `Better-Skill` và hoàn tất Spec/Plan/Tasks
- [x] T001–T003: Đóng gói `antigravity/`, `terminal/`, `.gitignore`, `.gitattributes`
- [x] T004–T005: Viết tests TDD (`tests/BetterSkill.Tests.ps1`, `tests/test_linux.sh`)
- [x] T006–T009: Viết detector scripts, `install.ps1`, `install.sh`, `README.md`
- [x] T010–T011: Kiểm định pass 100% trên Windows PowerShell 5.1, PowerShell 7 và Linux `bash`; quét sạch PII/Secret và push lên GitHub
- [x] Bugfix `linux-detect-eval-crash`: thay `eval "$DETECT_OUT"` bằng line-by-line parser trong `install.sh`, bọc `main()`, guard `stdin` cho pipe `curl | bash`
- [x] Phase E: Chỉ Windows cài PowerShell 7.7.0 & Windows Terminal 1.25.3131.0 từ `.msixbundle` (`Add-AppxPackage` + fallback `winget`); Linux chỉ cài Oh My Posh + Nerd Font + `bash`/`zsh`
- [x] Hardening & Skills Sync (`installer-hardening-and-skills-sync`):
  - [x] Sửa triệt để crash `ExecutionPolicy = Restricted` (`Expand-ZipArchiveNative`, `Invoke-ScriptInMemory`, `Invoke-ExternalScriptBypassPolicy`, `Ensure-CurrentUserExecutionPolicy`)
  - [x] Viết lại `Install-FiraCodeNerdFont` bền vững sau restart (binary TTF Full Name parser, HKLM/HKCU, cấp SID ACL `S-1-15-2-1`/`S-1-15-2-2`/`S-1-5-19` cho Windows Terminal & FontCache, self-healing)
  - [x] Đồng bộ 2 skills mới (`ponytail`, `ponytail-review` -> 26 global skills) và 1 rule mới (`ponytail.md` -> 10 rules)
  - [x] Pass 100%: PS 5.1 (12/12), PS 7 (12/12), Linux bash (5/5), live Windows font repair (18 faces)

## In Progress / Backlog
- Không còn task tồn đọng.
