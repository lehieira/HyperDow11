---
name: ponytail-review
description: "Kiểm định chất lượng & săn lùng over-engineering cho diff/commit/PR/file (nguồn DietrichGebert/ponytail, MIT): đọc cả callers & luồng dữ liệu liên quan, soi theo 6 trục (Bug, Risk, Scale, Missing test, Speed, Lean/bloat) và xuất báo cáo có đánh số kèm số dòng có thể rút gọn. Dùng khi người dùng hỏi 'ponytail review', 'code có over-engineer không', 'soi bloat/code thừa'. Chỉ báo cáo phát hiện, không tự sửa code; không thay thế 3 chốt deploy Vercel của vercel-prelaunch-checklist."
---

# Skill: Ponytail Review — Lean & Quality Audit

*Nguồn gốc: [DietrichGebert/ponytail](https://github.com/dietrichgebert/ponytail) (MIT License).*

Đánh giá thay đổi như một Senior Developer trực on-call khi hệ thống gặp sự cố. Thứ tự ưu tiên: **Đúng -> An toàn -> Chịu tải thật -> Có test -> Nhanh -> Gọn (Lean)**. Chỉ lập báo cáo phát hiện, **không tự ý sửa code**.

---

## 1. Hiểu Toàn Cảnh Trước Khi Chấm
1. Xác định phạm vi người dùng chỉ định (staged/uncommitted diff, commit gần nhất, PR hoặc file cụ thể).
2. Đọc diff **và** các phần kết nối trực tiếp: callers của hàm bị đổi, hàm nó gọi, test và tài liệu cấu hình liên quan.
3. Lần theo luồng dữ liệu thật (input -> lưu trữ -> output); khi đổi signature/return/hành vi, kiểm tra toàn bộ caller.
4. Xác định mức tải kỳ vọng (script cá nhân vs nhiều người dùng/tiến trình đồng thời) và ghi rõ giả định tải trong báo cáo.

---

## 2. 6 Trục Kiểm Tra Bắt Buộc
1. **Bug**: Sai kết quả, crash, sót edge case (rỗng, 0, phần tử cuối, làm tròn, múi giờ), làm gãy caller hoặc chỉ vá 1 chỗ mà bỏ sót hàm dùng chung.
2. **Risk**: Lỗ hổng bảo mật (injection, secret, thiếu validate/IDOR), nguy cơ mất dữ liệu (nuốt lỗi, ghi sai thứ tự, thiếu transaction).
3. **Scale**: Chạy ổn 1 user nhưng gãy khi đồng thời: race condition check-then-write, N+1 query, danh sách phình vô hạn, $O(n^2)$ trên input lớn.
4. **Missing test**: Logic rủi ro (nhánh rẽ, parser, tài chính, bảo mật, ghi dữ liệu, bugfix) thiếu test chứng minh thất bại khi gãy.
5. **Speed**: Nút cổ chai rõ rệt hoặc tính toán lặp thừa trong hot loop.
6. **Lean (Chống phình & Over-engineering)**:
   - `delete`: dead code, option không ai dùng, tính năng vẽ sẵn không yêu cầu.
   - `reuse`: codebase đã có sẵn helper tương đương (nêu rõ đường dẫn).
   - `stdlib / native`: thư viện chuẩn/nền tảng đã làm được; cài dependency mới chỉ cho vài dòng.
   - `yagni`: interface/abstraction chỉ có 1 implementation, config không ai chỉnh.
   - `merge` / `split`: gộp bản sao gần giống; chỉ tách hàm khi đang ôm nhiều việc độc lập (không tách máy móc theo số dòng).

---

## 3. Kỷ Luật Xác Minh Phát Hiện
- Mọi phát hiện phải có **tình huống cụ thể** (*input/trạng thái X -> lỗi/tác hại Y*). Không báo cáo cảm tính hay gu style.
- Đọc lại chính xác file & dòng để xác nhận caller tồn tại và code thật sự thừa.
- Ghi chú `shortcut:` đã nêu rõ giới hạn không bị tính là lỗi, trừ khi tải thực tế đã vượt ngưỡng đó.
- Ưu tiên đề xuất cách sửa nhỏ nhất — ưu tiên xóa code thừa thay vì thêm tầng mới.

---

## 4. Cấu Trúc Báo Cáo Đầu Ra
1. **Thay đổi này làm gì (`What this change does`)**: 2–3 câu ngắn gọn, dễ hiểu.
2. **Danh sách phát hiện đánh số liên tục** (1, 2, 3...) theo 3 nhóm *(bỏ qua nhóm rỗng)*:
   - **Must fix**: Bug, bảo mật, mất dữ liệu, gãy ở mức tải kỳ vọng.
   - **Should fix**: Logic rủi ro chưa có test, chậm rõ rệt, trùng lặp, hàm trộn nhiều việc, code thừa/over-engineered.
   - **Nice to have**: Tối ưu nhỏ, viết gọn hơn.
   - Mỗi mục bắt buộc đủ 4 ý ngắn: **Đây là gì** -> **Vấn đề** (`file:Lxx-Lyy`) -> **Cách sửa gọn nhất** -> **Hậu quả nếu bỏ qua**.
3. **Kết luận cuối**:
   - `Verdict: Ship.` hoặc `Verdict: Sửa mục 1 và 3 trước.`
   - `Lean: Có thể rút gọn ~<N> dòng.` *(nếu có phát hiện Lean)*.
   - `Not checked:` 1 dòng nêu rõ phần quan trọng chưa thể kiểm tra (nếu có).
