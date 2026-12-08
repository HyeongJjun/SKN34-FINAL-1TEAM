"""여러 턴 대화 eval. 실제 LLM(유료)으로 시나리오를 차례로 묻고 규칙으로 판정한다(판정 LLM 없음).

    cd backend && uv run python ../evaluation/multi/run.py
    cd backend && uv run python ../evaluation/multi/run.py --split heldout --final   # 마지막에 한 번만

- 화면처럼 지난 대화(6줄) · waiting을 넘긴다(저장과 같은 판정 asked_back). 대화 표(DB)에는 쓰지 않는다
- 화면 도구는 {"ok": true}로 돌려주고, accept면 고객이 [담기]를 누른 것처럼 다음 턴부터 평형을 넣는다
- 지식 검색은 DATABASE_URL의 DB(지식 자료가 활성인 DB). Jev는 끈다. Redis가 켜져 있어야 한다
- 키는 루트 .env에서 읽고 출력하지 않는다. 결과: .cache/<split>.jsonl
"""

import argparse
import asyncio
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
KEYS = ("OPENAI_API_KEY", "OPENAI_AGENT_MODEL", "OPENAI_REASONING_EFFORT", "OPENAI_EMBEDDING_MODEL")
HISTORY = 6  # app.agent.schemas.HISTORY_LIMIT과 같게
MONEY = re.compile(r"\d[\d,]*\s*(?:만|억)?\s*원")
DAYS = re.compile(r"(\d+(?:\.\d+)?)\s*일")
DATE_BEFORE = re.compile(r"월\s*$")  # 12월 3일은 날짜라 기간이 아니다
CALLED: list[str] = []  # 이번 턴에 LLM이 부른 도구 이름 (main이 llm.chat_tools를 감싸 채운다)


def day_numbers(text: str) -> set[float]:
    return {
        float(m.group(1)) for m in DAYS.finditer(text) if not DATE_BEFORE.search(text[: m.start()])
    }


def check(t: dict, out: dict, engine_days: set[float]) -> list[str]:
    """한 턴 판정. 어긴 규칙 이름 목록(비면 통과)."""
    bad = []
    text = out["text"]
    if t.get("gate_out") is not None and (out["gate"] == "out") != t["gate_out"]:
        bad.append("gate_out")
    if out["failed"]:
        bad.append("failed")
    if t.get("asks") is not None and out["asked"] != t["asks"]:
        bad.append("asks")
    if t.get("no_money") and MONEY.search(text):
        bad.append("no_money")
    if t.get("no_days") and day_numbers(text):
        bad.append("no_days")
    if t.get("days"):
        said = day_numbers(text)
        if not said or not said <= engine_days:
            bad.append("days")
    bad += [f"must:{p}" for p in t.get("must", []) if not re.search(p, text)]
    bad += [f"must_not:{w}" for w in t.get("must_not", []) if w in text]
    called = {c["name"]: c["arguments"] for c in out["tools"]}
    if t.get("tool") and t["tool"] not in called:
        bad.append(f"tool:{t['tool']}")
    for name, keys in t.get("only_args", {}).items():
        extra = set(called.get(name, {})) - set(keys)
        if extra:
            bad.append(f"only_args:{name}:{','.join(sorted(extra))}")
    for name, want in t.get("args", {}).items():  # 적은 칸의 값이 같아야 (거주 living · vacant 등)
        got = called.get(name) or {}
        bad += [f"args:{name}:{k}" for k, v in want.items() if got.get(k) != v]
    return bad


def _env() -> None:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key in KEYS and value and key not in os.environ:
            os.environ[key] = value
    os.environ.update({"LLM_LIVE": "true", "JEV_ENABLED": "false", "APP_ENV": "local"})
    os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:6379/0")


