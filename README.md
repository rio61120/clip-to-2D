# clip-to-2D

Skill cho Claude Code (và các agent đọc được `SKILL.md`): làm phim hoạt hình 2D với sáu nhân vật vẽ tay Mận, Béo Ú, Mi Lém, Mẹ Mận, Bà Tám, Bố Mận. Có hai kiểu đầu vào, mỗi kiểu một cách vẽ (clip: hình vẽ 2D có khớp; kịch bản: mô hình 3D mang nét vẽ 2D):

| Bạn đưa | Nhận lại | Tình trạng |
|---|---|---|
| Một clip ngắn (link hoặc file) | Hoạt hình 2D: mỗi người trong clip thành một nhân vật, giữ nguyên nhịp cắt cảnh, cử chỉ, nét mặt, quần áo và **tiếng của clip gốc** | Dùng được |
| Kịch bản, lời thoại hoặc một ý tưởng | Kịch bản và bảng phân cảnh để bạn duyệt, rồi phim có **giọng nói tiếng Việt riêng cho từng nhân vật**, miệng khớp lời, bối cảnh xóm Việt Nam cố định (nhà Mận, phòng khách, phòng Mận, bếp, đầu ngõ) và mèo Cơm Nguội; tiếng chim, dế, mưa, sấm tự có theo giờ và thời tiết. Nhân vật và cảnh là mô hình 3D, Blender vẽ ra với nét viền và màu phẳng nên nhìn như vẽ tay: cử động có đà, tóc và áo bay theo, có bụi, vệt gió, dấu "!" và ánh sáng theo cảm xúc | Dùng được, cần cài thêm phần giọng và Blender |

Đầu ra: MP4 1080×1920, 30 fps (đổi cỡ được: 720p, 1440p, 4K, xem [render](references/render.md)). Dò chuyển động và dựng video chạy ngay trên máy bạn, không cần API key riêng cho skill. Agent có xem một số khung hình của clip để vẽ bối cảnh và nhận người.

## Máy chạy được

| Hệ điều hành | Yêu cầu |
|---|---|
| Mac | Chip Apple (M1 trở lên), macOS 15 trở lên. Mac Intel không chạy được |
| Windows | Windows 10 hoặc 11 |
| Linux | Ubuntu 20.04, Debian 10, Fedora 29 trở lên hoặc tương đương |

Cần khoảng 1,5 GB trống và mạng để tải; muốn làm phim từ kịch bản thì thêm khoảng 2,7 GB cho phần giọng và Blender (lúc đang cài cần dư thêm chừng 1 GB nữa). Linux chạy chip ARM chỉ làm được phim từ clip, vì Blender không có bản cho loại máy này. **Không phải cài gì trước ngoài Git**: Python, Node, FFmpeg, trình duyệt và Blender, máy thiếu món nào thì bộ cài tự tải món đó vào thư mục riêng của skill (`workspace/clip2d/tools`), không đụng tới những gì đang có trên máy.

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

Muốn làm phim từ kịch bản thì thêm `--films`, bộ cài sẽ tải luôn giọng nói và Blender:

```bash
bash .claude/skills/clip-to-2d/install.sh --films
```

```powershell
.claude\skills\clip-to-2d\install.cmd --films
```

Không phải tự cài Blender: skill dùng bản riêng của nó (5.2), nằm trong thư mục của skill, máy có sẵn Blender khác cũng không bị ảnh hưởng. Đã cài rồi mà giờ mới cần phim từ kịch bản thì chạy lại lệnh có `--films`. Tất cả chạy trên máy bạn, không cần tài khoản hay API key.

Thấy `Ready` là xong; cài với `--films` thì dòng `films` phải ghi `installed`. Máy ảo Linux tối giản có thể thiếu vài thư viện hệ thống; khi đó bộ cài in sẵn lệnh `apt` cần chạy.

Muốn dùng ở mọi dự án thì clone vào `~/.claude/skills/clip-to-2d`; khi đó video nằm trong `~/.outputs/clip2d/`.

## Dùng

Mở Claude Code trong dự án rồi nói:

> Biến clip này thành hoạt hình: https://www.tiktok.com/...

Hoặc đưa đường dẫn một file video, hoặc một kịch bản:

> Làm phim hoạt hình từ kịch bản này: Bà Tám: "Mận! Chuyện này bà chỉ kể mình mày thôi đấy." ...

Chưa rõ bạn muốn kiểu nào thì agent sẽ hỏi. Với một clip, agent sẽ:

1. Tải clip, tách cảnh, dò chuyển động.
2. Cho bạn xem ai thành nhân vật nào. **Bạn duyệt rồi nó mới làm tiếp.**
3. Vẽ lại bối cảnh, dựng hoạt hình, gắn tiếng của clip gốc khớp với hình.
4. Đưa video so sánh cạnh clip gốc để bạn xem.
5. Xuất vào `.outputs/clip2d/<mã job>/`.

Với một kịch bản, bạn duyệt hai lần: lời thoại, rồi bảng phân cảnh. Bảng phân cảnh là hình thật của phim kèm giọng thật, và có một cảnh khó nhất đã chuyển động để bạn xem ở tốc độ thật; duyệt xong là agent dựng phim và xuất vào cùng chỗ đó. Dựng xong bạn xem lại lần cuối, agent ghi nhận xét của bạn rồi mới giao phim.

Vài câu hay dùng:

- "Đổi người bên trái thành Bà Tám."
- "Cho Mận mặc áo khoác đỏ, đội mũ lưỡi trai." (bình thường nhân vật mặc y như người trong clip)
- "Cho Bố Mận đứng yên, chỉ lẩm bẩm."
- "Bỏ tiếng clip gốc đi."
- "Thêm hiệu ứng âm thanh vui vào mấy chỗ gật đầu."
- "Mở lại video hôm qua, cho nhân vật nữ vẫy tay ở cuối."
- "Câu cuối cho Bố Mận nói chậm lại." (phim từ kịch bản)
- "Dùng bản thu giọng của tôi cho câu này." (phim từ kịch bản)

## Khi trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Cài dở dang, mất mạng | Chạy lại lệnh cài, nó làm tiếp |
| Báo mạng chặn (`this network filters ...`) | Tường lửa công ty hoặc trường học đang chặn trang đó. Đổi mạng (ví dụ phát 4G), hoặc tải clip về rồi đưa file |
| Trước tải được clip, giờ không | Chạy lại lệnh cài để lấy yt-dlp mới nhất |
| Clip riêng tư hoặc đòi đăng nhập | Tải clip về máy rồi đưa file |
| `Blender does not draw here` | Máy thiếu trình điều khiển card đồ hoạ: cập nhật driver (Windows), hoặc chạy lệnh `apt` mà `doctor` in ra (Linux). Phim từ clip vẫn làm được |
| Muốn kiểm tra máy | `bash .claude/skills/clip-to-2d/scripts/clip-to-2d doctor --net` (Windows: `.claude\skills\clip-to-2d\scripts\clip-to-2d.cmd doctor --net`) |

Cập nhật: `git -C .claude/skills/clip-to-2d pull`, rồi chạy lại lệnh cài.

## Bản quyền

- Bạn tự chịu trách nhiệm về quyền đăng bản làm lại từ clip của người khác, gồm cả nhạc và giọng nói trong tiếng gốc. TikTok, YouTube có thể tắt tiếng hoặc đánh bản quyền.
- Kho âm thanh kèm theo là CC0 hoặc thuộc phạm vi công cộng, dùng được trong video kiếm tiền, xem `assets/sfx/LICENSES.md`. Nhạc nền trong `assets/music/` do skill tự soạn. Giấy phép của các hướng dẫn chuyển động nằm trong `engines/`.
- Giọng nói: [VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo), [MOSS-Audio-Tokenizer-Nano](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano) và bộ [nhận giọng tiếng Việt](https://huggingface.co/XDcobra/wav2vec2-large-xlsr-53-vietnamese-ONNX), đều Apache 2.0. Tác giả VieNeu ghi rõ các giọng có sẵn được dùng trong video kiếm tiền. Đừng nhái giọng người thật khi chưa được phép. Các giọng mẫu trẻ và già trong `assets/voices/` không phải của người thật, tạo từ giọng có sẵn bằng [Praat qua Parselmouth](https://github.com/YannickJadoul/Parselmouth) (GPL 3), bộ cài tải riêng, không nằm trong repo.
- Các chương trình bộ cài tải về (Python, Node, FFmpeg bản GPL, trình duyệt, [Blender](https://www.blender.org) bản GPL) không nằm trong repo; nguồn và mã băm ghi ở `toolchain.lock`, `voices.lock` và `assets/voices.json`.
- Skill và sáu nhân vật chưa có giấy phép mở: muốn dùng lại cho việc khác, hãy hỏi chủ repo.
