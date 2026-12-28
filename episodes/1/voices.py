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
FEEL = dict(m0="panic", m1="bright", d4="low", c6="bright", c7="bright", n8="dry", n11="bright", n12="bright", n14="low", n15="shout", n16="shout", c17="bright", n18="panic", c19="bright", n20="shout",
            c21="shout", m22="panic", m25="dry", c31="dry", n33="panic", n36="low", n37="bright", m39="shout")
SAID = dict(m0="Áá!", m22="Áá!", m39="Trời ơiiii!")       # what the engine reads, when it is not what is written
RATE = dict(m0=2.5, m22=2.5, m39=3.6, d26=5.6)
w = lambda t: re.findall(r"\w+", unicodedata.normalize("NFC", t.lower()))
req = [dict(id=i, text=SAID.get(i, t), words=w(t), feel=FEEL.get(i, "plain"), pitch=1.6 if a == "man" else 1, body=1.2 if a == "man" else 1, age=0, rate=RATE.get(i, 5.3), voice="Hải Đăng" if a == "man" else P[a],
            sample=str(root/"assets/voices/man.flac") if a == "man" else None, wav=None) for i, a, t in L]
# the class laughing at the end
req += [dict(id=f"ha{k}", text="Ha ha ha ha ha ha!", words=["ha"]*6, pitch=1, body=1, age=0, rate=5, voice=v, sample=None, wav=None) for k, v in enumerate(["Quốc Tuấn", "Ngọc Huyền", "Thanh Bình", "Ngọc Linh", "Xuân Vĩnh", "Quỳnh Anh"])]
(d/"request.json").write_text(json.dumps(dict(lines=req, keep=3, aligner=str(root/"workspace/clip2d/tools/voices/aligner")), ensure_ascii=False))
(d/"lines.json").write_text(json.dumps({i: dict(who=a, text=t) for i, a, t in L}, ensure_ascii=False, indent=1))
