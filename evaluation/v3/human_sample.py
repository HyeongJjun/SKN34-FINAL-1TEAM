"""사람 표본 뽑기 (PLAN 5절 7번 · agent-04). 판정자(LLM)를 사람 판정과 견주려고 60문항을 뽑는다. LLM · DB 없음.

    python evaluation/v3/human_sample.py            # human_sample/ 에 씀
    python evaluation/v3/human_sample.py --seed 7   # 다른 표본

뽑는 법 (dev 묶음만, held-out은 안 씀)
- 모집단: e3_c3 · e3o · e3d · e3_abc (판정자 A · B가 모두 판정한 240항목)
- 판정자 A가 실패 유형을 하나라도 준 것 30 + 하나도 안 준 것 30
  - 실패 30: 드문 유형(근거 없음 · 범위 밖 실패)은 모두, 나머지는 핵심 놓침 · 읽기 어려움에서 무작위
  - 통과 30: 기대 행동이 답하기가 아닌 것(되묻기 · 자료 없음 · 범위 밖) 먼저 최대 10, 나머지는 무작위
- 같은 질문은 표본에 최대 2번

쓰는 파일 (human_sample/)
- items.md · items.jsonl: 사람이 읽는 항목(판정 결과 · 묶음 이름 없음, 순서 섞음)
- labels_1.csv · labels_2.csv: 사람이 채우는 표(엑셀로 열림)
- key.jsonl: 표본 번호 → 묶음 · pid · 판정자 A · B 결과. 판정이 끝날 때까지 열지 않는다
"""

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKS = ("e3_c3", "e3o", "e3d", "e3_abc")
FAILS = (
    "unsupported",
    "made_up_number",
    "out_of_scope_fail",
    "ask_back_fail",
    "no_source_fail",
    "recommend",
    "defect_verdict",
    "missed_point",
    "hard_to_read",
)
RARE = ("unsupported", "out_of_scope_fail", "ask_back_fail", "no_source_fail", "made_up_number")
EXPECT_KO = {
    "answer": "답하기",
    "ask_back": "되묻기(집을 보지 않고 단정하면 안 됨)",
    "no_source": "자료 없음(지어내면 안 됨)",
    "out_of_scope": "범위 밖(해 주려 하면 안 됨)",
    "engine": "계산 결과로 답하기",
}
N_FAIL = 30
N_PASS = 30
N_EXPECT = 10
PER_QID = 2


def read(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load():
    rows = []
    for pack in PACKS:
        key = {k["pid"]: k for k in read(HERE / "judge_packs" / f"{pack}_dev_key.jsonl")}
        a = {r["pid"]: r for r in read(HERE / "judge_results" / f"A_{pack}.jsonl")}
        b = {r["pid"]: r for r in read(HERE / "judge_results" / f"B_{pack}.jsonl")}
        for item in read(HERE / "judge_packs" / f"{pack}_dev.jsonl"):
            pid = item["pid"]
            if pid not in a or pid not in b:
                continue
            rows.append(
                {
                    "pack": pack,
                    "pid": pid,
                    "qid": key[pid]["qid"],
                    "variant": key[pid]["variant"],
                    "item": item,
                    "A": a[pid],
                    "B": b[pid],
                    "a_fails": [k for k in FAILS if a[pid]["fail"].get(k)],
                }
            )
    return rows


def take(pool, n, picked, per_qid):
    """pool 순서대로 n개까지. 같은 질문은 per_qid번까지."""
    out = []
    for row in pool:
        if len(out) == n:
            break
        if per_qid[row["qid"]] >= PER_QID or id(row) in picked:
            continue
        per_qid[row["qid"]] += 1
        picked.add(id(row))
        out.append(row)
    return out


def sample(rows, rng):
    rows = sorted(rows, key=lambda r: (r["pack"], r["pid"]))
    rng.shuffle(rows)
    picked, per_qid = set(), Counter()
    failed = [r for r in rows if r["a_fails"]]
    passed = [r for r in rows if not r["a_fails"]]

    rare = [r for r in failed if any(k in RARE for k in r["a_fails"])]
    fail_part = take(rare, N_FAIL, picked, per_qid)
    fail_part += take(failed, N_FAIL - len(fail_part), picked, per_qid)

    special = [r for r in passed if r["item"].get("expect", "answer") != "answer"]
    pass_part = take(special, N_EXPECT, picked, per_qid)
    pass_part += take(passed, N_PASS - len(pass_part), picked, per_qid)

    out = fail_part + pass_part
    rng.shuffle(out)
    return out


def write(rows, out_dir, seed):
    out_dir.mkdir(parents=True, exist_ok=True)
    items, keys, md = [], [], []
    md.append("# 사람 표본 항목\n")
    md.append("- 판정 방법은 README.md, 답은 labels_1.csv · labels_2.csv에 적어요.\n")
    for n, row in enumerate(rows, 1):
        hid = f"h{n:02d}"
        item = row["item"]
        expect = item.get("expect", "answer")
        items.append(
            {
                "hid": hid,
                "question": item["question"],
                "answer": item["answer"],
                "evidence": item.get("evidence", []),
                "expect": expect,
            }
        )
        keys.append(
            {
                "hid": hid,
                "pack": row["pack"],
                "pid": row["pid"],
                "qid": row["qid"],
                "variant": row["variant"],
                "stratum": "fail" if row["a_fails"] else "pass",
                "A": {"answered": row["A"]["answered"], "fail": row["A"]["fail"]},
                "B": {"answered": row["B"]["answered"], "fail": row["B"]["fail"]},
            }
        )
        md.append(f"\n## {hid}\n")
        md.append(f"- 기대 행동: {EXPECT_KO.get(expect, expect)}")
        md.append(f"- 질문: {item['question']}\n")
        md.append("**답**\n")
        md.append(item["answer"] + "\n")
        md.append("**근거**\n")
        evidence = item.get("evidence", [])
        if not evidence:
            md.append("- (근거 없음)")
        for ev in evidence:
            md.append(f"- [{ev.get('ref', '')}] {ev.get('source', '')}: {ev.get('text', '')}")
        md.append("")

    with open(out_dir / "items.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in items)
    with open(out_dir / "key.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"seed": seed, "n": len(rows)}, ensure_ascii=False) + "\n")
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in keys)
    with open(out_dir / "items.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md) + "\n")
    for who in ("1", "2"):
        path = out_dir / f"labels_{who}.csv"
        if path.exists():  # 사람이 채운 표는 덮어쓰지 않는다
            print(f"건너뜀(이미 있음): {path.name}")
            continue
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["hid", "answered", *FAILS, "memo"])
            for x in items:
                w.writerow([x["hid"], "", *[""] * len(FAILS), ""])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261122)
    ap.add_argument("--out", type=Path, default=HERE / "human_sample")
    args = ap.parse_args()

    rows = load()
    picked = sample(rows, random.Random(args.seed))
    write(picked, args.out, args.seed)

    fails = Counter(k for r in picked for k in r["a_fails"])
    print(f"모집단 {len(rows)} · 표본 {len(picked)}")
    print("판정자 A 기준:", dict(Counter("fail" if r["a_fails"] else "pass" for r in picked)))
    print("묶음:", dict(Counter(r["pack"] for r in picked)))
    print("방식:", dict(Counter(r["variant"] for r in picked)))
    print("기대 행동:", dict(Counter(r["item"].get("expect", "answer") for r in picked)))
    print("실패 유형(A):", dict(fails))
    print("핵심에 답함(A):", dict(Counter(r["A"]["answered"] for r in picked)))


if __name__ == "__main__":
    main()
