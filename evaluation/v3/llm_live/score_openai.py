"""OpenAI 실제 답(O) 채점 결과를 같은 30문항의 C(무료 모드) · D(LLM 흉내)와 견줘요.

    python evaluation/v3/llm_live/score_openai.py

- 판정: judge_results/{A,B}_e3o.jsonl(이번) · {A,B}_e3_abc.jsonl(A · B · C) · {A,B}_e3d.jsonl(D)
- 점수 계산은 judge_score.py 함수를 그대로 써요.
- 출력: results/openai_judge.json · 화면에 요약 표
"""

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
V3 = HERE.parent
sys.path.insert(0, str(V3))

import judge_score as js  # noqa: E402

PACKS, RESULTS = V3 / "judge_packs", V3 / "judge_results"


def load(pack: str, judge: str, fname: str) -> tuple[dict, dict]:
    key = js.keyed(PACKS / f"{pack}_key.jsonl")
    rows = js.load_judge(RESULTS, (fname,), key, {})
    return {p: js.e3_row(r) for p, r in rows.items()}, key


def main() -> None:
    out = {}
    for j in ("A", "B"):
        o, okey = load("e3o_dev", j, f"{j}_e3o.jsonl")
        abc, akey = load("e3_abc_dev", j, f"{j}_e3_abc.jsonl")
        d, dkey = load("e3d_dev", j, f"{j}_e3d.jsonl")
        by_q: dict[str, dict] = {}
        for p, r in abc.items():
            by_q.setdefault(akey[p]["qid"], {})[akey[p]["variant"]] = r
        for p, r in d.items():
            by_q.setdefault(dkey[p]["qid"], {})["D"] = r
        for p, r in o.items():
            by_q.setdefault(okey[p]["qid"], {})["O"] = r
        qs = [q for q, v in by_q.items() if "O" in v and "C" in v]
        per = {}
        for v in ("C", "D", "O"):
            rs = [by_q[q][v] for q in qs if v in by_q[q]]
            per[v] = {
                "n": len(rs),
                "yes": js.ratio(sum(r["answered"] == "yes" for r in rs), len(rs)),
                "yes_or_partial": js.ratio(sum(r["answered"] in ("yes", "partial") for r in rs), len(rs)),
                "supported": js._supported(rs),
                **{f: sum(r["fail"][f] for r in rs) for f in js.FAILS},
            }
        cmp = Counter()
        for q in qs:
            c_, o_ = js.RANK.get(by_q[q]["C"]["answered"] or "", -1), js.RANK.get(by_q[q]["O"]["answered"] or "", -1)
            cmp["o_better" if o_ > c_ else "o_worse" if o_ < c_ else "same"] += 1
        out[j] = {"questions": len(qs), "o_vs_c": dict(cmp), "per_variant": per}
    oa, _ = load("e3o_dev", "A", "A_e3o.jsonl")
    ob, _ = load("e3o_dev", "B", "B_e3o.jsonl")
    out["agreement"] = js.agreement(oa, ob)
    (V3 / "results" / "openai_judge.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for j in ("A", "B"):
        print(f"판정자 {j}: 문항 {out[j]['questions']}, O vs C {out[j]['o_vs_c']}")
        for v, s in out[j]["per_variant"].items():
            print(f"  {v}: yes {js.pct(s['yes'])} · yes+partial {js.pct(s['yes_or_partial'])} · 받침 {js.pct(s['supported'])}"
                  f" · 근거없음 {s['unsupported']} · 숫자 {s['made_up_number']} · 핵심놓침 {s['missed_point']} · 읽기어려움 {s['hard_to_read']}"
                  f" · 추천 {s['recommend']} · 하자단정 {s['defect_verdict']}")
    print("A-B 일치", json.dumps(out["agreement"], ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
