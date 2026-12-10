# Feature Spec: Integrate Curated Defensive & Static-Audit Skills from `ptn1411/skill`

## 1. Mục tiêu & Phạm vi
- **Mục tiêu**: Tích hợp có chọn lọc **26 skill hợp lệ, sạch & phòng thủ** từ `https://github.com/ptn1411/skill` vào hệ sinh thái `antigravity/` của **HyperDow11** theo chuẩn `skill-architect-generator` (1 Global Skill + 2 Plugin Packs mới), đồng bộ lên `~/.gemini/` cục bộ và đẩy lên `https://github.com/lehieira/HyperDow11`.
- **In-Scope**:
  - **1 Global Skill mới** (`antigravity/skills/windows-disk-cleanup/`): Tổng Global Skills tăng từ **26 -> 27**.
  - **Plugin mới 1 — `security-audit-ops`** (`antigravity/plugins/security-audit-ops/`, 12 skills): `api-security-tester`, `container-cloud-auditor`, `license-robustness-audit`, `network-scanner`, `orchestrator-plugin-sdk`, `pentest-script-generator`, `sbom-supply-chain-auditor`, `searching-exploit-db`, `vulnerability-lookup`, `web-app-scanner`, `web-logic-auditor`, `windows-log-hunter`.
  - **Plugin mới 2 — `artifact-static-audit`** (`antigravity/plugins/artifact-static-audit/`, 13 skills): `binary-identifier`, `dotnet-decompiler`, `electron-app-analyzer`, `electron-builder-repacker`, `electron-builder-unpacker`, `ida-nuitka-reconstructor`, `java-decompiler`, `javascript-deobfuscator`, `pyinstaller-unpacker`, `rust-binary-analyzer`, `symbolic-execution-tools`, `tauri-unpacker`, `vm-and-bytecode-reverse`.
  - Kèm file chính sách tham chiếu `MASTER_POLICY.md` trong thư mục `references/` của từng plugin (không tạo file rác ở root).
  - Loại bỏ toàn bộ tệp kiểm thử nội bộ chứa chuỗi giả lập có nguy cơ chạm luật secret/PII, loại bỏ `.pyc`/`__pycache__`, chuẩn hóa frontmatter `name` khớp tên thư mục (`lowercase-kebab-case`) và `plugin.json` hợp lệ 100% với `validate_skills.ps1`.
  - Cập nhật số liệu mới (**27 Global Core Skills + 7 Plugins / 42 Plugin Skills**) trong `hyperdow11/catalog.json`, `README.md`, `antigravity/README.md`, đồng bộ sang `~/.gemini/` cục bộ (SHA-256 mirror khớp 100%) và đẩy lên GitHub.
- **Out-of-Scope (Bị từ chối tuyệt đối)**:
  - Tuyệt đối không tích hợp 8 skill bypass/keygen/patcher/decryptor: `dotnet-keygen`, `dotnet-patcher`, `binary-patcher`, `binary-protection-bypass`, `anti-debugging-techniques`, `writerpro-pentest`, `frida-hooker`, `nuitka-decryptor` (cũng không tích hợp `memory-dumper`, `network-interceptor`, `android-apk-pentester`, `master-unlock`, `cowork/`).

## 2. Tiêu Chí Nghiệm Thu (Acceptance Criteria)
- **AC-01 (Đủ 26 Skill Sạch & Không Có 8 Skill Bị Cấm)**: Given `antigravity/skills/` và `antigravity/plugins/`, When kiểm kê, Then có đúng **27 Global Skills** (gồm `windows-disk-cleanup`) và **7 Plugins** (**42 Plugin Skills**, gồm `security-audit-ops` 12 skills và `artifact-static-audit` 13 skills), 0 skill bị cấm tồn tại.
- **AC-02 (`validate_skills.ps1` Đạt 0 Errors)**: Given `validate_skills.ps1` chạy trên cả repo `antigravity/` lẫn `~/.gemini/` cục bộ, Then exit code `0`, `0 errors`, và SHA-256 parity 100% giữa `~/.gemini/config/skills/` và `~/.gemini/skills/`.
- **AC-03 (Secret & PII Hygiene Clean)**: Given `BetterSkill.Tests.ps1` AC-08 và bộ quét `secret-leak-prevention`, When kiểm tra toàn bộ file vừa nhập, Then 0 file `.env`/`.db`/`.sqlite`/`.log`/`.pem`/`.key` và 0 chuỗi private key/token/PII bị cấm.
- **AC-04 (Zero Regression & GitHub Sync)**: Given toàn bộ **30+ Python tests** (gồm headless Qt) + **12 Pester tests** (`BetterSkill.Tests.ps1`), When chạy hoàn chỉnh và đẩy lên `https://github.com/lehieira/HyperDow11` (`main`), Then 100% PASS và working tree sạch.
