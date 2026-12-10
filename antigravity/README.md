# Antigravity Rules & Skills Ecosystem 🛡️🚀

Bộ cấu hình tiêu chuẩn tối thượng dành cho trợ lý lập trình **Antigravity AI (Google DeepMind)**. Kho lưu trữ này chứa toàn bộ các **Quy tắc bắt buộc (Rules)** và **Kỹ năng chuyên sâu (Skills)** nhằm biến Agent thành một kỹ sư phần mềm cao cấp, tuân thủ kỷ luật kỹ thuật nghiêm ngặt, bảo mật đa tầng và không bao giờ viết code cẩu thả.

---

## 🏗️ 1. Sơ Đồ Kiến Trúc Luồng Vận Hành (End-to-End Pipeline)

Mọi yêu cầu lập trình đi qua hệ sinh thái này đều được kiểm soát chặt chẽ qua chuỗi 6 giai đoạn:

```mermaid
flowchart TD
    UserReq["Yêu cầu từ người dùng"] --> Gate0["Phase 0: Approval Gate (confirm-before-action)<br>Phân tích Read-only & Hỏi duyệt qua grill-me Box"]
    
    Gate0 -- "Người dùng duyệt [x]" --> SpecKit["Phases 1-3: Spec Kit Lifecycle<br>Specify (Đặc tả) -> Plan (Kiến trúc) -> Tasks (Chia nhỏ)"]
    
    SpecKit --> SuperpowersTDD["Phase 4: Implement (Kỷ luật TDD Superpowers)<br>Viết Test FAIL (Red) -> Viết Code PASS (Green) -> Refactor"]
    
    SuperpowersTDD --> HardenedChecks["Tuân thủ 100% Tiêu Chuẩn Song Hành:<br>- hardened-backend-security (Chống IDOR, Mass Assignment, SQLi)<br>- ui-ux-pro-architect (Đủ 4 trạng thái UI, WCAG AA, Mobile-first)"]
    
    HardenedChecks --> VerifyGate["Phase 5: Verification Gate (speckit-converge)<br>Chống thoái lui Zero Regression & Đối soát 100% AC"]
    
    VerifyGate --> PrelaunchAudit["Cổng Tiền Kiểm Định: vercel-prelaunch-checklist<br>Rà soát tuần tự 3 Chốt (Code Hygiene -> Auth & DB -> Headers)"]
    
    PrelaunchAudit -- "Đạt 100% [x]" --> SafeDeploy["Triển Khai An Toàn: vercel-sandbox-deployer<br>Tạo Git Tag Backup -> Push GitHub -> Deploy Vercel Sandbox"]
```

---

## 📜 2. Danh Mục 10 Bộ Quy Tắc Cốt Lõi (`rules/`)

| Quy tắc (Rule File) | Vai trò & Kỷ luật thực thi |
| :--- | :--- |
| **`confirm-before-action.md`** | **Phase 0: Approval Gate** — Cấm tự ý sửa code/tạo file bừa bãi. Bắt buộc hiển thị hộp trắc nghiệm tương tác `ask_question` (`grill-me`) để thống nhất giải pháp và xin duyệt trước. |
| **`speckit-enforcer.md`** | **Phases 1-5: Spec Kit + Superpowers TDD** — Chu trình phát triển chuẩn: Đặc tả $\rightarrow$ Kiến trúc $\rightarrow$ Task 2-5 phút $\rightarrow$ Viết test trước (Red) rồi mới viết code (Green) $\rightarrow$ Nghiệm thu chống thoái lui. |
| **`hardened-backend-security.md`** | **Bảo mật Backend nghiêm ngặt** — Cấm shortcut/TODO. Validate Schema, chống Mass Assignment, triệt tiêu BOLA/IDOR bằng query-level scoping, bọc Transaction, DTO an toàn. |
| **`ui-ux-pro-architect.md`** | **Kiến trúc UI/UX chuyên nghiệp** — Bắt buộc đủ 4 trạng thái (*Loading*, *Empty*, *Error*, *Data*), chống double-submit, chuẩn khoảng cách bội số 4px/8px, WCAG AA, mobile-first a11y. |
| **`secret-leak-prevention.md`** | **Phòng chống rò rỉ Secret & PII** — Chặn file DB/Data (`.csv`, `.sql`, `.db`), quét sạch SĐT thật, CCCD/CMND, email cá nhân và token trước khi commit/push/deploy. |
| **`vercel-prelaunch-checklist.md`** | **Rà soát 3 Chốt kiểm định trước Deploy** — Kiểm soát Step-by-step Hard Stop: Chốt 1 (Code Hygiene) $\rightarrow$ Chốt 2 (Auth & Access) $\rightarrow$ Chốt 3 (Input, Upload, Rate limit, Headers). |
| **`vercel-sandbox-deployer.md`** | **Sao lưu GitHub & Deploy Sandbox** — Nguyên tắc *"No GitHub Backup = No Vercel Deploy"*. Bắt buộc đẩy Git Tag backup lên GitHub thành công trước khi deploy preview. |
| **`software-diagram-architect.md`** | **Kiến trúc & Vẽ biểu đồ phần mềm** — Tự động phân tích code thật để vẽ Use Case, Sequence, ERD, Class, Flowchart xuất chuẩn Markdown, PlantUML, Draw.io và Desktop. |
| **`memory-bank.md`** | **Bộ nhớ phiên làm việc lâu dài** — Quản trị trạng thái qua `.antigravity/` (`activeContext.md`, `progress.md`), chống full-scan lãng phí context token. |
| **`ponytail.md`** | **Kỷ luật Lazy Senior Dev chống over-engineering** — Áp dụng thang quyết định 6 bậc (`YAGNI -> reuse -> stdlib/native -> dependency sẵn có -> diff tối thiểu`), không bao giờ cắt bỏ bảo mật, 4 trạng thái UI hay TDD. |

