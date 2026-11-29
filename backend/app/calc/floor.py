"""바닥 표준견적서와 예상 공정표. 바닥재는 장판 · 강마루 · 데코타일 중 하나다.

금액은 원 정수이고 반올림은 won() 한 곳에서만 한다. 면적은 소수 한 자리, 품은 0.5 단위로 올린다.
실측 전이라 까는 면적은 전용면적에서 가정 비율로 추정하고, 그 가정은 결과의 assumptions에 남긴다.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.calc.common import COUNTED, AreaBasis, Line, Step, half_days, half_up, m2, won

Kind = Literal["jangpan", "maru", "deco"]
KINDS: tuple[Kind, ...] = ("jangpan", "maru", "deco")
KIND_NAME: dict[str, str] = {"jangpan": "장판", "maru": "강마루", "deco": "데코타일"}


@dataclass(frozen=True)
class FloorPrices:
    """계산에 쓰는 기준 단가와 가정값 한 벌. refprice가 버전별로 만들어 넘긴다. 키는 바닥재(Kind)."""

    version: str
    lay: dict[str, int]  # 깔기 원/㎡ (재료 제외)
    mat: dict[str, int]  # 자재 원/㎡ (접착제 포함)
    mat_ratio: dict[str, Decimal]  # 자재 소요량 ㎡/㎡ (할증 포함)
    md: dict[str, Decimal]  # 내장공 품 인/㎡
    supply_per_exclusive: Decimal  # 공급 → 전용 환산 (가정값)
    floor_share: Decimal  # 까는 면적 = 전용면적 × 이 비율 (가정값)
    crew: int  # 하루 들어가는 내장공 수 (가정값)
    vat_rate: Decimal
    sources: dict[str, str]  # 줄 키 → 출처 문구


@dataclass(frozen=True)
class FloorInput:
    area_m2: Decimal
    area_basis: AreaBasis
    kind: Kind
    occupied: bool


@dataclass(frozen=True)
class FloorQuote:
    version: str
    kind: Kind
    floor_m2: Decimal
    lines: list[Line]
    subtotal: int
    vat: int
    total: int
    man_days: Decimal  # 내장공 품
    steps: list[Step]
    days: Decimal
    assumptions: list[str]


def _later(key: str, name: str, src: str) -> Line:
    return Line(key, name, None, "식", None, None, "after_visit", src, "none")


def quote(inp: FloorInput, p: FloorPrices) -> FloorQuote:
    if inp.area_m2 <= 0:
        raise ValueError("면적은 0보다 커야 해요")
    if inp.kind not in KINDS:
        raise ValueError("바닥재를 골라야 해요")
    k, src, name = inp.kind, p.sources, KIND_NAME[inp.kind]
    if inp.area_basis == "supply":
        exclusive = m2(inp.area_m2 / p.supply_per_exclusive)
    else:
        exclusive = inp.area_m2
    area = m2(exclusive * p.floor_share)
    mat = m2(area * p.mat_ratio[k])
    md = area * p.md[k]

    lines = [
        Line(k, f"{name} 깔기", area, "㎡", p.lay[k], won(area * p.lay[k]), "included", src[k]),
        Line(
            f"{k}_mat",
            f"{name} 자재",
            mat,
            "㎡",
            p.mat[k],
            won(mat * p.mat[k]),
            "included",
            src[f"{k}_mat"],
            "assumed",
        ),
        _later("remove_floor", "기존 바닥재 철거", src["none"]),
        _later("level", "바닥 수평 · 들뜬 곳 보수", src["none"]),
        _later("waste", "폐기물 처리", src["none"]),
    ]
    if inp.occupied:
        lines.append(_later("moving", "짐 이동 · 보양", src["none"]))

    subtotal = sum(ln.amount for ln in lines if ln.state in COUNTED and ln.amount is not None)
    vat = won(Decimal(subtotal) * p.vat_rate)

    steps = [Step("prep", "짐 정리 · 보양", 1)] if inp.occupied else []
    steps += [
        Step("remove", "철거 · 바탕 정리", 1),
        Step("lay", f"{name} 깔기", half_days(md, p.crew)),
    ]
    if k == "maru":
        steps.append(Step("cure", "접착제 굳히기 (걷지 않아요)", 2))
    steps.append(Step("finish", "정리 · 청소", 1))
    days = Decimal(sum(s.half_days for s in steps)) / 2

    assumptions = []
    if inp.area_basis == "supply":
        assumptions.append(f"전용면적은 공급면적 ÷ {p.supply_per_exclusive}로 환산했어요.")
    assumptions += [
        (
            f"까는 면적은 전용면적의 {int(p.floor_share * 100)}%로 잡았어요. "
            "욕실 · 현관 · 붙박이 가구 아래는 빼요. 실측 때 방마다 다시 재요."
        ),
        f"{name} 깔기는 표준 품(재료 제외)이고, 자재값은 공공 가격이 없어 팀 가정값이에요.",
        "기존 바닥재 철거 · 수평 보수는 지금 바닥을 봐야 알 수 있어 실측 후에 정해요.",
    ]
    if k == "maru":
        assumptions.append("강마루는 접착제가 굳는 하루 동안 걷지 않아요.")
    assumptions.append(f"하루 내장공 {p.crew}명이 들어가는 것으로 기간을 잡았어요.")

    return FloorQuote(
        version=p.version,
        kind=k,
        floor_m2=area,
        lines=lines,
        subtotal=subtotal,
        vat=vat,
        total=subtotal + vat,
        man_days=half_up(md),
        steps=steps,
        days=days,
        assumptions=assumptions,
    )
