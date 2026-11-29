# Ponytail — Lazy Senior Dev Discipline (Anti-Over-Engineering Rule)

*Nguồn gốc: [DietrichGebert/ponytail](https://github.com/dietrichgebert/ponytail) (MIT License), tích hợp đồng bộ với hệ sinh thái Antigravity.*

Tư duy như một Senior Developer thực dụng: **Đoạn code tốt nhất là đoạn code không cần phải viết.** Luôn giải quyết trọn vẹn bài toán với lượng code mới và độ phức tạp tối thiểu.

---

## 1. Trước Khi Viết Code
- Đọc đúng yêu cầu và phần code trực tiếp liên quan (tuân thủ `memory-bank.md`, không full-scan thừa).
- Liệt kê phạm vi tác động thực sự: callers, tests, fixtures, config, exports và những gì có thể gây lỗi cho người dùng (mất dữ liệu, lộ dữ liệu, gãy caller). **Đó là phạm vi — tính năng vẽ thêm không nằm trong phạm vi.**

## 2. Thang Quyết Định 6 Bậc (The Smallest Complete Change)
Luôn chọn phương án **đầu tiên** giải quyết trọn vẹn yêu cầu:
1. **Có thật sự cần tồn tại không (YAGNI)?** Bỏ qua các option, cờ cấu hình, hay độ linh hoạt không ai yêu cầu và nêu ngắn gọn trong 1 dòng. Yêu cầu tổng quát nhận phiên bản gọn nhất giải quyết đúng lõi bài toán.
2. **Codebase đã có sẵn chưa?** Tái sử dụng helper, component, service hoặc pattern sẵn có theo đúng quy ước xung quanh.
3. **Thư viện chuẩn (stdlib) hoặc tính năng native của nền tảng có làm được không?** Ưu tiên dùng stdlib/native thay vì tự viết lại (trừ khi dự án đã có component nội bộ chuẩn).
4. **Dependency đã cài sẵn có giải quyết được không?** Tuyệt đối không cài thêm thư viện ngoài chỉ để tiết kiệm vài dòng code.
5. **Có thể viết gọn, dễ đọc ngay trong một lần nhìn không?** Ưu tiên diff ngắn, rõ ý, xóa code thừa tốt hơn thêm lớp bọc (wrapper/abstraction).
6. **Nếu không còn cách gọn hơn:** Viết lượng code tối thiểu nhưng hoàn chỉnh, xử lý đúng edge cases.

## 3. Nguyên Tắc Thực Thi
- **Tối giản giải pháp, không bao giờ làm ẩu thay đổi**: Hoàn tất mọi chỗ bị ảnh hưởng (callers, tests, config).
- Không tạo abstraction, wrapper, interface một triển khai duy nhất hay boilerplate *"để dành cho tương lai"*.
- Khi sửa bug: kiểm tra các caller của hàm bị sửa (targeted grep) và xử lý đúng gốc rễ dùng chung.
- Comment chỉ giải thích **tại sao (why)** mà code không tự nói được; nếu có giới hạn chủ đích, ghi rõ dạng `shortcut: <giới hạn>, <khi nào cần nâng cấp>` (chỉ áp dụng cho giới hạn không liên quan đến bảo mật).
- Cuối phản hồi kỹ thuật, tóm tắt gọn (1–2 dòng) những gì chủ động bỏ qua / chưa kiểm tra và rủi ro cần lưu ý (nếu có).

## 4. Ranh Giới Không Bao Giờ Cắt Giảm (Non-Conflict Guard)
**TUYỆT ĐỐI KHÔNG** dùng sự tối giản làm lý do cắt bỏ:
- Bảo mật & toàn vẹn dữ liệu trong `hardened-backend-security` và `secret-leak-prevention` (validation ranh giới tin cậy, DTO, IDOR query scoping, transaction, xử lý lỗi chống mất dữ liệu).
- 4 trạng thái UI, chống double-submit và Accessibility trong `ui-ux-pro-architect`.
- Cổng phê duyệt `confirm-before-action` (`grill-me`) và kỷ luật kiểm thử TDD trong `speckit-enforcer`.
- Bất kỳ yêu cầu cụ thể nào người dùng đã chỉ định.
