"""Lines of episodes/1.md (40 s, 7 scenes) for scripts/speak.py."""
from pathlib import Path
import json, re, unicodedata
root = Path.cwd(); d = Path(__file__).resolve().parent
P = {"nao": "Quốc Tuấn", "dan": "Minh Đức", "chan": "Xuân Vĩnh"}
L = [("m0", "man", "Á!"), ("m1", "man", "Ai đẩy tao vậy?"), ("d2", "dan", "Mày cũng từng bị vậy, đúng không?"), ("d4", "dan", "Vô đầu nó coi thử."),
     ("c6", "chan", "Mận ngủ rồi sếp ơi!"), ("c7", "chan", "Em về nha?"), ("n8", "nao", "Ừ, về đi."),
     ("n11", "nao", "Ủa?"), ("n12", "nao", "Sao người nó mềm nhũn?"), ("n14", "nao", "Chết rồi..."), ("n15", "nao", "Nó đang rơi!"),
     ("n16", "nao", "Họp khẩn!"), ("c17", "chan", "Em mới về mà!"), ("n18", "nao", "Đạp phanh mau!"), ("c19", "chan", "Phanh nào sếp?"), ("n20", "nao", "Đạp đại đi!"), ("c21", "chan", "Hây da!"),
     ("m22", "man", "Á!"), ("m25", "man", "Lại nữa hả trời?"),
     ("d26", "dan", "Khoa học chưa chốt vì sao, nhưng có giả thuyết là lúc người mày thả lỏng, não tưởng mày đang rơi, nên giật cho mày tỉnh."),
     ("c31", "chan", "Nó nằm trên giường mà sếp."), ("n33", "nao", "Tại mày đạp mạnh quá!"),
     ("n36", "nao", "Mận ơi, nhớ không?"), ("n37", "nao", "Hồi đó gọi cô là mẹ đó!"), ("m39", "man", "Trời ơi!")]
w = lambda t: re.findall(r"\w+", unicodedata.normalize("NFC", t.lower()))
req = [dict(id=i, text=t, words=w(t), pitch=1.6 if a == "man" else 1, body=1.2 if a == "man" else 1, age=0, rate=5.3, voice="Hải Đăng" if a == "man" else P[a],
            sample=str(root/"assets/voices/man.flac") if a == "man" else None, wav=None) for i, a, t in L]
# the class laughing at the end
req += [dict(id=f"ha{k}", text="Ha ha ha ha ha ha!", words=["ha"]*6, pitch=1, body=1, age=0, rate=5, voice=v, sample=None, wav=None) for k, v in enumerate(["Quốc Tuấn", "Ngọc Huyền", "Thanh Bình", "Ngọc Linh", "Xuân Vĩnh", "Quỳnh Anh"])]
(d/"request.json").write_text(json.dumps(dict(lines=req, aligner=str(root/"workspace/clip2d/tools/voices/aligner")), ensure_ascii=False))
(d/"lines.json").write_text(json.dumps({i: dict(who=a, text=t) for i, a, t in L}, ensure_ascii=False, indent=1))
