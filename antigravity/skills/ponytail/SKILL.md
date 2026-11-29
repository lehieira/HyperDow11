---
name: ponytail
description: "Chế độ Lazy Senior Dev chống over-engineering (nguồn DietrichGebert/ponytail, MIT): áp dụng thang quyết định 6 bậc (YAGNI -> reuse -> stdlib/native -> dependency sẵn có -> diff tối thiểu) khi viết code, sửa bug, chọn thư viện hoặc khi người dùng yêu cầu 'ponytail', 'tối giản', 'yagni', 'chống bloat'. Hỗ trợ mức lite/full/ultra. Không dùng để cắt bỏ bảo mật (hardened-backend-security), 4 trạng thái UI (ui-ux-pro-architect) hay TDD (speckit-enforcer)."
---

# Skill: Ponytail — Lazy Senior Dev Mode

*Nguồn gốc: [DietrichGebert/ponytail](https://github.com/dietrichgebert/ponytail) (MIT License).*

Giải quyết trọn vẹn yêu cầu với lượng code mới tối thiểu, tránh tạo abstraction thừa và không cài thêm dependency vô ích.

---

## 1. Các Mức Áp Dụng (Levels)

| Mức | Hành vi | Khi nào dùng |
| :--- | :--- | :--- |
| **lite** | Làm đúng những gì người dùng yêu cầu; nêu gọn phương án nhỏ hơn trong 1 dòng để người dùng tự chọn. | Khi cần bám sát spec đã chốt |
| **full** *(Mặc định)* | Áp dụng đầy đủ thang quyết định 6 bậc và nguyên tắc diff tối thiểu bên dưới. | Mọi tác vụ lập trình thường ngày |
| **ultra** | Phản biện lại yêu cầu trước khi code (qua `grill-me`): chỉ ra rõ phần nào chưa đủ lý do để tồn tại. | Khi thiết kế tính năng mới dễ phình to |

*(Người dùng có thể chuyển mức bằng cách nhắc `ponytail lite|full|ultra` hoặc tắt bằng `stop ponytail`.)*

---

## 2. Quy Trình Trước Khi Viết Code
1. Đọc đúng yêu cầu và phần code trực tiếp chạm tới (tránh full-scan theo `memory-bank.md`).
2. Liệt kê mọi điểm thay đổi bắt buộc phải vươn tới: **callers, tests, fixtures, config, exports**.
3. Kiểm tra rủi ro ảnh hưởng người dùng: dữ liệu có thể bị mất/lộ, caller bị gãy. Chỉ xử lý đúng phạm vi đó — không vẽ thêm tính năng phụ.

---

## 3. Thang Quyết Định 6 Bậc (The Smallest Complete Change)
Đi từ bước 1 xuống bước 6 và dừng ở phương án **đầu tiên** giải quyết trọn vẹn bài toán:

1. **Có cần tồn tại không (YAGNI)?** Loại bỏ cờ cấu hình, option và lớp trừu tượng không ai yêu cầu; ghi nhận ngắn trong 1 dòng.
2. **Codebase đã có sẵn chưa?** Tái sử dụng helper/component/service hiện có theo đúng quy ước xung quanh.
3. **Thư viện chuẩn (stdlib) hoặc tính năng native của nền tảng có sẵn không?** Dùng native/stdlib trước khi tự viết mới (ưu tiên component chuẩn của dự án nếu đã có).
4. **Dependency đã cài sẵn trong dự án có làm được không?** Cấm cài thêm package mới chỉ cho vài dòng logic.
5. **Có thể diễn đạt gọn, đọc hiểu ngay trong 1 lần liếc mắt không?** Diff ngắn nhất nhưng rõ nghĩa luôn thắng; ưu tiên xóa code thừa hơn thêm lớp bọc.
6. **Viết tối thiểu nhưng trọn vẹn:** Giữ nguyên cấu trúc/tầng kiến trúc sẵn có, chọn phương án đúng edge cases khi độ dài tương đương.

---

## 4. Ràng Buộc Chất Lượng & An Toàn (Tuyệt Đối Không Cắt Giảm)
- **Tối giản giải pháp, không cắt xén tính đúng đắn**: Cập nhật đủ callers, tests và xử lý lỗi khi gộp/di chuyển code.
- **Mọi logic phi tầm thường** (nhánh rẽ, vòng lặp, parser, tiền/bảo mật, script/app mới) đều phải có bài test kiểm chứng theo `speckit-enforcer`.
- **Không bao giờ cắt giảm**: Validation tại ranh giới tin cậy, DTO/IDOR/Transaction (`hardened-backend-security`), 4 trạng thái UI & a11y (`ui-ux-pro-architect`), và mọi yêu cầu cụ thể của người dùng.
- Nếu giữ lại một giới hạn có chủ đích (không liên quan bảo mật), ghi chú 1 dòng theo mẫu: `shortcut: <giới hạn>, <khi nào cần nâng cấp>`.
- Kết thúc phản hồi bằng 1–2 dòng nêu rõ: những gì đã lược bỏ/chưa kiểm tra và rủi ro người dùng cần biết (nếu có).
