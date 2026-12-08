"""OpenAI 실제 답(runs/openai/outputs.jsonl)으로 E3-D와 같은 모양의 채점 묶음을 만들어요.

    cd backend && uv run --no-sync python ../evaluation/v3/llm_live/build_openai_pack.py

- 몫마다 제품과 같은 검사(`check_task`)로 거르고, 남은 문장이 없으면 무료 답 그대로(제품과 같음).
- 같은 30문항(e3_abc · e3d와 같은 질문). 몫이 없는 12문항은 무료 답 그대로예요.
- 출력: judge_packs/e3o_dev.jsonl(판정자에게 줌) · e3o_dev_key.jsonl(pid → qid, 판정자에게 주지 않음)
- pid는 e3d와 겹치지 않게 'o' + 해시로 새로 만들어요.
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent / "llm_sim"
PACKS = HERE.parent / "judge_packs"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(SIM))

from check_outputs import check_task
from common import jsonl, utf8_stdout


def main() -> None:
    utf8_stdout()
    rows = jsonl(SIM / "e3d_inputs.jsonl")
    outs = {(r["pid"], r["tid"]): r["output"] for r in jsonl(HERE / "runs" / "openai" / "outputs.jsonl")}
    key = {r["pid"]: r["qid"] for r in jsonl(SIM / "e3d_key.jsonl")}
    qid_of = {r["pid"]: r["qid"] for r in jsonl(PACKS / "e3_abc_dev_key.jsonl")}
    meta: dict[str, dict] = {}
    for r in jsonl(PACKS / "e3_abc_dev.jsonl"):
        meta.setdefault(qid_of[r["pid"]], {k: r[k] for k in ("expect", "trade", "kind", "route", "must") if k in r})
    items, keys = [], []
    for r in rows:
        tasks = {t["tid"]: t for t in r["tasks"]}
        res = {tid: check_task(t, outs.get((r["pid"], tid))) for tid, t in tasks.items()}
        sents = []
        for s in r["slots"]:
            if s["kind"] == "task":
                got = res[s["tid"]]["sentences"]
                sents += [x["text"] for x in got] if got else tasks[s["tid"]]["free_sentences"]
            else:
                sents += [x["text"] for x in s["sentences"]]
        text = (" ".join(sents) + " " + " ".join(r["unknown"])).strip()
        ev = {e["ref"]: e for t in r["tasks"] for e in t["evidence"]}
        evidence = [{"ref": k, "source": e.get("source", ""), "kind": e.get("kind", ""), "text": e["text"][:500]}
                    for k, e in list(ev.items())[:6]]  # fmt: skip
        qid = key[r["pid"]]
        pid = "o" + hashlib.sha256(("openai|" + qid).encode()).hexdigest()[:8]
        items.append({"pid": pid, "question": r["question"], "answer": text, "evidence": evidence,
                      **meta.get(qid, {"expect": "answer"})})  # fmt: skip
        keys.append({"pid": pid, "qid": qid, "variant": "O"})
    (PACKS / "e3o_dev.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n", encoding="utf-8")
    (PACKS / "e3o_dev_key.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in keys) + "\n", encoding="utf-8")
    print(f"judge_packs/e3o_dev.jsonl {len(items)}항목 (+ 열쇠)")


if __name__ == "__main__":
    main()
