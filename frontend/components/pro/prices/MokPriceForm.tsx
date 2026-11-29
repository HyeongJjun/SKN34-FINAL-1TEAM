"use client";
// 목공 단가(이슈 4): 도배 단가(PriceForm)와 같은 모양 · 같은 흐름. 줄은 목공 표준 행(calc.estimate.PRICE_ROWS['mokgong']).
// 줄마다 받는 법(단가 · 다른 줄에 포함 · 빼기)을 골라요. '빼기' 줄이 고객 집 표준견적서에 있으면 그 집에는 가견적을 보이지 않아요.
// 아래 예시 가견적 · 줄 금액은 계산 엔진 값이에요: 저장한 값 그대로일 때만 보이고, 바꾼 줄은 '수량 × 단가' 식만 보여요.
// 저장 → POST /vendor/prices/mokgong/confirm {base_version, lines}(멱등 키). 본 판이 아니면 409(다른 곳에서 먼저 저장).
import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Main, PageHead } from "@/components/site/Frame";
import { BottomBar } from "@/components/ui/BottomBar";
import { Button } from "@/components/ui/Button";
import { Field, SelectField } from "@/components/ui/Field";
import { Icon } from "@/components/ui/Icon";
import { Notice } from "@/components/ui/Notice";
import { Segmented } from "@/components/ui/Segmented";
import { useToast } from "@/components/ui/Toast";
import type { PricesMok } from "@/lib/api/vendor";
import { ApiError, errorText } from "@/lib/backend/client";
import { decText, numText, won } from "@/lib/format";
import { newKey, send } from "../send";
import { PRICE_UNIT } from "../text";
import { Small } from "../ui/parts";
import s from "./prices.module.css";

type Mode = "price" | "included" | "excluded";
type Line = { mode: Mode; price: string; included_in: string | null };
const MODES: { value: Mode; label: string }[] = [{ value: "price", label: "단가" }, { value: "included", label: "다른 줄에 포함" }, { value: "excluded", label: "빼기" }];
const digits = (v: string) => v.replace(/\D/g, "").slice(0, 9);
const HOME = "32평 아파트(몰딩 · 걸레받이)";

