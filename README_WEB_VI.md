# Locket AI Studio — website

## Tính năng
- Website có đăng nhập bằng một mật khẩu dùng chung (`SITE_PASSWORD`).
- AI Photo Editor nhận ảnh tải lên trực tiếp (PNG/JPEG/WebP) và gửi xử lý bằng OpenAI.
- Photobooth nhận 1 hoặc 4 ảnh tải lên trực tiếp, ghép bằng preset cục bộ.
- Ảnh kết quả có liên kết ngẫu nhiên và tự hết hạn theo `IMAGE_TTL_SECONDS` (mặc định 15 phút).

## Triển khai Render
1. Đưa toàn bộ thư mục dự án lên một GitHub repository riêng tư.
2. Render → New → Blueprint → chọn repository có `render.yaml`.
3. Khi Render yêu cầu, nhập `SITE_PASSWORD` (mật khẩu riêng để truy cập website) và `OPENAI_API_KEY` (API key OpenAI của bạn). Không đưa hai giá trị này vào GitHub.
4. `FLASK_SECRET_KEY` được Render tạo tự động theo Blueprint.
5. Deploy. Mở URL Render, đăng nhập bằng `SITE_PASSWORD`.

## Chạy thử trên máy
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set SITE_PASSWORD=change-this-password
set OPENAI_API_KEY=your-key
set FLASK_SECRET_KEY=long-random-secret
set COOKIE_SECURE=false
python webapp.py
```
Mở http://127.0.0.1:10000

## Giới hạn và lưu ý
- Đây là bản đầu tiên; chỉ những preset Photobooth có ảnh PNG hiện diện mới được hiển thị.
- Manifest ban đầu có 27 preset nhưng gói gốc chỉ có 9 asset; 18 ảnh preset đơn còn thiếu. Website không giả vờ hiển thị các preset thiếu.
- Backend dùng model được cấu hình `OPENAI_IMAGE_MODEL`; nếu nhà cung cấp không chấp nhận model hoặc API key/billing, AI Edit sẽ báo lỗi. Cần xác nhận model đang được tài khoản OpenAI hỗ trợ.
- Hệ thống có mật khẩu dùng chung, chưa có tài khoản riêng, phân quyền, CAPTCHA hoặc thanh toán. Không chia sẻ URL/mật khẩu công khai rộng rãi.
- Render filesystem mặc định là tạm thời; ảnh đầu ra có thể mất khi dịch vụ khởi động lại. Ảnh kết quả được đặt TTL 15 phút.
- Dịch vụ AI phát sinh chi phí API theo tài khoản của bạn. Giới hạn hiện tại là tối đa 5 yêu cầu/phút cho mỗi IP tiến tới lớp ứng dụng; vẫn cần theo dõi usage và đặt budget/alerts ở nhà cung cấp.
- Không dùng ảnh nhạy cảm hoặc ảnh của người khác khi chưa được phép.
