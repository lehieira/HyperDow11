# Feature Spec: HyperDow11 Fluent Desktop UI (`PySide6-Fluent-Widgets`, phong cách `pyBlackPearl`)

## 1. Mục tiêu & Phạm vi
- **Mục tiêu nghiệp vụ**: Xây dựng ứng dụng Desktop hiện đại chuẩn **Windows 11 WinUI 3 / Fluent Design** cho **HyperDow11** bằng **Python + `PySide6-Fluent-Widgets`** (cùng kiến trúc trực quan với `cheesyserg/pyBlackPearl`: `FluentWindow`, Sidebar điều hướng trái, `SmoothScrollArea`, `CardWidget`/`SimpleCardWidget`, `SwitchButton`, `InfoBar`, `MessageBox`, tự động đồng bộ Dark/Light Theme + màu Accent Windows), kết nối trực tiếp lõi `hyperdow11` sẵn có và giữ song song chế độ Terminal CLI/TUI.
- **In-Scope**:
  - `requirements.txt` (`PySide6-Fluent-Widgets`, `pyinstaller` tùy chọn build `.exe`).
  - `app.py` — Điểm vào ứng dụng Desktop **HyperDow11 Fluent UI** (tự động set Windows AppUserModelID, `Theme.AUTO` đồng bộ Windows Dark/Light + `getSystemAccentColor()`, tự dò resource path kể cả khi đóng gói PyInstaller `sys._MEIPASS`).
  - **6 Trang điều hướng chuẩn `FluentWindow` Sidebar**:
    1. **Dashboard & LTSC Core** (`FluentIcon.HOME`): Thẻ `System Overview` (OS/Build/Arch, Admin/User, WinGet, MS Store, Better-Skill + nút Refresh xoay/sync), thẻ **Quick Preset** (`ComboBox`: Minimal / Standard / Full / Better-Skill + Chọn tất cả / Bỏ chọn tất cả), và 4 thẻ công tắc lõi LTSC (`Preflight`, `WinGet`, `MS Store 2-Tier`, `StorePurchase + XboxID`).
    2. **Win 11 Apps & Codecs** (`FluentIcon.APPLICATION`): Thanh tìm kiếm `SearchLineEdit`, nút bật/tắt cả nhóm, 10 thẻ ứng dụng Win 11 mặc định + 7 thẻ Media Codecs, kèm **Empty State Card** có nút CTA "Xóa bộ lọc" khi tìm kiếm không có kết quả.
    3. **Gaming, Runtimes & System** (`FluentIcon.GAME`): Thẻ công tắc cho Xbox/Gaming (3), Runtimes (2) và System UX / WSL2 (2).
    4. **Better-Skill (Modular)** (`FluentIcon.COMMAND_PROMPT`): Thẻ chọn thư mục **Project Workspace** (`LineEdit` + `QFileDialog.getExistingDirectory`) + 7 thẻ công tắc bật/tắt độc lập từng thành phần Better-Skill.
    5. **Debloat (Coming Soon)** (`FluentIcon.BROOM`): Thẻ giới thiệu khung Debloat an toàn có Rollback chờ bước thiết kế tiếp theo.
    6. **Console & Verify** (`FluentIcon.DEVELOPER_TOOLS`): Khu vực bảng kết quả **Verify System Health** (thẻ trạng thái PASS/WARN/FAIL + nút Chạy kiểm tra), nút **Rollback Backup** (xác nhận 2 bước `MessageBox`), và khung Console stream nhật ký thực thi thời gian thực + nút Xóa log / Mở file log.
    7. **Settings** (`NavigationItemPosition.BOTTOM`, `FluentIcon.SETTING`): Đổi nhanh Theme (**Theo hệ thống / Tối / Sáng**), nút áp dụng lại màu Accent Windows và thông tin dự án.
  - **Thanh Action Bar cố định ở đáy cửa sổ**: Hiển thị thời gian thực `Đã chọn: X / 35 mục` + badge cảnh báo Admin nếu có mục cần quyền Admin + `IndeterminateProgressBar` khi đang chạy + nút `Dry-Run (Xem trước)` + nút chính `Cài đặt ngay` (`PrimaryPushButton`).
  - **Tuân thủ 100% `ui-ux-pro-architect`**:
    - Đủ 4 trạng thái UI: **Loading** (Skeleton/Progress bar không khóa UI khi quét trạng thái máy), **Empty** (EmptyStateCard + CTA "Xóa bộ lọc"), **Error** (`InfoBar.error` + thẻ lỗi có nút **Thử lại**), **Data** (thẻ đầy đủ badge `Đã cài`/`Chưa cài`/`Sẵn sàng`/`Sắp ra mắt`, `ADMIN`/`USER`, mô tả tiếng Việt + tooltip).
    - **Chống Double-Submit**: Tự động khóa nút `Cài đặt ngay`, `Dry-Run`, `Verify`, `Rollback`, `Preset` trong khi `QThread` worker đang thực thi; hiện `MessageBox` xác nhận 2 bước cho **Cài đặt** và **Rollback**; phản hồi tức thì qua `InfoBar`.
    - **Spacing & Typography**: Lưới 4px/8px (`margins=20/16`, `spacing=8/12/16`), tương phản chuẩn WCAG AA trên cả Dark & Light theme, hỗ trợ bàn phím (`Tab`, `Space`, `Enter`, `Esc`).
  - **Launchers & Packaging**: `run_gui.cmd` (mở app Desktop, tự nâng quyền Admin nếu muốn), `setup_gui.cmd` (cài `PySide6-Fluent-Widgets`), `build.bat` + `build.spec` (đóng gói `HyperDow11.exe` bằng PyInstaller giống `pyBlackPearl`).
