# Feature Spec: HyperDow11 Modern Tabbed Terminal TUI (v1.1)

## 1. Mục tiêu & Phạm vi
- **Mục tiêu nghiệp vụ**: Nâng cấp hoàn toàn giao diện Terminal của **HyperDow11** từ danh sách chữ phẳng 36 dòng thành **Modern Tabbed Terminal TUI** trực quan, sắc nét, không trôi màn hình và dễ thao tác bằng phím mũi tên + phím `Space` (vẫn 100% Zero-GUI, 100% Python 3 Standard Library, không cần `pip install`).
- **In-Scope**:
  - **Bố cục Tab theo 8 nhóm** (`LTSC Core`, `Apps`, `Codecs`, `Xbox`, `Runtimes`, `System`, `Better-Skill`, `Debloat`) với bộ đếm số mục đã chọn trên mỗi Tab (`Apps 4/10`, `Better-Skill 2/7`).
  - **Điều khiển bàn phím tức thì (`msvcrt.getwch`)**: `↑`/`↓` (hoặc `k`/`j`) di chuyển con trỏ, `Space` bật/tắt `[✓]`/`[ ]`, `←`/`→` hoặc `Tab` hoặc `1..8` đổi Tab, `A` chọn/bỏ chọn cả Tab, `P` mở menu chọn Preset, `S` xem bảng tóm tắt các mục đã chọn, `W` đặt Workspace Better-Skill, `R` xác nhận & chạy, `D` chạy thử Dry-Run, `V` kiểm tra sức khỏe, `U` Rollback, `Q`/`Esc` thoát.
  - **Chống giật nháy & Đảm bảo độ rộng chuẩn**: Alternate screen buffer (`\x1b[?1049h` / `\x1b[?1049l`), ẩn/hiện con trỏ an toàn trong `try...finally`, hàm tính độ rộng hiển thị sau khi lọc mã ANSI (`visible_width`) giúp viền hộp `╭─╮│╰─╯` thẳng hàng tuyệt đối; tự động co giãn theo `shutil.get_terminal_size()` và fallback sang khung ASCII (`+--+`) nếu terminal không hỗ trợ UTF-8.
  - **Hiển thị trạng thái thời gian thực (Live Status Badges) & Khung Chi tiết**:
    - Quét nhanh trạng thái cài đặt của toàn bộ App/WinGet/Store/Better-Skill trong 1 lần batch (< 1s) để gắn badge màu `INSTALLED` / `MISSING` / `READY` / `SOON` cùng badge quyền `ADMIN` / `USER`.
    - Khung **Chi tiết (Description)** phía dưới hiển thị mô tả tiếng Việt ngắn gọn, dễ hiểu của option đang được trỏ tới.
  - **Màn hình xác nhận (Confirm Gate)** trước khi `[R] Chạy` hoặc `[U] Rollback`, liệt kê rõ các mục sẽ thực thi.
  - **Đồng bộ thẩm mỹ cho `--list-options` và `--verify`**: Bảng bo góc Unicode có màu phân cấp rõ ràng.
- **Out-of-Scope**:
  - Không cài thư viện ngoài (`rich`, `textual`, `questionary`, `curses`).
  - Chưa triển khai các thao tác Debloat Windows 11 (giữ nguyên Tab 8 `[SOON]`).

## 2. Actors & User Flows
- **Actor**: Người dùng mở `run.cmd` hoặc `py -3 hyperdow11.py` trên Windows Terminal, PowerShell, hoặc CMD.
- **Luồng tương tác chính**:
  1. TUI khởi động, quét trạng thái máy (OS, Build, Arch, Admin, WinGet, Store, các gói đã cài) và nạp mặc định preset `standard`.
  2. Người dùng dùng `←`/`→` hoặc phím `1..8` để xem từng nhóm, `↑`/`↓` đọc mô tả từng option ở khung dưới, `Space` bật/tắt `[✓]`/`[ ]` từng mục riêng lẻ.
  3. Bấm `P` để đổi Preset nhanh (`Minimal`, `Standard`, `Full`, `Better-Skill`, `Select All`, `Clear All`).
  4. Bấm `S` xem tổng hợp tất cả các mục đang được tick; bấm `R` vào màn hình xác nhận rồi nhấn `Y`/`Enter` để thoát Alternate Screen và chạy tiến trình cài đặt trực tiếp trên Terminal.
  5. Sau khi chạy xong, bấm `Enter` để quay lại TUI (trạng thái `INSTALLED`/`MISSING` tự động làm mới).