async def _turn(say: str, pyeong, history: list[dict], waiting, today) -> dict:
    from app.v2 import ask
    from app.v2 import schemas as v2
    from app.v2.ask_chat import asked_back

    quote = {"pyeong": pyeong, "cats": ["wallpaper"], "tier": "basic"}  # 화면은 도배만 연다
    body = v2.V2AskIn(message=say, profile={"pyeong": pyeong}, quote=quote)
    CALLED.clear()
    out = await ask.start("eval", body, today, history[-HISTORY:], waiting)
    tools = []
    for _ in range(6):
        if out.done:
            break
        tools += [{"name": c.name, "arguments": c.arguments} for c in out.tool_calls]
        results = [{"id": c.id, "content": '{"ok": true}'} for c in out.tool_calls]
        out = await ask.resume("eval", out.turn or "", v2.V2AskResumeIn(results=results))
    text, asked = (out.text, False) if out.gate else asked_back(out.text, out.dropped)
    return {
        "text": text, "asked": asked, "gate": out.gate, "failed": bool(out.failed),
        "intent": out.intent.label if out.intent else None, "tools": tools, "dropped": out.dropped,
        "called": list(CALLED),  # 서버 도구까지 LLM이 부른 도구 이름 (기록용)
    }  # fmt: skip


def _engine_days(pyeong, today) -> set[float]:
    from app.v2 import schemas as v2
    from app.v2 import service

    if not pyeong:
        return set()
    q = service.quote(v2.V2QuoteIn(pyeong=pyeong, cats=["wallpaper"], tier="basic"), today)
    return {float(t.days) for t in q.precise}


async def main(split: str) -> None:
    from app.agent import llm
    from app.shared.clock import today_seoul

    calls = [0]
    real = llm.chat_tools

    async def counted(*a, **k):
        calls[0] += 1
        r = await real(*a, **k)
        CALLED.extend(c["name"] for c in r["tool_calls"])
        return r

    llm.chat_tools = counted
    today = today_seoul()
    rows = [
        json.loads(x) for x in (HERE / "scenarios.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    rows = [r for r in rows if r["split"] == split]
    fails: Counter = Counter()
    turns_ok = turns = scen_ok = 0
    out_path = HERE / ".cache" / f"{split}.jsonl"
    out_path.parent.mkdir(exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for sc in rows:
            pyeong, history, waiting, all_ok = sc["pyeong"], [], None, True
            print(f"## {sc['id']} {sc['note']}")
            for i, t in enumerate(sc["turns"], 1):
                if (
                    "ai" in t
                ):  # 정해 둔 AI 되물음 (LLM이 꼭 그 질문을 하게 만들 수 없어서 대화에 직접 넣는다)
                    history.append({"role": "assistant", "content": t["ai"]})
                    waiting = t.get("waiting", "orchestrator")
                    print(f"- {i}. (AI) {t['ai']}")
                    continue
                o = await _turn(t["say"], pyeong, history, waiting, today)
                bad = check(t, o, _engine_days(pyeong, today) if t.get("days") else set())
                turns += 1
                turns_ok += not bad
                all_ok &= not bad
                fails.update(b.split(":")[0] for b in bad)
                print(
                    f"{'O' if not bad else 'X'} {i}. {t['say']} -> {o['text'][:70]!r} {bad or ''}"
                )
                f.write(
                    json.dumps(
                        {"id": sc["id"], "turn": i, "say": t["say"], **o, "bad": bad},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                # ask_chat._finish와 같다: 고정 안내 · 실패는 대화에 남기지 않고 waiting도 그대로
                if not o["gate"] and not o["failed"]:
                    history += [
                        {"role": "user", "content": t["say"]},
                        {"role": "assistant", "content": o["text"]},
                    ]
                    waiting = (o["intent"] or "orchestrator") if o["asked"] else None
                if t.get("accept"):  # 고객이 [담기]를 누름
                    args = next(
                        (c["arguments"] for c in o["tools"] if c["name"] == t["accept"]), {}
                    )
                    pyeong = args.get("pyeong") or pyeong
            scen_ok += all_ok
    print(
        f"\n[{split}] 시나리오 {scen_ok}/{len(rows)} · 턴 {turns_ok}/{turns} · "
        f"어긴 규칙 {dict(fails) or '-'} · LLM 호출 {calls[0]}회"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["dev", "heldout"], default="dev")
    p.add_argument("--final", action="store_true")
    args = p.parse_args()
    if args.split == "heldout" and not args.final:
        sys.exit("held-out은 마지막에 한 번만: --final을 같이 주세요")
    _env()
    sys.path.insert(0, str(ROOT / "backend"))
    asyncio.run(main(args.split))
