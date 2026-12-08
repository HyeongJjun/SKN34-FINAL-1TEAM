// HTML 장을 도형 목록(JSON)으로 뽑는다. topptx.py가 headless Chrome에 넣어 돌린다.
(function () {
  const out = { boxes: [], texts: [], lines: [], imgs: [] };
  const col = (c) => { const m = (c || "").match(/[\d.]+/g); return m ? [+m[0], +m[1], +m[2], m.length > 3 ? +m[3] : 1] : null; };
  const opa = (el) => { let o = 1; while (el && el.nodeType === 1) { o *= parseFloat(getComputedStyle(el).opacity); el = el.parentElement; } return o; };
  const isInline = (el) => getComputedStyle(el).display === "inline";
  const directText = (el) => [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());

  function textRoot(el) {
    const chars = [];
    const walk = (node) => {
      for (const n of node.childNodes) {
        if (n.nodeType === 3) {
          const t = n.textContent, p = n.parentElement, cs = getComputedStyle(p), o = opa(p);
          for (let i = 0; i < t.length; i++) {
            const rg = document.createRange(); rg.setStart(n, i); rg.setEnd(n, i + 1);
            const r = rg.getClientRects()[0];
            if (!r || r.width < 0.5) continue;
            chars.push({ c: t[i] === "\n" ? " " : t[i], x: r.left, y: r.top, r: r.right, b: r.bottom,
              s: parseFloat(cs.fontSize), w: parseInt(cs.fontWeight), col: col(cs.color), o });
          }
        } else if (n.nodeType === 1) {
          if (n.tagName === "BR") { chars.push({ br: true }); continue; }
          if (isInline(n)) walk(n);
        }
      }
    };
    walk(el);
    const lines = []; let cur = null;
    for (const ch of chars) {
      if (ch.br) { cur = null; continue; }
      if (!cur || ch.y > cur.y + ch.s * 0.5) { cur = { y: ch.y, chars: [] }; lines.push(cur); }
      cur.chars.push(ch);
    }
    const L = lines.map((ln) => {
      let cs = ln.chars; while (cs.length && cs[0].c === " ") cs = cs.slice(1);
      while (cs.length && cs[cs.length - 1].c === " ") cs = cs.slice(0, -1);
      return cs;
    }).filter((cs) => cs.length);
    if (!L.length) return;
    const all = L.flat();
    const x = Math.min(...all.map((c) => c.x)), r = Math.max(...all.map((c) => c.r));
    const y = Math.min(...all.map((c) => c.y)), b = Math.max(...all.map((c) => c.b));
    const runs = L.map((cs) => {
      const rs = [];
      let prev = null;
      for (const c0 of cs) {
        // margin 같은 빈칸은 글에 없으니 공백으로 메움
        const gap = prev && c0.c !== " " && prev.c !== " " && c0.x - prev.r > prev.s * 0.2;
        const parts = gap ? [{ ...prev, c: " " }, c0] : [c0];
        prev = c0;
        for (const c of parts) {
        const k = [c.s, c.w >= 600, c.col.join(), c.o].join("|");
        const last = rs[rs.length - 1];
        if (last && last.k === k) last.t += c.c; else rs.push({ k, t: c.c, s: c.s, bold: c.w >= 600, col: c.col, o: c.o });
        }
      }
      return { x: Math.min(...cs.map((c) => c.x)), y: Math.min(...cs.map((c) => c.y)), b: Math.max(...cs.map((c) => c.b)), runs: rs };
    });
    out.texts.push({ x, y, w: r - x, h: b - y, align: getComputedStyle(el).textAlign, lines: runs });
  }

  for (const el of document.body.querySelectorAll("*")) {
    if (el.id === "__out" || el.tagName === "SCRIPT" || el.tagName === "BODY" || el.closest("svg")) continue;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden") continue;
    const R = el.getBoundingClientRect();
    if (R.width < 1 || R.height < 1) continue;
    const o = opa(el);
    if (el.tagName === "IMG") { out.imgs.push({ src: el.src, x: R.left, y: R.top, w: R.width, h: R.height }); continue; }
    const bg = col(cs.backgroundColor);
    const side = (s) => ({ w: parseFloat(cs[`border${s}Width`]), c: col(cs[`border${s}Color`]), st: cs[`border${s}Style`] });
    const bd = { t: side("Top"), r: side("Right"), b: side("Bottom"), l: side("Left") };
    const hasB = Object.values(bd).some((s) => s.w > 0 && s.st !== "none");
    if ((bg && bg[3] > 0) || hasB) out.boxes.push({ x: R.left, y: R.top, w: R.width, h: R.height, bg, bd, o, tag: el.className || el.tagName });
    if (directText(el) && !(isInline(el) && el.parentElement && (directText(el.parentElement) || isInline(el.parentElement)))) textRoot(el);
    else if (directText(el) && isInline(el)) { /* 부모 글에 포함 */ }
  }
  for (const s of document.querySelectorAll("svg")) {
    const S = s.getBoundingClientRect();
    for (const ln of s.querySelectorAll("line")) {
      const cs = getComputedStyle(ln);
      out.lines.push({ x1: S.left + +ln.getAttribute("x1"), y1: S.top + +ln.getAttribute("y1"),
        x2: S.left + +ln.getAttribute("x2"), y2: S.top + +ln.getAttribute("y2"),
        col: col(cs.stroke), w: parseFloat(cs.strokeWidth), arrow: !!ln.getAttribute("marker-end"),
        dash: cs.strokeDasharray !== "none" });
    }
    for (const t of s.querySelectorAll("text")) {
      const r = t.getBoundingClientRect(), cs = getComputedStyle(t);
      out.texts.push({ x: r.left, y: r.top, w: r.width, h: r.height, align: "left",
        lines: [{ x: r.left, y: r.top, b: r.bottom, runs: [{ t: t.textContent, s: parseFloat(t.getAttribute("font-size")), bold: false, col: col(cs.fill), o: 1 }] }] });
    }
  }
  const pre = document.createElement("pre"); pre.id = "__out";
  pre.textContent = btoa(unescape(encodeURIComponent(JSON.stringify(out))));
  document.body.appendChild(pre);
})();
