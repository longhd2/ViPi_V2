# 🚀 ViPi V2 - Hướng dẫn vận hành Server

## Kiểm tra phiên bản

```bash
clear
cd $HOME/ViPi_V2
cat VERSION
git log -1 --oneline
git describe --tags --always
```

## Kiểm tra Server

```bash
clear
ps aux | grep '[p]ython.*Server/main.py'
```

## Kiểm tra các cổng

```bash
clear
ss -lntup | grep -E ':3000|:3001|:3002|:8088|:8090|:8100'
```

## Chạy Server thủ công

```bash
clear
cd $HOME/ViPi_V2
$HOME/.env/bin/python -m Server.main
```

Nếu Supervisor đang quản lý ViPi, không chạy thêm Server thứ hai.

## Test Understanding/Home Assistant bằng văn bản

```bash
clear
cd $HOME/ViPi_V2
$HOME/.env/bin/python Server/tools/test_voice.py
```

## Tìm nhạc YouTube qua Groq

Server dùng Browser Search của Groq để tìm video theo tên bài, ca sĩ và phiên bản trong câu lệnh phát nhạc hiện có. Phần truy vấn tìm nhạc được gửi dưới dạng văn bản. `yt-dlp` tiếp tục tải audio và tìm kiếm dự phòng khi Groq chưa được cấu hình, hết 5 giây hoặc không trả về liên kết YouTube hợp lệ.

Tiến trình Server nhận khóa qua biến môi trường `GROQ_API_KEY`. Hoặc thêm mục sau vào `Server/config/secrets.yaml` cục bộ, bên cạnh các mục đang dùng.

```yaml
groq:
  api_key: "THAY_BANG_KHOA_GROQ"
```

Ví dụ trên loa, nói “Mở bài hát Nơi Này Có Anh bản live của Sơn Tùng”.

## Web Admin

```text
http://192.168.1.222:8090
```

## Kiểm tra Git

```bash
clear
cd $HOME/ViPi_V2
git status --short --branch
git log --oneline --decorate -10
git tag --sort=-version:refname
```

## Lưu ý

- Không sửa V1 tại `$HOME/ViPi`.
- V2 nằm tại `$HOME/ViPi_V2`.
- Không đóng TCP 3001.
- Không đưa secret lên GitHub.
- Hướng dẫn firmware ESP32 xem `Hardware/ESP32_GUIDE.md`.
