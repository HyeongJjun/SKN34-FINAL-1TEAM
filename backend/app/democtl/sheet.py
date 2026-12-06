"""시연 업체 양식 견적서(엑셀): 실측 견적서 · 최종견적서를 업체가 적은 금액과 맞게 만든다.

- 공급가 · 부가세 · 합계는 계산 엔진(calc.common.from_entered) 값 그대로라 화면 금액과 같다.
- 줄 금액은 시연 값: 공정별 품목 비율로 나누고, 끝 줄(공과잡비)이 남은 금액을 받아 줄 합계 = 공급가.
- 외부 라이브러리 없이 xlsx(Office Open XML)를 zip으로 직접 쓴다.
"""

import io
import zipfile
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from html import escape

from app.calc.common import Money, from_entered, won

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TRADE_NAME = {"dobae": "도배", "mokgong": "목공", "floor": "마루", "tile": "타일"}
# 공정별 품목: (품목, 규격, 단위, 수량, 공급가 중 비율). 끝에 '공과잡비 · 운반' 한 줄이 남은 금액을 받는다
ITEMS: dict[str, tuple[tuple[str, str, str, int, str], ...]] = {
    "dobae": (
        ("기존 벽지 철거", "벽 · 천장", "식", 1, "0.07"),
        ("초배", "부직포 초배지", "롤", 10, "0.10"),
        ("벽지", "LX 디아망 실크", "롤", 28, "0.33"),
        ("도배 시공", "도배공 노임", "품", 6, "0.36"),
        ("폐기물 처리", "철거 벽지", "식", 1, "0.05"),
    ),
    "mokgong": (
        ("기존 몰딩 · 걸레받이 철거", "", "식", 1, "0.08"),
        ("천장 몰딩", "영림 평몰딩 40mm", "m", 95, "0.20"),
        ("걸레받이", "영림 걸레받이 60mm", "m", 80, "0.15"),
        ("목공 시공", "목공 노임", "품", 3, "0.42"),
        ("폐기물 처리", "철거 몰딩", "식", 1, "0.05"),
    ),
    "floor": (
        ("기존 마루 철거", "", "㎡", 70, "0.10"),
        ("강마루", "동화 진 그랜드", "㎡", 70, "0.45"),
        ("마루 시공", "마루공 노임", "㎡", 70, "0.28"),
        ("걸레받이", "PVC 60mm", "m", 80, "0.06"),
        ("폐기물 처리", "철거 마루", "식", 1, "0.05"),
    ),
    "tile": (
        ("기존 타일 철거", "욕실 벽 · 바닥", "식", 1, "0.12"),
        ("벽 타일", "300×600 포세린", "㎡", 25, "0.30"),
        ("바닥 타일", "300×300 논슬립", "㎡", 5, "0.08"),
        ("타일 시공", "타일공 노임", "품", 3, "0.35"),
        ("폐기물 처리", "철거 타일", "식", 1, "0.06"),
    ),
}
EXTRA = {  # 최종견적서에서 실측 견적서보다 늘어난 만큼의 줄 이름
    "dobae": "곰팡이 벽 보수 (현장 추가)",
    "mokgong": "문틀 보강 (현장 추가)",
    "floor": "바닥 수평 보수 (현장 추가)",
    "tile": "줄눈 추가 (현장 추가)",
}
VAT_WORD = {"included": "부가세 포함", "excluded": "부가세 별도", "exempt": "면세"}


def money_for(amount: int, vat_mode: str, simplified: bool) -> Money:
    """견적서 합계 칸: 실측 견적서 저장(quote.service._money)과 같은 규칙으로 계산 엔진을 부른다.
    간이과세 업체는 부가세를 따로 붙이지 않아 적은 금액이 곧 합계다."""
    if simplified:
        return from_entered(amount, "included", rate=Decimal(0))
    return from_entered(amount, vat_mode)


@dataclass(frozen=True)
class Line:
    name: str
    spec: str
    unit: str
    qty: int
    price: int  # 단가
    amount: int


def lines(trade: str, supply: int) -> list[Line]:
    """공급가를 공정 품목 줄로 나눈다. 단가는 100원 단위, 끝 줄이 나머지를 받아 합계 = 공급가"""
    out: list[Line] = []
    for name, spec, unit, qty, share in ITEMS.get(trade, ITEMS["dobae"]):
        price = won(Decimal(supply) * Decimal(share) / qty / 100) * 100
        out.append(Line(name, spec, unit, qty, price, price * qty))
    rest = supply - sum(x.amount for x in out)
    out.append(Line("공과잡비 · 운반", "", "식", 1, rest, rest))
    return out


def final_lines(trade: str, base_supply: int, supply: int) -> list[Line]:
    """최종견적서 줄: 실측 견적서 줄 + 달라진 만큼 한 줄(늘면 현장 추가, 줄면 조정)"""
    out = lines(trade, base_supply)
    diff = supply - base_supply
    if diff:
        name = EXTRA.get(trade, "현장 추가") if diff > 0 else "금액 조정"
        out.append(Line(name, "", "식", 1, diff, diff))
    return out


