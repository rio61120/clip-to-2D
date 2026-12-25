# clip-to-2D

Skill cho Claude Code (và các agent đọc được `SKILL.md`): làm phim hoạt hình 2D với năm nhân vật vẽ tay Tèo, Béo Ú, Mi Lém, Bà Tám, Ông Cộc. Có hai kiểu đầu vào:

| Bạn đưa | Nhận lại | Tình trạng |
|---|---|---|
| Một clip ngắn (link hoặc file) | Hoạt hình 2D: mỗi người trong clip thành một nhân vật, giữ nguyên nhịp cắt cảnh, cử chỉ, nét mặt, quần áo và **tiếng của clip gốc** | Dùng được |
| Kịch bản, lời thoại hoặc một ý tưởng | Kịch bản hoàn chỉnh và bảng phân cảnh để bạn duyệt | Phần dựng thành phim đang làm |

Đầu ra: MP4 1080×1920, 30 fps (đổi cỡ được: 720p, 1440p, 4K, xem [render](references/render.md)). Dò chuyển động và dựng video chạy ngay trên máy bạn, không cần API key riêng cho skill. Agent có xem một số khung hình của clip để vẽ bối cảnh và nhận người.

## Máy chạy được

| Hệ điều hành | Yêu cầu |
|---|---|
| Mac | Chip Apple (M1 trở lên), macOS 15 trở lên. Mac Intel không chạy được |
| Windows | Windows 10 hoặc 11 |
| Linux | Ubuntu 20.04, Debian 10, Fedora 29 trở lên hoặc tương đương |

Cần khoảng 1,5 GB trống và mạng để tải. **Không phải cài gì trước ngoài Git**: Python, Node, FFmpeg và trình duyệt, máy thiếu món nào thì bộ cài tự tải món đó vào thư mục riêng của skill (`workspace/clip2d/tools`), không đụng tới những gì đang có trên máy.

## Cài

Mở terminal trong thư mục dự án của bạn.

Mac và Linux:

```bash
git clone https://github.com/rio61120/clip-to-2D .claude/skills/clip-to-2d
bash .claude/skills/clip-to-2d/install.sh
```

Windows (PowerShell hoặc Command Prompt):

```powershell
git clone https://github.com/rio61120/clip-to-2D .claude/skills/clip-to-2d
.claude\skills\clip-to-2d\install.cmd
```

Thấy `Ready` là xong. Máy ảo Linux tối giản có thể thiếu vài thư viện hệ thống; khi đó bộ cài in sẵn lệnh `apt` cần chạy.

Muốn dùng ở mọi dự án thì clone vào `~/.claude/skills/clip-to-2d`; khi đó video nằm trong `~/.outputs/clip2d/`.

## Dùng

Mở Claude Code trong dự án rồi nói:

> Biến clip này thành hoạt hình: https://www.tiktok.com/...

Hoặc đưa đường dẫn một file video. Chưa rõ bạn muốn kiểu nào thì agent sẽ hỏi. Với một clip, agent sẽ:

1. Tải clip, tách cảnh, dò chuyển động.
2. Cho bạn xem ai thành nhân vật nào. **Bạn duyệt rồi nó mới làm tiếp.**
3. Vẽ lại bối cảnh, dựng hoạt hình, gắn tiếng của clip gốc khớp với hình.
4. Đưa video so sánh cạnh clip gốc để bạn xem.
5. Xuất vào `.outputs/clip2d/<mã job>/`.

Vài câu hay dùng:

- "Đổi người bên trái thành Bà Tám."
- "Cho Tèo mặc áo khoác đỏ, đội mũ lưỡi trai." (bình thường nhân vật mặc y như người trong clip)
- "Cho ông Cộc đứng yên, chỉ lẩm bẩm."
- "Bỏ tiếng clip gốc đi."
- "Thêm hiệu ứng âm thanh vui vào mấy chỗ gật đầu."
- "Mở lại video hôm qua, cho nhân vật nữ vẫy tay ở cuối."

## Khi trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Cài dở dang, mất mạng | Chạy lại lệnh cài, nó làm tiếp |
| Báo mạng chặn (`this network filters ...`) | Tường lửa công ty hoặc trường học đang chặn trang đó. Đổi mạng (ví dụ phát 4G), hoặc tải clip về rồi đưa file |
| Trước tải được clip, giờ không | Chạy lại lệnh cài để lấy yt-dlp mới nhất |
| Clip riêng tư hoặc đòi đăng nhập | Tải clip về máy rồi đưa file |
| Muốn kiểm tra máy | `bash .claude/skills/clip-to-2d/scripts/clip-to-2d doctor --net` (Windows: `.claude\skills\clip-to-2d\scripts\clip-to-2d.cmd doctor --net`) |

Cập nhật: `git -C .claude/skills/clip-to-2d pull`, rồi chạy lại lệnh cài.

## Bản quyền

- Bạn tự chịu trách nhiệm về quyền đăng bản làm lại từ clip của người khác, gồm cả nhạc và giọng nói trong tiếng gốc. TikTok, YouTube có thể tắt tiếng hoặc đánh bản quyền.
- Kho hiệu ứng âm thanh kèm theo là CC0, xem `assets/sfx/LICENSES.md`. Giấy phép của các hướng dẫn chuyển động nằm trong `engines/`.
- Các chương trình bộ cài tải về (Python, Node, FFmpeg bản GPL, trình duyệt) không nằm trong repo; nguồn và mã băm ghi ở `toolchain.lock`.
- Skill và năm nhân vật chưa có giấy phép mở: muốn dùng lại cho việc khác, hãy hỏi chủ repo.