---

## 🛠️ 3. Danh Mục 27 Global Core Skills (`skills/` & `config/skills/`)

### Nhóm Bảo Mật, UI/UX, Triển Khai & Thiết Kế (7 skills nền tảng)
1. **`grill-me`**: Phỏng vấn làm rõ yêu cầu, đánh giá trade-off kỹ thuật và phê duyệt kế hoạch qua hộp câu hỏi trắc nghiệm tương tác `ask_question`.
2. **`hardened-backend-security`**: Bộ tiêu chuẩn triển khai backend chống lỗ hổng OWASP Top 10, phòng chống Injection, kiểm soát truy cập và giao dịch nguyên tử.
3. **`ui-ux-pro-architect`**: Thiết kế giao diện và component tương tác cao cấp, thân thiện và tuân thủ Design System.
4. **`secret-leak-prevention`**: Công cụ quét và cảnh báo rò rỉ thông tin định danh cá nhân và khóa bí mật.
5. **`software-diagram-architect`**: Kỹ năng chuyên gia vẽ biểu đồ chuẩn học thuật và kỹ thuật từ source code thực tế.
6. **`vercel-prelaunch-checklist`**: Kịch bản kiểm tra chất lượng và an ninh 3 giai đoạn dành riêng cho các ứng dụng chạy trên Vercel.
7. **`vercel-sandbox-deployer`**: Tự động hóa kiểm thử cục bộ, sao lưu Git tag và deploy lên Vercel Preview Sandbox kèm hỗ trợ rollback tức thì.

### Nhóm Spec Kit, Memory Bank & Skill Factory (10 skills — Batch 1)
8. **`speckit-specify`**: Phase 1 — Lập đặc tả chức năng `.specify/specs/<feature>/spec.md` kèm Acceptance Criteria (`AC-xx`) kiểm chứng được.
9. **`speckit-plan`**: Phase 2 — Thiết kế kiến trúc, Data Model, API Contract, UI States và chiến lược test tại `plan.md`.
10. **`speckit-tasks`**: Phase 3 — Phân rã công việc nguyên tử 2–5 phút kèm thứ tự TDD Test-First tại `tasks.md`.
11. **`speckit-implement`**: Phase 4 — Thực thi theo kỷ luật Superpowers TDD (`Red -> Green -> Refactor`) và quy chuẩn bảo mật/UI.
12. **`speckit-converge`**: Phase 5 — Nghiệm thu đa chiều, chạy toàn bộ Test Suite (Zero Regression) và đối soát 100% `AC-xx`.
13. **`speckit-bug-assess`**: Bugfix Step 1 — Tái hiện lỗi bằng Reproduction Test FAIL ổn định tại `.specify/bugs/<bug>.md`.
14. **`speckit-bug-fix`**: Bugfix Step 2 — Truy vết nguyên nhân gốc rễ (Root-Cause Investigation) và sửa triệt để tại gốc.
15. **`speckit-bug-test`**: Bugfix Step 3 — Xác minh Reproduction Test chuyển PASS, bổ sung Regression Tests và chạy full suite.
16. **`memory-bank-manager`**: Khởi tạo, đồng bộ và nén file `.antigravity/` (`activeContext.md`, `progress.md`, `decisions.md`).
17. **`skill-architect-generator`**: Meta-skill thiết kế skill/plugin mới, đồng bộ 2 thư mục trên Windows và kiểm định tự động qua `scripts/validate_skills.ps1`.

