# Architectural Plan: Integrate Curated Skills from `ptn1411/skill`

## 1. Chiến Lược Đóng Gói An Toàn
1. Tải bản nén `https://github.com/ptn1411/skill/archive/refs/heads/main.zip` vào thư mục tạm ngoài repo (`%TEMP%`), giải nén an toàn bằng `extract_zip_safe` (anti Zip-Slip).
2. Chỉ sao chép **whitelist 26 thư mục skill hợp lệ** (tuyệt đối bỏ qua 8 skill bypass/keygen/patcher, bỏ qua `tests/`, `__pycache__/`, `.pyc`, và mọi file định dạng bị chặn `.log`/`.db`/`.pem`/`.key`/`.env`).
3. Phân bổ chuẩn `skill-architect-generator`:
   - `antigravity/skills/windows-disk-cleanup/` (Global Skill — dùng cho mọi dự án Windows).
   - `antigravity/plugins/security-audit-ops/skills/<12 skills>/` + `plugin.json`.
   - `antigravity/plugins/artifact-static-audit/skills/<13 skills>/` + `plugin.json`.
4. Kiểm định & Chuẩn hóa:
   - Xác minh mọi `SKILL.md` có YAML frontmatter `name` khớp chính xác tên thư mục, không chứa U+FFFD, mô tả không rỗng.
   - Quét toàn bộ file nhập vào tìm chuỗi vi phạm `BetterSkill.Tests.ps1` AC-08 (`-----BEGIN ... PRIVATE KEY-----`, `ghp_`, `AIzaSy`, `sk_live_`, đường dẫn cá nhân, SĐT/email thật); ẩn danh/làm sạch nếu phát hiện fixture mẫu chạm pattern.
5. Cập nhật `hyperdow11/catalog.json` (cập nhật mô tả `bs.skills`: `27 Global Skills, 7 Plugins (42 skills), 10 Rules`), `README.md`, và thêm kiểm thử tự động trong `tests/test_better_skill_and_cli.py` xác minh có đúng 27 global skills, 7 plugins, có `windows-disk-cleanup` + 2 plugin mới và không chứa bất kỳ skill bị cấm nào!
6. Đồng bộ lên `~/.gemini/` cục bộ bằng chính `hyperdow11.modules.better_skill.install_antigravity_skills` và chạy `validate_skills.ps1` kiểm chứng SHA-256 parity 100% giữa `~/.gemini/config/skills/` và `~/.gemini/skills/`.
