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

## Tra cứu qua Groq

Khi câu nói không khớp Skill nào, ViPi có thể gửi văn bản nhận dạng cho Groq Browser Search và đọc câu trả lời bằng TTS. Có thể hỏi tự nhiên, ví dụ “Vì sao bầu trời có màu xanh?”. Các câu đã khớp Skill tiếp tục chạy theo luồng hiện tại.

Cấp `GROQ_API_KEY` trong môi trường của tiến trình Server hoặc thêm mục dưới đây vào `Server/config/secrets.yaml` cục bộ. Giữ các mục cấu hình khác đang dùng.

```yaml
groq:
  api_key: "THAY_BANG_KHOA_GROQ"
```

Nếu chưa có khóa, Groq lỗi hoặc quá 5 giây, ViPi dùng câu trả lời mặc định. Thử qua console bằng `$HOME/.env/bin/python Server/tools/test_voice.py "Vì sao bầu trời có màu xanh?"`.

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