### Nhóm Core Engineering, Quality & Lean (9 skills)
18. **`systematic-debugging`**: Điều tra lỗi đa tầng (log, network, DB state, `git bisect`, race condition) khi chưa rõ nguyên nhân gốc.
19. **`tdd-test-architect`**: Thiết kế Unit/Integration/Contract/E2E test fixtures, mocking boundary và dữ liệu giả lập sạch PII.
20. **`code-review-auditor`**: Tự review `git diff` theo 5 trục (edge cases, concurrency, resource leak, clean code, diff hygiene).
21. **`refactoring-surgeon`**: Tái cấu trúc mã nguồn cũ từng bước nhỏ an toàn kèm characterization tests giữ nguyên hành vi.
22. **`api-contract-designer`**: Thiết kế REST/OpenAPI/tRPC, RFC 7807 error envelope, pagination, idempotency và versioning.
23. **`database-architect-migrator`**: Chuẩn hóa schema/ràng buộc/index (`EXPLAIN ANALYZE`) và zero-downtime expand-contract migration.
24. **`git-workflow-hygiene`**: Conventional Commits, phân nhánh sạch, xử lý conflict có kiểm thử và tránh force-push rủi ro.
25. **`ponytail`**: Chế độ Lazy Senior Dev chống over-engineering (`lite`/`full`/`ultra`) áp dụng thang quyết định 6 bậc.
26. **`ponytail-review`**: Kiểm định chất lượng & săn lùng bloat/over-engineering cho diff/commit/PR theo 6 trục (Bug, Risk, Scale, Missing test, Speed, Lean).
27. **`windows-disk-cleanup`**: Quét dung lượng ổ đĩa Windows, tìm cache dev (`node_modules`, Rust `target`, build `.NET`/`Java`, Python cache, WSL/Docker VHDX) và dọn dẹp an toàn.

---

## 🧩 4. Danh Mục 7 Specialized Plugins (`config/plugins/` — 42 skills)

| Plugin | Skills đi kèm | Mục đích chính |
| :--- | :--- | :--- |
| **`fullstack-web-pro`** | `nextjs-fullstack-architect`, `auth-rbac-architect`, `web-performance-optimizer`, `seo-metadata-architect`, `motion-microinteraction` | Fullstack Next.js/React App Router, Auth/RBAC, Core Web Vitals, Technical SEO & Motion UI |
| **`devops-prod-ops`** | `docker-compose-architect`, `ci-cd-github-actions`, `observability-logging`, `incident-postmortem-runbook` | Container/Compose bảo mật, GitHub Actions CI/CD, JSON logging sạch PII & xử lý sự cố |
| **`ai-agent-kit`** | `prompt-engineering-eval`, `rag-pipeline-architect`, `mcp-server-builder` | Prompt + Evals định lượng, RAG phân quyền/trích dẫn & xây dựng MCP Server |
| **`java-enterprise-sql`** | `java-servlet-mvc-architect`, `sql-tuning-stored-proc` | Java Filter/Servlet/Service/DAO/JSP bảo mật & tối ưu SQL/deadlock |
| **`data-browser-ops`** | `etl-csv-excel-pipeline`, `browser-e2e-playwright`, `api-load-testing-k6` | ETL CSV/Excel streaming chống Formula Injection, E2E Playwright & load test k6 |
| **`security-audit-ops`** | `api-security-tester`, `web-app-scanner`, `web-logic-auditor`, `container-cloud-auditor`, `sbom-supply-chain-auditor`, `vulnerability-lookup`, `searching-exploit-db`, `network-scanner`, `windows-log-hunter`, `license-robustness-audit`, `pentest-script-generator`, `orchestrator-plugin-sdk` | Kiểm định bảo mật được ủy quyền (Web/API/Cloud/SBOM/CVE/Nmap/Windows Event Log) & đánh giá phòng thủ |
| **`artifact-static-audit`** | `binary-identifier`, `dotnet-decompiler`, `java-decompiler`, `javascript-deobfuscator`, `electron-app-analyzer`, `electron-builder-unpacker`, `electron-builder-repacker`, `tauri-unpacker`, `pyinstaller-unpacker`, `rust-binary-analyzer`, `ida-nuitka-reconstructor`, `vm-and-bytecode-reverse`, `symbolic-execution-tools` | Phân tích tĩnh & rà soát bảo mật cho phần mềm sở hữu hoặc được ủy quyền (.NET, Java, JS, Electron, Tauri, Python, Rust) |

> Chạy kiểm định toàn bộ Global Skills + Plugins bất kỳ lúc nào bằng:
> `powershell -ExecutionPolicy Bypass -File "~/.gemini/config/skills/skill-architect-generator/scripts/validate_skills.ps1"`

---

## 🚀 5. Hướng Dẫn Cài Đặt / Đồng Bộ Vào Máy Mới

Để áp dụng toàn bộ hệ sinh thái này trên máy tính của bạn:

```bash
# 1. Clone repository về máy
git clone https://github.com/lehieira/Better-Skill.git ~/.gemini/antigravity-hub

# 2. Đồng bộ Rules vào thư mục cấu hình toàn cục của Antigravity
cp -r ~/.gemini/antigravity-hub/rules/* ~/.gemini/config/rules/

# 3. Đồng bộ Skills vào thư mục kỹ năng toàn cục
cp -r ~/.gemini/antigravity-hub/skills/* ~/.gemini/config/skills/

# 4. Sao chép file chỉ thị toàn cục AGENTS.md
cp ~/.gemini/antigravity-hub/AGENTS.md ~/.gemini/AGENTS.md
```

Khởi động lại **Antigravity IDE**, toàn bộ hệ sinh thái bảo mật và chất lượng code sẽ tự động có hiệu lực ngay lập tức!
