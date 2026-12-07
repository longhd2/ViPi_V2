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

## Hỏi đáp qua Groq

Thêm mục sau vào tệp cục bộ `Server/config/secrets.yaml` và giữ nguyên các mục đang dùng.

```yaml
groq:
  api_key: "THAY_BANG_KHOA_GROQ"
```

Giữ tệp ngoài Git, đặt quyền `chmod 600 Server/config/secrets.yaml` và khởi động lại tiến trình ViPi nếu vừa thay đổi biến môi trường. Có thể cấp khóa bằng biến môi trường `GROQ_API_KEY` cho tiến trình Server. Biến này được ưu tiên hơn tệp. Mặc định dùng `openai/gpt-oss-20b`. Đặt `GROQ_MODEL` trong môi trường Server để chọn model khác.

Trên loa, nói “Hỏi AI, vì sao trời mưa?” hoặc “Hỏi Groq, giải thích hiệu ứng nhà kính”. ViPi gửi phần văn bản sau cụm gọi tới Groq, rồi đọc câu trả lời qua TTS. Lệnh Skill thông thường tiếp tục đi qua Understanding Engine. Tính năng hỏi đáp cần kết nối Internet và khóa hợp lệ.

Kiểm tra trên máy chủ:

```bash
$HOME/.env/bin/python Server/tools/test_voice.py "Hỏi AI, vì sao trời mưa?"
```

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
