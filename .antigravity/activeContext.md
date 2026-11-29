# Active Context

## Current Focus
- Đã khắc phục triệt để 2 lỗi cốt lõi trên Windows (`ExecutionPolicy = Restricted` khi chạy `irm ... | iex` và lỗi mất `FiraCode Nerd Font` sau khi restart máy), đồng thời đồng bộ thêm 2 Global Core Skills mới (`ponytail`, `ponytail-review` -> tổng **26**) và 1 Rule mới (`ponytail.md` -> tổng **10**) vào `Better-Skill` và đẩy lên GitHub `main`.

## Key Technical Decisions
- **ExecutionPolicy-proof Windows bootstrap**: Thay `Expand-Archive` (`Microsoft.PowerShell.Archive.psm1`, vốn lỗi dưới `Restricted`) bằng `Expand-ZipArchiveNative` dùng .NET `System.IO.Compression.ZipFile` (kèm Zip-Slip guard); chạy `detect-antigravity.ps1` in-memory qua `Invoke-ScriptInMemory`; chạy `validate_skills.ps1` qua subshell `Invoke-ExternalScriptBypassPolicy` (`-EncodedCommand` + env vars) cô lập exit code; đặt `CurrentUser = RemoteSigned` (best-effort) qua `Ensure-CurrentUserExecutionPolicy` để `$PROFILE` Oh My Posh tự nạp khi mở lại PowerShell.
- **Restart-persistent Windows Font (`Install-FiraCodeNerdFont`)**: Bỏ phụ thuộc `oh-my-posh font install`; tải trực tiếp `FiraCode.zip`, đọc đúng **TrueType Internal Full Font Name (Name ID 4)** từ binary `.ttf`; tự chọn System-wide (`C:\Windows\Fonts` + `HKLM` filename) nếu là Admin, hoặc Per-User (`%LOCALAPPDATA%\Microsoft\Windows\Fonts` + `HKCU` full path + cấp quyền `icacls` theo SID không phụ thuộc ngôn ngữ cho `S-1-15-2-1` ALL APPLICATION PACKAGES, `S-1-15-2-2` ALL RESTRICTED APPLICATION PACKAGES, `S-1-5-19` LOCAL SERVICE/FontCache + `Unblock-File`); dọn key Registry lỗi dạng filename cũ; gọi `AddFontResourceW` + `SendMessageTimeoutW(WM_FONTCHANGE)`; tự kiểm tra & tự sửa (self-healing).
- **Dynamic asset counts**: `install.ps1` và `install.sh` tự đếm số Global Core Skills (26), Plugins (5 / 17 skills) và Rules (10) thay vì hardcode.

## Hot Files
- `install.ps1`, `install.sh`
- `scripts/detect-antigravity.ps1`, `scripts/detect-antigravity.sh`
- `tests/BetterSkill.Tests.ps1`, `tests/test_linux.sh`
- `antigravity/skills/ponytail/SKILL.md`, `antigravity/skills/ponytail-review/SKILL.md`, `antigravity/rules/ponytail.md`

## Next Steps
1. Người dùng có thể chạy lại one-liner `irm https://raw.githubusercontent.com/lehieira/Better-Skill/main/install.ps1 | iex` trên bất kỳ máy Windows mới nào (kể cả `ExecutionPolicy = Restricted`) hoặc restart máy để kiểm chứng font `FiraCode Nerd Font` bền vững.
