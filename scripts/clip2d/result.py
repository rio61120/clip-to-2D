"""Uniform command results and exit codes (same contract as smart-media)."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import Any

CODES = {"PASS": 0, "WARNING": 10, "REVIEW_REQUIRED": 20, "FAIL": 30, "BLOCKED": 40}
_RANK = {"info": 0, "warning": 1, "review": 2, "error": 3, "blocked": 4}
_LEVEL_STATUS = {0: "PASS", 1: "WARNING", 2: "REVIEW_REQUIRED", 3: "FAIL", 4: "BLOCKED"}
_ICONS = {"info": "·", "warning": "!", "review": "?", "error": "✗", "blocked": "■"}


@dataclass
class Result:
    stage: str
    job_id: str | None = None
    messages: list[dict[str, Any]] = field(default_factory=list)
    outputs: dict[str, Any] = field(default_factory=dict)

    def add(self, level: str, msg: str, **extra: Any) -> None:
        self.messages.append({"level": level, "msg": msg, **extra})

    def info(self, msg: str, **kw: Any) -> None:
        self.add("info", msg, **kw)

    def warn(self, msg: str, **kw: Any) -> None:
        self.add("warning", msg, **kw)

    def review(self, msg: str, **kw: Any) -> None:
        self.add("review", msg, **kw)

    def error(self, msg: str, **kw: Any) -> None:
        self.add("error", msg, **kw)

    def blocked(self, msg: str, **kw: Any) -> None:
        self.add("blocked", msg, **kw)

    @property
    def status(self) -> str:
        return _LEVEL_STATUS[max((_RANK[m["level"]] for m in self.messages), default=0)]

    @property
    def code(self) -> int:
        return CODES[self.status]

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "code": self.code, "job_id": self.job_id,
                "stage": self.stage, "messages": self.messages, "outputs": self.outputs}

    def emit(self, as_json: bool) -> int:
        if as_json:
            print(json.dumps(self.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"[{self.status}] {self.stage}" + (f" · {self.job_id}" if self.job_id else ""))
            for m in self.messages:
                extra = {k: v for k, v in m.items() if k not in ("level", "msg")}
                tail = f"  {json.dumps(extra, ensure_ascii=False)}" if extra else ""
                print(f"  {_ICONS[m['level']]} {m['msg']}{tail}")
            for k, v in self.outputs.items():
                print(f"  → {k}: {v if not isinstance(v, (dict, list)) else json.dumps(v, ensure_ascii=False)}")
        sys.stdout.flush()
        return self.code
