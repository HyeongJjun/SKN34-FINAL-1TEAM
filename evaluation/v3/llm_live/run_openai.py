"""E3-D 실제판 (제품 공급자): LLM 모드가 보낼 지시문 · 근거를 제품과 같은 OpenAI 설정으로 보내요(유료, 사용자 허락 2026-11-20).

    cd backend && uv run --no-sync python ../evaluation/v3/llm_live/run_openai.py --limit 1
    cd backend && uv run --no-sync python ../evaluation/v3/llm_live/run_openai.py

- 입력: llm_sim/e3d_inputs.jsonl의 몫 18개(run_claude.py와 같은 묶음).
- 모델: 제품 `app/agent/llm.py`의 `model_for(llm_mode.ROLE[route])` 그대로 → 지금 .env면 공종은 OPENAI_LIGHT_MODEL,
  나머지는 OPENAI_AGENT_MODEL. 부르는 모양도 제품 `structured`와 같아요(ChatOpenAI · json_schema strict · timeout 30 · 재시도 1).
  다른 점은 토큰 수를 받으려고 include_raw=True를 켠 것 하나예요.
- 거르기: llm_sim/check_outputs.py의 `check_task`(제품 LLM 모드와 같은 검사)
- 출력: runs/openai/{outputs,usage}.jsonl · ../results/openai_live.json(요약) · openai_report.md(질문별 답)
- 키: .env의 OPENAI_* 줄만 이 프로세스 환경에 넣어요. 값은 찍지 않아요.
"""

import argparse
import asyncio
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SIM = HERE.parent / "llm_sim"
OUT = HERE / "runs" / "openai"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(SIM))


def load_env(env_file: Path) -> None:
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("OPENAI_") and "=" in line:
            k, v = line.split("=", 1)
            v = v.split(" #")[0].strip().strip('"').strip("'")
            if v:
                os.environ[k.strip()] = v
    os.environ["LLM_LIVE"] = "true"


async def ask(task: dict):
    from langchain_openai import ChatOpenAI

    from app.agent import llm
    from app.agent.v3 import llm_mode
    from app.config import settings

    name, effort = llm.model_for(llm_mode.ROLE[task["route"]])
    model = ChatOpenAI(
        model=name, api_key=settings.openai_api_key, reasoning_effort=effort, timeout=30, max_retries=1
    ).with_structured_output(llm_mode.LlmSection, method="json_schema", strict=True, include_raw=True)
    t0 = time.perf_counter()
    res = await model.ainvoke([("system", task["system"]), ("user", task["user"])])
    secs = round(time.perf_counter() - t0, 2)
    raw, parsed = res["raw"], res["parsed"]
    u = getattr(raw, "usage_metadata", None) or {}
    out = parsed.model_dump() if parsed is not None else None
    return name, effort, out, u, secs, res.get("parsing_error")


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", type=Path, default=ROOT / ".env")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    load_env(a.env_file)  # app.config가 처음 import되기 전에 넣어야 설정에 잡혀요
    from check_outputs import check_task
    from common import RESULTS, jsonl, utf8_stdout

    utf8_stdout()

    OUT.mkdir(parents=True, exist_ok=True)
    out_path, use_path = OUT / "outputs.jsonl", OUT / "usage.jsonl"
    done = {(r["pid"], r["tid"]) for r in jsonl(out_path)} if out_path.exists() else set()
    rows = jsonl(SIM / "e3d_inputs.jsonl")
    called = 0
    for r in rows:
        for t in r["tasks"]:
            if (r["pid"], t["tid"]) in done:
                continue
            if a.limit is not None and called >= a.limit:
                break
            try:
                name, effort, out, u, secs, perr = await ask(t)
            except Exception as e:  # 공급자 오류는 종류만 남기고 멈춰요(같은 오류로 계속 부르지 않게)
                sys.exit(f"{r['pid']}: 오류 {type(e).__name__}")
            called += 1
            with out_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"pid": r["pid"], "tid": t["tid"], "output": out}, ensure_ascii=False) + "\n")
            det_in = u.get("input_token_details") or {}
            det_out = u.get("output_token_details") or {}
            row = {
                "pid": r["pid"], "tid": t["tid"], "route": t["route"], "model": name, "effort": effort,
                "input_tokens": u.get("input_tokens", 0), "cached_tokens": det_in.get("cache_read", 0) or 0,
                "output_tokens": u.get("output_tokens", 0), "reasoning_tokens": det_out.get("reasoning", 0) or 0,
                "seconds": secs, "parse_error": bool(perr),
            }  # fmt: skip
            with use_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{r['pid']} {t['route']} {name}: 입력 {row['input_tokens']} · 출력 {row['output_tokens']} · {secs}초")

    # 요약 · 질문별 비교
    outs = {(x["pid"], x["tid"]): x["output"] for x in jsonl(out_path)} if out_path.exists() else {}
    usage = jsonl(use_path) if use_path.exists() else []
    status, by_model, lines = Counter(), {}, ["# OpenAI(제품 설정) LLM 모드 시험 결과", ""]
    n_sent, dropped_all = [], []
    for u in usage:
        m = by_model.setdefault(u["model"], {"calls": 0, "input": 0, "cached": 0, "output": 0, "reasoning": 0, "secs": 0.0})
        m["calls"] += 1
        m["input"] += u["input_tokens"]
        m["cached"] += u["cached_tokens"]
        m["output"] += u["output_tokens"]
        m["reasoning"] += u["reasoning_tokens"]
        m["secs"] += u["seconds"]
    for i, r in enumerate((r for r in rows if r["tasks"]), 1):
        t = r["tasks"][0]
        key = (r["pid"], t["tid"])
        if key not in outs:
            continue
        res = check_task(t, outs[key])
        status[res["status"]] += 1
        dropped_all += res["dropped"]
        if res["sentences"]:
            n_sent.append(len(res["sentences"]))
        lines += [f"## {i}. {r['question']}", "", f"- 무료 모드: {' '.join(t['free_sentences']) or '(없음)'}"]
        got = " ".join(s["text"] for s in res["sentences"]) if res["sentences"] else "(검사에서 모두 떨어져 무료 답 그대로)"
        lines += [f"- OpenAI ({t['route']}): {got} ({res['status']})", ""]
    summary = {
        "models": {k: {**v, "secs_avg": round(v["secs"] / v["calls"], 2)} for k, v in by_model.items()},
        "calls": len(usage),
        "check_status": dict(status),
        "sentences_avg": round(sum(n_sent) / len(n_sent), 2) if n_sent else None,
        "dropped": dropped_all,
        "parse_errors": sum(u["parse_error"] for u in usage),
    }
    (RESULTS / "openai_live.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "openai_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
