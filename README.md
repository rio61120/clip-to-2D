# clip-to-2D

Skill cho Claude Code (và các agent đọc được `SKILL.md`): đưa vào một clip ngắn, nhận lại video hoạt hình 2D. Mỗi người trong clip thành một nhân vật vẽ tay (Tèo, Béo Ú, Mi Lém, Bà Tám, Ông Cộc), giữ nguyên nhịp cắt cảnh, cử chỉ, nét mặt và **tiếng của clip gốc**.

Đầu ra: MP4 720×1280, 30 fps. Dò chuyển động và dựng video chạy ngay trên máy bạn, không cần API key riêng cho skill. Agent có xem một số khung hình của clip để vẽ bối cảnh và nhận người.

## Cần có sẵn

- Mac chip Apple (M1 trở lên). Linux có hỗ trợ nhưng chưa thử. Windows phải dùng WSL, cũng chưa thử. Mac Intel không chạy được.
- Python 3.11–3.14, Node.js 22.19+, FFmpeg, Google Chrome.
- Khoảng 500 MB trống.

Trên Mac có [Homebrew](https://brew.sh):

```bash
brew install python@3.13 node ffmpeg
brew install --cask google-chrome
```

## Cài

Đứng trong thư mục dự án của bạn:

```bash
git clone https://github.com/rio61120/clip-to-2D .claude/skills/clip-to-2d
bash .claude/skills/clip-to-2d/install.sh
```

Lệnh cài kiểm tra máy trước. Thiếu gì nó báo ngay kèm lệnh cài, chưa tải gì cả. Thấy `[PASS] doctor` và `Ready` là xong.

Muốn dùng ở mọi dự án thì clone vào `~/.claude/skills/clip-to-2d`; khi đó video nằm trong `~/.outputs/clip2d/`.

## Dùng

Mở Claude Code trong dự án rồi nói:

> Biến clip này thành hoạt hình: https://www.tiktok.com/...

Hoặc đưa đường dẫn một file video. Agent sẽ:

1. Tải clip, tách cảnh, dò chuyển động.
2. Cho bạn xem ai thành nhân vật nào. **Bạn duyệt rồi nó mới làm tiếp.**
3. Vẽ lại bối cảnh, dựng hoạt hình, gắn tiếng của clip gốc khớp với hình.
4. Đưa video so sánh cạnh clip gốc để bạn xem.
5. Xuất vào `.outputs/clip2d/<mã job>/`.

Vài câu hay dùng:

- "Đổi người bên trái thành Bà Tám."
- "Cho ông Cộc đứng yên, chỉ lẩm bẩm."
- "Bỏ tiếng clip gốc đi."
- "Thêm hiệu ứng âm thanh vui vào mấy chỗ gật đầu."
- "Mở lại video hôm qua, cho nhân vật nữ vẫy tay ở cuối."

## Khi trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Cài dở dang, mất mạng | Chạy lại `install.sh`, nó làm tiếp |
| Trước tải được clip, giờ không | Chạy lại `install.sh` để lấy yt-dlp mới nhất |
| Clip riêng tư hoặc đòi đăng nhập | Tải clip về máy rồi đưa file |
| Muốn kiểm tra máy | `bash .claude/skills/clip-to-2d/scripts/clip-to-2d doctor --net` |

Cập nhật: `git -C .claude/skills/clip-to-2d pull`, rồi chạy lại `install.sh`.

## Bản quyền

- Bạn tự chịu trách nhiệm về quyền đăng bản làm lại từ clip của người khác, gồm cả nhạc và giọng nói trong tiếng gốc. TikTok, YouTube có thể tắt tiếng hoặc đánh bản quyền.
- Kho hiệu ứng âm thanh kèm theo là CC0, xem `assets/sfx/LICENSES.md`. Giấy phép của các hướng dẫn chuyển động nằm trong `engines/`.
- Skill và năm nhân vật chưa có giấy phép mở: muốn dùng lại cho việc khác, hãy hỏi chủ repo.