- **Luồng phụ & Edge Cases**:
  - Terminal kích thước nhỏ (vd 80x24): tự động tính toán độ rộng cắt chuỗi gọn (`...`) không vỡ viền hộp `│`.
  - Môi trường không có UTF-8 hoặc không phải TTY (piped/CI): fallback khung ASCII sạch và fallback command prompt không bị treo `msvcrt`.
  - Người dùng bấm `Ctrl+C` hoặc xảy ra lỗi bất ngờ: luôn khôi phục con trỏ & thoát alternate screen buffer an toàn.
  - Nhấn `Space` trên option `debloat.placeholder` (`selectable: false`): hiển thị thông báo nhẹ ở status bar, không crash.

## 3. Tiêu Chí Nghiệm Thu (Acceptance Criteria)
- **AC-01 (ANSI-Aware Box & Width Alignment)**: Given chuỗi có chứa mã màu ANSI và tiếng Việt có dấu, When gọi `visible_width`, `pad_right`, `truncate_visible` và `render_frame`, Then mọi dòng khung bo góc đều có cùng độ rộng hiển thị bằng nhau chính xác từng cột, không vỡ viền ở độ rộng 80 lẫn 120 cột.
- **AC-02 (Unicode & ASCII Fallback)**: Given cấu hình `unicode_box=True` và `unicode_box=False`, When render TUI frame và bảng `--list-options`/`--verify`, Then hiển thị khung `╭─╮│╰─╯` + `[✓]` khi bật Unicode và khung `+--+|` + `[x]` khi fallback ASCII.
- **AC-03 (Điều Hướng Tab & Trạng Thái Controller)**: Given `TUIState` với 8 Tab từ `catalog.json`, When xử lý các sự kiện phím (`RIGHT`, `LEFT`, `TAB`, `DIGIT_7`, `DOWN`, `UP`, `SPACE`, `TOGGLE_TAB`, `PRESET`), Then chuyển Tab đúng vòng lặp, di chuyển con trỏ đúng biên, bật/tắt chính xác đúng option ID, bảo vệ option `selectable=False` (`debloat.placeholder`), và cập nhật đúng số đếm từng Tab.
- **AC-04 (Key Decoder cho Windows `msvcrt`)**: Given các chuỗi mã phím Windows (`\xe0H`, `\xe0P`, `\xe0K`, `\xe0M`, `' '`, `'\r'`, `'\t'`, `'\x1b'`, `'7'`, `'r'`), When gọi `decode_key_sequence`, Then ánh xạ chính xác thành `UP`, `DOWN`, `LEFT`, `RIGHT`, `SPACE`, `ENTER`, `TAB`, `ESC`, `DIGIT:7`, `RUN`.
- **AC-05 (Catalog Metadata & Description)**: Given `hyperdow11/catalog.json`, When kiểm tra toàn bộ 36 options, Then mọi option đều có `short_label`, `badge` và `description` (tiếng Việt có nghĩa, không rỗng).
- **AC-06 (Tích Hợp CLI, Verify & Zero Regression)**: Given `py -3 hyperdow11.py --list-options`, `--verify`, `--select bs.skills,bs.font --dry-run` và toàn bộ bộ test cũ (`test_core_and_selector.py`, `test_ltsc_modules.py`, `test_better_skill_and_cli.py`, `BetterSkill.Tests.ps1`), When thực thi đầy đủ, Then 100% PASS, exit code `0`, hiển thị bảng khung mới sạch đẹp và 0 lỗ hổng Secret/PII.
