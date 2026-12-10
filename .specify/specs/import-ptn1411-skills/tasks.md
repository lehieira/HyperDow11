# Tasks: Integrate Curated Skills from `ptn1411/skill`

- [x] T001 [AC-01] Bổ sung test TDD vào `tests/test_better_skill_and_cli.py` kiểm tra có đủ `windows-disk-cleanup` (27 Global Skills), 2 plugin mới (`security-audit-ops` 12 skills, `artifact-static-audit` 13 skills -> tổng 7 plugins / 42 plugin skills) và 0 skill bị cấm (kỳ vọng FAIL)
- [x] T002 [AC-01] Tải `ptn1411/skill` vào `%TEMP%` và trích xuất đúng whitelist 26 skill hợp lệ vào `antigravity/skills/windows-disk-cleanup/`, `antigravity/plugins/security-audit-ops/` và `antigravity/plugins/artifact-static-audit/` kèm `plugin.json` chuẩn
- [x] T003 [AC-02, AC-03] Chạy kiểm định `validate_skills.ps1` trên `antigravity/` và quét Secret/PII/fixture nhạy cảm toàn bộ file mới nhập, xử lý dứt điểm mọi cảnh báo/lỗi
- [x] T004 [AC-01, AC-04] Cập nhật mô tả số lượng Skills/Plugins trong `hyperdow11/catalog.json` và `README.md`
- [x] T005 [AC-02, AC-04] Đồng bộ sang `~/.gemini/` cục bộ, chạy `validate_skills.ps1` trên `~/.gemini/` (SHA-256 mirror parity 100%), chạy toàn bộ 31+ Python tests (offscreen Qt) + 12 Pester tests (`BetterSkill.Tests.ps1`)
- [x] T006 [AC-04] Cập nhật `.antigravity/{activeContext.md, progress.md}`, commit theo Conventional Commits và push lên `https://github.com/lehieira/HyperDow11` (`main`)