export function MokPriceForm({ prices, taxKind }: { prices: PricesMok; taxKind: string }) {
  const router = useRouter();
  const toast = useToast();
  const saved = prices.confirmed;
  const stored = useMemo(() => new Map((saved?.lines ?? []).map((l) => [l.key, l])), [saved]);
  const example = useMemo(() => new Map((saved?.example.lines ?? []).map((l) => [l.price_key, l])), [saved]);
  const modeOf = (key: string): Mode => {
    const l = stored.get(key);
    if (!l) return "price";
    return (l.mode as Mode | null) ?? (l.included_in ? "included" : l.unit_price != null ? "price" : "excluded");
  };
  const init = useMemo(() => Object.fromEntries(prices.rows.map((r) => {
    const l = stored.get(r.key);
    return [r.key, { mode: modeOf(r.key), price: l?.unit_price != null ? String(l.unit_price) : "", included_in: l?.included_in ?? null }];
  })) as Record<string, Line>, [prices.rows, stored]);
  const [lines, setLines] = useState<Record<string, Line>>(init);
  const [err, setErr] = useState<Record<string, string | undefined>>({});
  const [busy, setBusy] = useState(false);
  const [idem] = useState(newKey);
  const simplified = taxKind === "simplified";
  const set = (key: string, patch: Partial<Line>) => { setLines((x) => ({ ...x, [key]: { ...x[key], ...patch } })); setErr((e) => ({ ...e, [key]: undefined, form: undefined })); };
  const changed = (key: string) => {
    const l = lines[key];
    const o = stored.get(key);
    return l.mode !== modeOf(key) || (l.mode === "price" && l.price !== (o?.unit_price != null ? String(o.unit_price) : "")) || (l.mode === "included" && l.included_in !== (o?.included_in ?? null));
  };
  const anyChanged = !saved || prices.rows.some((r) => changed(r.key));
  const priceRows = prices.rows.filter((r) => lines[r.key].mode === "price");
  const nameOf = (key: string | null) => prices.rows.find((x) => x.key === key)?.name ?? "다른 줄";

  function check(): boolean {
    const e: Record<string, string> = {};
    for (const r of prices.rows) {
      const l = lines[r.key];
      if (l.mode === "price" && !(Number(l.price) > 0)) e[r.key] = "단가를 넣어 주세요";
      if (l.mode === "included" && (!l.included_in || lines[l.included_in]?.mode !== "price")) e[r.key] = "포함할 줄을 골라 주세요(단가를 넣은 줄만)";
    }
    if (!Object.keys(e).length && !priceRows.length) e.form = "단가를 하나 이상 넣어 주세요.";
    setErr(e);
    const first = prices.rows.find((r) => e[r.key]);
    if (first) document.getElementById(`price-${first.key}`)?.focus();
    return !Object.keys(e).length;
  }
  async function save() {
    if (busy || !check()) return;
    setBusy(true);
    try {
      await send("POST", "/vendor/prices/mokgong/confirm", {
        base_version: saved?.version ?? 0,
        lines: prices.rows.map((r) => { const l = lines[r.key]; return { key: r.key, mode: l.mode, unit_price: l.mode === "price" ? Number(l.price) : null, included_in: l.mode === "included" ? l.included_in : null }; }),
      }, { idem });
      toast.show("목공 단가를 확인하고 저장했어요. 고객 가견적에 바로 써요.");
      router.refresh();
    } catch (e) {
      if (e instanceof ApiError && e.code === "stale") { setErr({ form: "다른 곳에서 먼저 저장했어요. 새로 불러왔으니 다시 확인해 주세요." }); router.refresh(); }
      else if (e instanceof ApiError && e.fields?.length) {
        const got: Record<string, string> = {};
        e.fields.forEach((f) => { const k = String(f.loc[f.loc.length - 1] ?? "form"); got[prices.rows.find((r) => r.key === k) ? k : "form"] ??= f.msg; });
        setErr(got);
      } else setErr({ form: errorText(e) });
    } finally {
      setBusy(false);
    }
  }

  const hasErr = Object.values(err).some(Boolean);
  const total = !anyChanged && !hasErr && saved ? won(saved.example.total) : hasErr ? "빈 칸을 고치면 보여요" : "저장하면 다시 계산해요";

  return (
    <>
      <Main>
        <PageHead
          title="목공 단가"
          crumbs={[{ label: "업체 정보", href: "/vendor/profile" }, { label: "목공 단가" }]}
          desc={simplified ? "받을 금액 그대로 원 단위로 넣어요 · 간이과세라 부가세를 따로 붙이지 않아요" : "부가세 빼고 원 단위로 넣어요 · 고객에게는 집마다 업체 단가 × 믿집 수량으로 보여요"}
        />
        {!saved ? <Notice tone="info">목공 단가를 넣고 확인하면 목공 고객에게 가견적이 보여요. 확인 전에는 고객에게 보이지 않아요.</Notice> : null}
        <div className={s.box}>
          <div className={s.head} aria-hidden="true"><span>줄</span><span>받는 법</span><span>단가(원)</span><span className={s.r}>{HOME}이면</span></div>
          <ul className={s.rows} aria-label="목공 단가 줄">
            {prices.rows.map((r) => {
              const l = lines[r.key];
              const e = err[r.key];
              const unitText = PRICE_UNIT[r.key] ?? `${r.unit}당`;
              const ex = example.get(r.key);
              return (
                <li key={r.key} className={`${s.row} ${e ? s.bad : ""}`}>
                  <div className={s.cName}>
                    <span className={s.nm}><b>{r.name}</b><span>{unitText}</span></span>
                  </div>
                  <div className={s.cMode}><Segmented legend={`${r.name} 받는 법`} hideLegend full options={MODES} value={l.mode} onChange={(v) => { const m = v as Mode; set(r.key, { mode: m, included_in: m === "included" ? l.included_in ?? priceRows.find((x) => x.key !== r.key)?.key ?? null : l.included_in }); }} /></div>
                  <div className={s.cPrice}>
                    {l.mode === "price" ? (
                      <Field
                        id={`price-${r.key}`}
                        label={`${r.name} 단가 · ${unitText}`}
                        hideLabel
                        unit="원"
                        num
                        inputMode="numeric"
                        placeholder="단가를 넣어 주세요"
                        value={l.price ? Number(l.price).toLocaleString("ko-KR") : ""}
                        error={e ?? null}
                        onChange={(ev) => set(r.key, { price: digits(ev.target.value) })}
                      />
                    ) : l.mode === "included" ? (
                      <SelectField
                        id={`price-${r.key}`}
                        label={`${r.name} · 어느 줄에 포함`}
                        hideLabel
                        options={[{ value: "", label: "포함할 줄 고르기" }, ...priceRows.filter((x) => x.key !== r.key).map((x) => ({ value: x.key, label: `→ ${x.name}` }))]}
                        value={l.included_in ?? ""}
                        error={e}
                        onChange={(ev) => set(r.key, { included_in: ev.target.value || null })}
                      />
                    ) : <span className={s.dash}>—</span>}
                  </div>
                  <div className={`${s.cAmt} mj-num`}>
                    <span className={s.amtLabel}>{HOME}이면</span>
                    {l.mode === "excluded" ? <span className={s.mute}>이 일이 든 집에는 가견적을 보이지 않아요</span>
                      : l.mode === "included" ? <span className={s.mute}>{l.included_in ? `${nameOf(l.included_in)}에 포함` : "—"}</span>
                      : !saved ? <span className={s.mute}>{l.price ? "저장하면 계산해요" : "—"}</span>
                      : !ex ? <span className={s.mute}>예시 집에는 없는 일이에요</span>
                      : changed(r.key) || !l.price ? <span className={s.mute}>{l.price ? `${decText(String(ex.qty))}${ex.unit} × ${numText(Number(l.price))}원` : "—"}</span>
                      : <b>{numText(ex.amount)}</b>}
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
        {err.form ? <p className={s.err} role="alert"><Icon name="error" size={16} />{err.form}</p> : null}
        <Small>수량(㎡ · 개 · m)은 믿집이 집마다 계산해요. 바꾼 줄의 금액과 아래 가견적은 저장하면 다시 계산해서 보여요.</Small>
      </Main>
      <BottomBar summary={{ label: `${HOME} 가견적 · ${simplified ? "받을 금액" : "부가세 포함"}`, value: total }} note="저장하면 고객에게 바로 보여요. 이미 요청한 고객 값은 그대로예요.">
        <Button size="lg" block onClick={() => void save()} busy={busy}>{busy ? "저장하는 중" : "확인하고 저장"}</Button>
      </BottomBar>
    </>
  );
}
