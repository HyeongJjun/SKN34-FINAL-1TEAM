import re, pathlib
here = pathlib.Path(__file__).resolve().parent.parent
src = (here / "panel.html").read_text(encoding="utf-8")
head, body = src.split("</head>", 1)
extra = """<style>
.eb{font-size:12px;font-weight:700;color:var(--mj-text-sub);margin:14px 0 6px}
.mini{display:flex;gap:8px;font-size:12px;color:var(--mj-text-sub);padding:3px 0}.mini span{color:var(--mj-ok);font-weight:800;width:10px}.mini em{margin-left:auto;font-style:normal;color:var(--mj-text-mute);white-space:nowrap}
.mini.l span{color:var(--mj-text-mute)}
.mx{width:100%;border-collapse:collapse;margin-top:12px;font-size:12px}
.mx th{font-size:11px;font-weight:500;color:var(--mj-text-mute);padding:0 0 6px;text-align:center}
.mx td{text-align:center;padding:6px 0 0}.mx td:first-child{text-align:left;width:40px}
.mx i{display:inline-block;width:14px;height:14px;border-radius:50%;border:2px solid var(--mj-line-control,#d1d5db);background:#fff}
.mx i.d{background:var(--mj-ok);border-color:var(--mj-ok)}.mx i.n{border-color:var(--mj-primary);box-shadow:0 0 0 3px var(--mj-primary-weak);background:var(--mj-primary)}
.mx tr.note td{padding:2px 0 8px;text-align:left;color:var(--mj-text-sub);border-bottom:1px solid var(--mj-line)}
.mx tr.sel td{background:#fff}
.todo-card{margin-top:14px;background:#fff;border:1.5px solid var(--mj-primary);border-radius:14px;padding:12px 14px}
.todo-card small{font-size:12px;color:var(--mj-primary);font-weight:700}.todo-card>b{display:block;font-size:16px;margin:2px 0}.todo-card>span{font-size:12px;color:var(--mj-text-sub)}
.feed{background:#fff;border:1px solid var(--mj-line);border-radius:12px;padding:4px 12px}
.feed div{display:flex;align-items:center;gap:6px;font-size:12px;padding:7px 0;border-top:1px solid var(--mj-line-soft);color:var(--mj-text-sub)}.feed div:first-child{border-top:0}
.feed b{color:var(--mj-text)}.feed em{margin-left:auto;font-style:normal;color:var(--mj-text-mute);white-space:nowrap}
.dot2{width:8px;height:8px;border-radius:50%;background:var(--mj-ok);flex:none}.dot2.j{background:var(--mj-primary)}
.feed .more{justify-content:center;color:var(--mj-link,#1d4ed8);font-weight:600}
.chips{display:flex;gap:6px;margin-top:12px}.chips span{flex:1;text-align:center;height:40px;display:flex;align-items:center;justify-content:center;gap:4px;border:1px solid var(--mj-line);border-radius:999px;background:#fff;font-size:13px;font-weight:600}
.chips span small{font-size:11px;color:var(--mj-text-mute);font-weight:500}.chips span.on{border-color:var(--mj-text);background:var(--mj-text);color:#fff}.chips span.on small{color:#d1d5db}
.cal{margin-top:12px;background:#fff;border:1px solid var(--mj-line);border-radius:12px;padding:10px 12px}
.ch span{text-align:center}
.ch,.cr{display:grid;grid-template-columns:40px 1fr 1fr 1fr 1fr 1fr;font-size:11px;color:var(--mj-text-mute)}
.cr{grid-template-columns:40px 1fr;margin-top:8px;align-items:center}.cr b{font-size:12px;color:var(--mj-text)}
.cr div{height:22px;background:repeating-linear-gradient(90deg,var(--mj-fill) 0 calc(20% - 1px),#fff calc(20% - 1px) 20%);border-radius:4px;position:relative}
.cr em{position:absolute;top:3px;bottom:3px;border-radius:4px;background:var(--mj-primary)}
.cr em.pl{background:repeating-linear-gradient(45deg,#bfdbfe 0 4px,#eff6ff 4px 8px);border:1px dashed #93c5fd}
.cr i{position:absolute;top:-2px;bottom:-2px;width:2px}
.cr i.today{background:#ef4444}.cr i.vm{width:10px;height:10px;top:6px;transform:rotate(45deg);background:var(--mj-ok)}.cr i.hol{background:#f97316;width:3px}
.lg{display:flex;gap:6px;align-items:center;font-size:11px;color:var(--mj-text-mute);margin:10px 0 0}.lg span{width:12px;height:8px;border-radius:2px;display:inline-block}
.lg .k1{background:repeating-linear-gradient(45deg,#bfdbfe 0 3px,#eff6ff 3px 6px)}.lg .k1.on{background:var(--mj-primary)}.lg .k2{background:var(--mj-ok);width:8px;transform:rotate(45deg)}.lg .k3{background:#ef4444;width:3px}.lg .k4{background:#f97316;width:3px}
.vtag{position:absolute;left:980px;top:96px;font-size:13px;font-weight:800;color:var(--mj-primary)}
</style></head>"""
secs = {m: re.search(rf'<section class="m" id="{m}">(.*?)</section>', body, re.S).group(1) for m in ("m1", "m3")}
asides = dict(re.findall(r"<!--@(\w+)-->\s*(<aside.*?</aside>)", (here / "gen/asides.html").read_text(encoding="utf-8"), re.S))
names = {"a": "A안 · 단계 타임라인", "b": "B안 · 공정 × 단계 표", "c": "C안 · 할 일 카드 + 지난 일", "d": "D안 · 공정 칩 + 공정별 타임라인", "e": "E안 · 달력(일정) 중심"}
out = []
for v in "abcde":
    for m in ("1", "3"):
        s = secs["m" + m]
        if v != "a":
            s = re.sub(r"<aside.*?</aside>", lambda _: asides[v + m], s, flags=re.S)
        out.append(f'<section class="m" id="{v}{m}"><span class="vtag">{names[v]}</span>{s}</section>')
pre = body.split('<section class="m" id="m1">')[0]
(here / "variants.html").write_text(head + extra + pre + "\n".join(out) + '<span class="tag">시안 · 숫자는 예시</span></body></html>', encoding="utf-8", newline="")
print("ok", len(out))
