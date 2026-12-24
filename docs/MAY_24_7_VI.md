# Chuyển hệ thống sang máy bật 24/7

Lý do: máy cá nhân bị tắt khoảng 19 % thời gian trong 05–23/12/2026. Bot thật không được chạy trên máy như vậy.

Trạng thái (24/12/2026): đã thử trên **cùng máy này**, trong thư mục sạch và môi trường Python cài mới, không có `torch`: chu trình đầy đủ, tính tín hiệu mới,
bot paper (`--once`) và bộ chấm đều chạy; tín hiệu của nến thử trùng khít bản gốc. **Chưa thử** trên một máy khác, và chưa thử trên Linux.

## Cần gì

- Windows 10/11 hoặc Windows Server, Python 3.11, Git. Không cần GPU.
- RAM nên có 8 GB trở lên: backend và lúc tạo kế hoạch cần khoảng 3 GB, mỗi bot khoảng 0,1 GB.
- Ổ đĩa trống khoảng 5 GB. Đồng hồ máy đồng bộ tự động. Tắt chế độ ngủ.
- Máy phải truy cập được API công khai của Binance và Bybit (một số nước hoặc nhà cung cấp máy chủ bị chặn: thử bước 5 trước khi trả tiền dài hạn).

## Các bước

Máy cũ:

1. Đóng gói (khoảng 200 MB, 10 giây). Gói **không** chứa `.env`, nhưng chứa cơ sở dữ liệu web (email người dùng): giữ kín, xoá sau khi chuyển xong.

   ```powershell
   .venv\Scripts\python.exe scripts\make_server_bundle.py
   ```

   Kết quả: `artifacts\server_bundle.zip`.

Máy mới:

2. `git clone` kho mã này, giải nén gói đè lên thư mục vừa clone.
3. Cài môi trường (khoảng 2 phút):

   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt -r backend\requirements.txt
   .venv\Scripts\python.exe -m pip install --no-deps -e .
   ```

4. Tự chép tay tệp `.env` (bí mật; không gửi qua chat hay email).
5. Kiểm tra: phải ra đúng G2 **−7,67 % / DD 15,71 %** (trước tối 24/12/2026 là −8,13 % / 15,17 %, khi bảng chấm còn thiếu mô hình chọn cỡ lệnh bắt đáy). Không có `torch` thì hai dòng C2 và K12C không xuất hiện, đó là bình thường. Lệnh này tự tải nến công khai (khoảng 1 phút) nên cũng cho biết máy có bị chặn API không.

   ```powershell
   .venv\Scripts\python.exe scripts\prospective_g2.py --start 2026-10-09 --end 2026-12-23 --no-save
   ```

6. **Tắt hệ thống ở máy cũ trước** (`.\run_backend.ps1 -Stop`, dừng các cửa sổ bot), rồi mới bật ở máy mới. Hai máy không được cùng chạy đường hầm web, và
   tuyệt đối không cùng chạy một bot trên một tài khoản sàn.
7. Bật và tự khởi động lại:

   ```powershell
   .\run_backend.ps1 -Background -NoOpen
   .\scripts\restart_all.ps1 -Only bots
   .\scripts\register_keepalive.ps1 -Register
   ```

   Tác vụ tự khởi động chỉ chạy khi có người đăng nhập Windows: đặt máy tự đăng nhập, hoặc đăng nhập một lần rồi khoá màn hình.
8. Sau nến 4h kế tiếp: `.venv\Scripts\python.exe scripts\daily_status.py` không được có dòng CRITICAL.

## Lưu ý

- Các bot thử nghiệm Kronos và Chronos cần thêm `torch` và mô hình tải riêng; gói này không kèm. Không có chúng thì G2 vẫn chạy bình thường.
- Biểu đồ mô phỏng 5 năm dùng dữ liệu đã tính sẵn trong cơ sở dữ liệu. Muốn dựng lại từ đầu: đóng gói với `--with-replays` (thêm khoảng 1,1 GB).
- Người gác `scripts/deadman.py` phải chạy ở một thiết bị **khác** máy chạy bot (xem `docs/BOT_RUNBOOK_VI.md`).
- Backend cũng thu dữ liệu thanh lý và sổ lệnh trực tiếp. Sàn không cho tải lại dữ liệu này, nên mỗi giờ máy tắt là mất hẳn. Kiểm tra độ phủ: `.venv\Scripts\python.exe scripts\collector_coverage.py`.
- Chạy 24/7 không làm chiến lược tốt hơn. Điều kiện dùng tiền thật vẫn là mốc 13 và 26 tuần trong `docs/SUMMARY_FOR_OWNER_20261224_VI.md`.