- **Out-of-Scope**:
  - Không thay đổi/phá vỡ lõi cài đặt `hyperdow11/modules/*` hay giao diện Terminal `hyperdow11.py`.
  - Chưa thêm logic xóa bloatware Windows 11.

## 2. Tiêu Chí Nghiệm Thu (Acceptance Criteria)
- **AC-01 (Khởi tạo `FluentWindow` & Navigation Sidebar)**: Given `HyperDow11Window` chạy ở chế độ headless `QT_QPA_PLATFORM=offscreen`, When khởi tạo với `catalog.json`, Then cửa sổ tạo đủ 7 trang điều hướng (`dashboard`, `apps`, `gaming_system`, `better_skill`, `debloat`, `console`, `settings`), đồng bộ đúng toàn bộ 35 công tắc option từ `OptionSelector`.
- **AC-02 (Đồng bộ 2 chiều Preset & Option Switch)**: Given người dùng chọn Preset `better_skill` hoặc bật/tắt công tắc lẻ `bs.skills` / `app.photos`, When trạng thái thay đổi, Then `OptionSelector.selected_ids()`, trạng thái từng `OptionToggleCard` và bộ đếm trên Action Bar khớp 100% nhau.
- **AC-03 (Đủ 4 Trạng Thái UI: Loading / Empty / Error / Data)**: Given trang `OptionListPage` và `DashboardPage`, When:
  - đang nạp trạng thái (`set_loading(True)`) -> hiện thanh tiến độ / trạng thái loading không khóa cửa sổ;
  - gõ từ khóa không khớp (`"khong-ton-tai-xyz"`) -> hiện `EmptyStateCard` kèm nút CTA xóa bộ lọc và khi nhấn CTA thì khôi phục lại toàn bộ danh sách;
  - xảy ra lỗi probe (`show_error(...)`) -> hiện vùng lỗi thân thiện kèm nút **Thử lại (Retry)**;
  - nhận dữ liệu trạng thái (`apply_probe_results(...)`) -> cập nhật đúng badge `Đã cài`/`Chưa cài`/`Sẵn sàng` lên từng thẻ.
- **AC-04 (Chống Double-Submit & Xác nhận 2 bước)**: Given tác vụ đang chạy (`set_busy(True)`), When kiểm tra các nút hành động (`Cài đặt ngay`, `Dry-Run`, `Rollback`, `Preset`), Then tất cả bị disable kèm trạng thái đang xử lý; khi hoàn tất (`set_busy(False)`) được mở lại sạch sẽ.
- **AC-05 (Stream Log Không Đóng Băng UI)**: Given `ToolLogger` phát sự kiện log từ luồng nền (`QThread` / callback), When đẩy vào `ConsoleVerifyPage`, Then log hiển thị đúng thứ tự có màu phân cấp theo level (`OK`, `WARN`, `ERROR`, `DRYRUN`, `STEP`).
- **AC-06 (Launchers, Packaging & Zero Regression)**: Given toàn bộ bài test cũ (`test_core_and_selector.py`, `test_ltsc_modules.py`, `test_better_skill_and_cli.py`, `test_tui.py`, `BetterSkill.Tests.ps1`) + `test_gui_headless.py` + `run_gui.cmd` + `build.spec`, When chạy toàn bộ test suite & quét Secret/PII, Then 100% PASS và 0 rò rỉ Secret/PII.
