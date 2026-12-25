# Mẹ Tèo (`metro`)

Mẹ Tèo, 35 tuổi, phát hiện mọi thứ, tính tiền cực nhanh. Dựng từ bản vẽ gốc `../../src/metro.svg`; góc 3/4 trước bám theo nét của bản vẽ, các góc còn lại dựng theo đúng tỉ lệ đó.

Thư mục này được sinh ra bằng `node assets/toon/rig/export.cjs`. Muốn sửa nhân vật thì sửa `assets/toon/rig/chars/metro.js` rồi chạy lại, đừng sửa file ở đây.

| Thư mục | Nội dung |
|---|---|
| `model-sheet/` | 5 góc nhìn × 3 dáng, và dáng của bản vẽ gốc |
| `rig/` | nhân vật lắp sẵn cho từng góc; mỗi nhóm có `data-parent`, `data-pivot` |
| `body-parts/<góc>/` | từng bộ phận một file, vẽ đủ cả phần bị che, đúng vị trí trên canvas |
| `expressions/` `eyes/` `mouths/` | 20 biểu cảm, 17 trạng thái mắt, 22 khẩu hình; cùng canvas và cùng neo nên thay file là khớp |
| `hands/` `feet/` | 18 kiểu tay × 2 mặt (mu bàn tay, và `_inner`: lòng bàn tay) × 2 bên (cổ tay ở 0,0), 7 trạng thái chân × 2 bên (cổ chân ở 0,0) |
| `accessories/` | `hair_clip`, `earring_right`, `earring_left`, `footwear_left`, `footwear_right`, `prop_ball`, `prop_box`, `prop_stool`, `prop_banana` |
| `animations/` | 29 chuyển động, từng khung hình là một pose |
| `previews/` | ảnh và video xem nhanh |
| `character.json` | toàn bộ dữ liệu: khớp, trục xoay, cha con, thứ tự lớp, bảng màu, giới hạn |

## Dùng trong mã

```js
const rig = require('assets/toon/rig/rig.js'), anims = require('assets/toon/rig/anims.js')
require('assets/toon/rig/chars/metro.js')(rig)
rig.render('metro', { view: 'front34', expr: 'happy', arms: { right: { u: -48, f: 97, hand: 'fist' }, left: { u: 15, f: -8 } } })
rig.render('metro', anims.pose('walk', t, { rig, id: 'metro' }))   // t tính bằng giây
```

Trong trình duyệt, nạp ba file bằng thẻ script; biến toàn cục là `ToonRig` và `ToonAnims`.

- Tay: góc `u` (bắp tay), `f` (cẳng tay so với bắp tay), `wrist`; hoặc `to: [x, y]` để cổ tay tự tìm tới điểm đó.
- Chân: `{x, lift, pitch, toe}` giữ bàn chân đứng yên trên đất; `{t, s, foot}` là góc tự do khi bay hoặc ngồi.
- Mặt: `expr`, ghi đè bằng `eyes`, `look`, `brow`, `mouth`, `blink`. Con ngươi đi riêng qua `look: [x, y]` từ -1 tới 1.
- Thứ tự lớp: `layer` của tay là `back`, `mid`, `top`; của chân là `back`, `mid`, `front`.
- Chuyển động có `speed`: dịch nhân vật đúng tốc độ đó (đơn vị canvas mỗi giây) thì chân không trượt.

## Vì sao phải dùng engine để đổi dáng

Nét viền được vẽ hai lượt: cả nhóm mực trước, cả nhóm màu sau. Nhờ vậy khớp không hở và viền luôn là một nét liền. Xoay tay từng file trong `body-parts/` rồi chồng lên nhau vẫn đúng khớp, nhưng sẽ thấy vạch mực ở chỗ nối; muốn liền nét thì dựng qua `rig.render`, hoặc đặt mọi nhóm `*_ink` xuống dưới các nhóm màu.