def _col(i: int) -> str:
    return "ABCDEFG"[i]


def _cell(ref: str, value: str | int | None, style: int) -> str:
    if value is None or value == "":
        return f'<c r="{ref}" s="{style}"/>'
    if isinstance(value, int):
        return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'
    text = escape(value, quote=False)
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


# 칸 모양 번호 (styles.xml의 cellXfs 순서)
PLAIN, TITLE, HEAD, TEXT, NUM, SUM_LABEL, SUM_NUM, NOTE, LABEL = range(9)
STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0"/></numFmts>
<fonts count="4">
<font><sz val="10"/><name val="맑은 고딕"/><family val="2"/></font>
<font><b/><sz val="18"/><name val="맑은 고딕"/><family val="2"/></font>
<font><b/><sz val="10"/><name val="맑은 고딕"/><family val="2"/></font>
<font><sz val="9"/><color rgb="FF666666"/><name val="맑은 고딕"/><family val="2"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFEEF2F7"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"/><right style="thin"/><top style="thin"/><bottom style="thin"/><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="9">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>
<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center"/></xf>
<xf numFmtId="164" fontId="2" fillId="2" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""
WIDTHS = (6, 26, 20, 8, 7, 13, 15)


def sheet(
    *,
    title: str,
    vendor: str,
    site: str,
    trade: str,
    written_on: date,
    period: str,
    rows: list[Line],
    money: Money,
    vat_mode: str,
    simplified: bool,
    notes: list[str],
) -> bytes:
    """견적서 한 장(xlsx 바이트). 줄 합계는 money.supply와 같아야 한다"""
    if sum(x.amount for x in rows) != money.supply:
        raise ValueError("견적서 줄 합계가 공급가와 달라요")
    grid: list[list[tuple[str | int | None, int]]] = [
        [(title, TITLE)],
        [],
        [("", PLAIN), ("업체", LABEL), (vendor, PLAIN)],
        [("", PLAIN), ("현장", LABEL), (site, PLAIN)],
        [("", PLAIN), ("공사", LABEL), (TRADE_NAME.get(trade, trade), PLAIN)],
        [("", PLAIN), ("작성일", LABEL), (written_on.strftime("%Y. %m. %d."), PLAIN)],
        [("", PLAIN), ("공사 기간", LABEL), (period, PLAIN)],
        [],
        [(h, HEAD) for h in ("번호", "품목", "규격", "수량", "단위", "단가", "금액")],
    ]
    for i, x in enumerate(rows, 1):
        grid.append(
            [
                (i, NUM),
                (x.name, TEXT),
                (x.spec, TEXT),
                (x.qty, NUM),
                (x.unit, TEXT),
                (x.price, NUM),
                (x.amount, NUM),
            ]
        )
    grid.append([])
    vat_label = "부가세 (간이과세)" if simplified else "부가세 (10%)"
    tail = (("공급가액", money.supply), (vat_label, money.vat), ("합계", money.total))
    for label, value in tail:
        grid.append([("", PLAIN)] * 5 + [(label, SUM_LABEL), (value, SUM_NUM)])
    grid.append([])
    vat_note = (
        "간이과세 업체라 부가세를 따로 붙이지 않아요."
        if simplified
        else f"합계는 {VAT_WORD.get(vat_mode, '')} 금액이에요."
    )
    grid.append([("", PLAIN), (f"· {vat_note}", NOTE)])
    for n in notes:
        grid.append([("", PLAIN), (f"· {n}", NOTE)])
    grid.append([("", PLAIN), ("· 믿집 시연용 견적서예요. 실제 업체 문서가 아니에요.", NOTE)])

    body = []
    for r, row in enumerate(grid, 1):
        cells = "".join(_cell(f"{_col(c)}{r}", v, s) for c, (v, s) in enumerate(row))
        height = ' ht="30" customHeight="1"' if r == 1 else ""
        body.append(f'<row r="{r}"{height}>{cells}</row>')
    cols = "".join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(WIDTHS, 1)
    )
    ws = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
        '<sheetViews><sheetView workbookViewId="0" showGridLines="0"/></sheetViews>'
        f"<cols>{cols}</cols><sheetData>{''.join(body)}</sheetData>"
        '<mergeCells count="1"><mergeCell ref="A1:G1"/></mergeCells>'
        '<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/>'
        '<pageSetup paperSize="9" orientation="portrait" fitToWidth="1" fitToHeight="0"/>'
        "</worksheet>"
    )
    name = escape(title, quote=False)
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets><sheet name="{name}" sheetId="1" r:id="rId1"/></sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            "</Relationships>"
        ),
        "xl/worksheets/sheet1.xml": ws,
        "xl/styles.xml": STYLES,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, text in files.items():
            z.writestr(path, text.encode("utf-8"))
    return buf.getvalue()
