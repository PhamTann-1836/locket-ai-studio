# Locket AI Backend (bản ghép dự án)

## Trạng thái hiện tại

- Đã ghép mã nguồn Python vào đúng package `backend_py/`.
- Đã đặt `render-presets.json` vào `assets/filters/`, đúng đường dẫn mà `composition.py` mặc định đọc.
- Đã đưa 9 ảnh Photobooth PNG được cung cấp vào `assets/filters/`.
- Manifest hiện khai báo 27 preset và 27 ảnh khác nhau: 9 Photobooth + 18 khung đơn. Vì vậy cần chạy `download_missing_assets.ps1` để lấy 18 ảnh còn thiếu từ repository gốc.
- Chưa xác minh được kết nối OpenAI thật vì cần API key của chủ dự án. Không gửi API key cho người khác.

## Yêu cầu

- Python 3.14 (launcher dùng `getpass.getpass(..., echo_char='*')`, tính năng có trong Python 3.14).
- Windows PowerShell.
- Pillow theo `requirements.txt`.
- `cloudflared` chỉ cần khi muốn chạy tunnel HTTPS công khai bằng `Start-With-Tunnel.cmd`.

## Bước 1 — cài thư viện

Mở PowerShell tại thư mục này và chạy:

```powershell
python -m pip install -r requirements.txt
```

## Bước 2 — lấy đủ ảnh preset

Chạy PowerShell tại thư mục gốc dự án:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\download_missing_assets.ps1
```

Script đọc danh sách asset trực tiếp từ `assets/filters/render-presets.json`, giữ nguyên tên ảnh và chỉ tải ảnh còn thiếu. Cần có kết nối Internet tới raw.githubusercontent.com.

## Bước 3 — chạy backend

Chạy `Start-Local.cmd` để khởi chạy máy chủ cục bộ. Launcher sẽ hỏi OpenAI API key và tạo backend token nếu chưa có.

Để tạo HTTPS tunnel cho thiết bị iPhone/Shadowrocket, cài `cloudflared` rồi chạy `Start-With-Tunnel.cmd`. Giữ cửa sổ terminal mở trong suốt thời gian sử dụng. Quick Tunnel là URL tạm thời, có thể thay đổi sau mỗi lần chạy.

## API được khai báo trong mã nguồn

- `GET /health`
- `POST /v1/images/edit`
- `POST /v1/images/compose`
- `GET /images/<generated-file>`

Các request POST dùng `Authorization: Bearer <BACKEND_ACCESS_TOKEN>` và JSON body. Chi tiết payload cần đối chiếu với module client/Shadowrocket trước khi tích hợp thật.

## Lưu ý quan trọng

- `launcher.py` trong ZIP tài nguyên ban đầu là file kiểm thử, không phải launcher thật. Launcher thật là `run_backend.py` bạn gửi riêng.
- `test_*.py` là bộ kiểm thử, không phải mã nguồn chạy server.
- Chưa chạy thử API OpenAI thật; chỉ có thể xác nhận cú pháp, đường dẫn và ghép ảnh cục bộ sau khi đủ assets.
- Không đưa `.env`, API key hoặc backend token lên GitHub công khai.

## Kiểm tra tài nguyên sau khi tải

```powershell
python verify_project.py
```

Lệnh này kiểm tra đủ 27 ảnh, đọc từng preset và thử ghép ảnh cục bộ bằng ảnh thử. Không gọi OpenAI và không cần API key.
