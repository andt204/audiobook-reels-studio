# Audiobook Reels Studio

Ứng dụng React + FastAPI để tạo kịch bản, xử lý video qua Muse và duyệt kết quả trước khi đăng.

## Chạy trên máy

Yêu cầu Python, Node.js, Chromium Playwright và ffprobe. Cài thư viện backend bằng `pip install -r backend/requirements.txt`, sau đó chạy `python -m playwright install chromium`.

Sao chép `.env.example` thành `.env` và điền cấu hình riêng. Cài ffprobe trên PATH hoặc đặt `FFPROBE_PATH` trỏ đến file thực thi. Kho Git không chứa cookie, khóa API, dữ liệu hàng đợi, video hay các công cụ tải về.

Tại thư mục gốc:

```sh
python -m uvicorn backend.app.main_app:app --host 127.0.0.1 --port 8000
```

Trong thư mục `frontend`:

```sh
npm ci
npm run dev
```

Mở http://localhost:5173. Nạp cookie Muse trong phần Kết nối dịch vụ. Mỗi job dùng side chat riêng; giao diện hoặc phiên đăng nhập không hợp lệ sẽ dừng worker.

## Kiểm tra

```sh
python -m pytest -q
```

Chạy `npm run build` trong `frontend` để kiểm tra TypeScript và build giao diện.

Chi tiết worker và những giới hạn chưa nghiệm thu thực tế: [đặc tả](docs/muse_worker_spec.md) và [khảo sát Muse](docs/muse_discovery.md).
