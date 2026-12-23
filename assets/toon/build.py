"""Build the toon cast runtime data from the owner's drawings.

    python assets/toon/build.py        (writes assets/toon/toon-art.js and assets/toon/skeleton.json)

Each source in src/ is a traced drawing: colour layers stacked over a black silhouette, not split by body part.
rig.json says, in source units, where the head, the features, the arms and the skeleton are. The build maps every
character into the shared 600x900 rig frame: uniform scale so the face is FACE_W wide, head centre at HEAD.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
FACE_W = 280.0
HEAD = (300.0, 290.0)
EXCLUDE = ("ground-shadow", "emphasis-marks")


def _strip(svg: str) -> str:
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    svg = re.sub(r'\s+inkscape:[a-zA-Z-]+="[^"]*"', "", svg)
    svg = re.sub(r"<title>.*?</title>|<desc>.*?</desc>", "", svg, flags=re.S)
    for gid in EXCLUDE:
        svg = re.sub(rf'<g id="{gid}"[^>]*>.*?</g>', "", svg, flags=re.S)
    return svg


def _prefix(markup: str, cid: str) -> str:
    markup = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{cid}-{m.group(1)}"', markup)
    markup = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{cid}-{m.group(1)})", markup)
    return re.sub(r'href="#([^"]+)"', lambda m: f'href="#{cid}-{m.group(1)}"', markup)


def load(cid: str, src: Path) -> dict:
    svg = _strip(src.read_text(encoding="utf-8"))
    inner = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
    defs = "".join(re.findall(r"<defs>(.*?)</defs>", inner, flags=re.S))
    art = re.sub(r"<defs>.*?</defs>", "", inner, flags=re.S)
    paths = {m.group(1): m.group(0) for m in re.finditer(r'<path id="([^"]+)"[^>]*/>', art)}
    return {"defs": _prefix(defs, cid), "art": _prefix(art, cid).strip(), "paths": paths}


def path_ref(paths: dict, pid: str, outer: bool = False) -> dict:
    """d and transform of a source path; outer keeps the first subpath only (drops holes such as a pupil)."""
    p = paths[pid]
    d = re.search(r'\sd="([^"]+)"', p).group(1)
    if outer:
        d = re.match(r"M[^M]*", d).group(0)
    t = re.search(r'transform="([^"]+)"', p)
    fill = re.search(r'\sfill="([^"]+)"', p)
    return {"d": d, "t": t.group(1) if t else "", "fill": fill.group(1) if fill else None}


def build_one(cid: str, cfg: dict) -> dict:
    src = load(cid, HERE / "src" / f"{cid}.svg")
    cx, cy = cfg["head"]["centre"]
    k = FACE_W / cfg["head"]["face_w"]
    tx, ty = HEAD[0] - k * cx, HEAD[1] - k * cy

    def pt(p):
        return [round(k * p[0] + tx, 2), round(k * p[1] + ty, 2)]

    def ref(spec):
        if "ref" in spec:
            return path_ref(src["paths"], spec["ref"], spec.get("outer", True))
        return {"d": spec["d"], "t": ""}

    head = cfg["head"]
    eyes = []
    for e in head["eyes"]:
        shape = ref(e) if ("ref" in e or "d" in e) else None
        ex, ey, rx, ry = e["box"]
        px, py, prx, pry = e["pupil"]
        eyes.append({"shape": shape, "box": pt((ex, ey)) + [round(rx * k, 2), round(ry * k, 2)],
                     "pupil": pt((px, py)) + [round(prx * k, 2), round(pry * k, 2)]})
    brows = []
    for b in head["brows"]:
        shape = path_ref(src["paths"], b["ref"]) if "ref" in b else None
        brows.append({"d": b.get("d"), "art": b.get("art"), "shape": shape, "stroke": b.get("stroke", 0), "pivot": pt(b["pivot"])})
    sk = cfg["skeleton"]
    skeleton = {name: pt(sk[name]) for name in ("neck", "shoulder_l", "shoulder_r", "chest", "belly", "head_top",
                                                "rest_l", "rest_r")}
    skeleton["bone"] = round(sk["bone"] * k, 2)
    skeleton["floor"] = round(k * sk["floor"] + ty, 2)
    arms = cfg["arms"]
    return {
        "name": cfg["name"], "facing": cfg["facing"], "skin": cfg["skin"], "k": round(k, 5),
        "matrix": f"matrix({k:.5f} 0 0 {k:.5f} {tx:.3f} {ty:.3f})",
        "defs": src["defs"], "art": src["art"],
        "headClip": head["clip"], "neckBand": head.get("neck_band"),
        "overlays": [o if isinstance(o, str) else {**path_ref(src["paths"], o["ref"]), "stroke": o.get("stroke", 0)}
                     for o in head.get("overlays", [])],
        "covers": [{**ref(c), "skinClip": c.get("skin_clip", False), "stroke": c.get("stroke", 0), "fill": c.get("fill")}
                   for c in head["covers"]],
        "skinClip": ref({"ref": head["skin_ref"]}) if head.get("skin_ref") else None,
        "eyes": eyes, "brows": brows,
        "artEyes": head.get("art_eyes"), "artMouth": head.get("art_mouth"),
        "happy": head.get("happy", {"eyes": "laugh", "mouth": "grin"}),
        "mouth": {"c": pt(head["mouth"]["centre"]), "w": round(head["mouth"]["width"] * k, 2), "lip": head["mouth"].get("lip")},
        "ink": cfg["ink"], "eyeInk": cfg.get("eye_ink", cfg["ink"] * 0.6),
        "arms": {"l": arms.get("l"), "r": arms.get("r"), "both": arms.get("both")}, "hide": cfg.get("hide", []),
        "patches": cfg.get("patches", []),
        "sleeve": {**cfg["sleeve"], "width": round(cfg["sleeve"]["width"] * k, 2)}, "armWidth": round(cfg["arm_width"] * k, 2), "hand": round(cfg["hand"] * k, 2),
        "skeleton": skeleton,
    }


def main() -> None:
    rig = json.loads((HERE / "rig.json").read_text(encoding="utf-8"))
    built = {cid: build_one(cid, cfg) for cid, cfg in rig.items()}
    js = ("/* Generated by build.py from src/*.svg and rig.json. Do not edit. */\n"
          "(function (root, data) {\n"
          "  if (typeof module === 'object' && module.exports) module.exports = data\n"
          "  else root.TOON_ART = data\n"
          f"}})(typeof self !== 'undefined' ? self : this, {json.dumps(built, ensure_ascii=False, separators=(',', ':'))})\n")
    (HERE / "toon-art.js").write_text(js, encoding="utf-8")
    skel = {cid: {**b["skeleton"], "name": b["name"]} for cid, b in built.items()}
    (HERE / "skeleton.json").write_text(json.dumps(skel, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"built {', '.join(built)}: toon-art.js {len(js) // 1024} KB")


if __name__ == "__main__":
    main()
