"""국가법령정보 원문의 공개 미러(legalize-kr 법령, admrule-kr 행정규칙) Markdown을 앱 조각 형식으로 바꿔 수록 원문을 교체한다.

조각 형식: {id, d(문서ID), a(조문 표제), x(편장 경로), k(art|buchik|body), t(본문)}
- 조문 본문은 "제N조(제목) ① ..." 형태, 항과 호는 줄바꿈으로 구분(앱 기존 수록본과 같은 모양)
- 3,800자를 넘는 조문은 줄 단위로 나눠 "(1/2)"처럼 표시
- 내용이 같은 조문은 기존 조각 ID를 그대로 쓰고, 바뀌거나 빠진 조문은 개정 전 조각(legacy)으로 옮긴다

사용: python3 tools/mirror_import.py <교체 설정 JSON>  (설정 형식은 replace() 참고)
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus_tool as T

LIMIT = 3800
ART_KEY = re.compile(r"^(제\d+(?:-\d+)*조(?:의\d+)*)")


def front_matter(md):
    m = re.match(r"^---\n(.*?)\n---\n?", md, re.S)
    fm, body = (m.group(1), md[m.end():]) if m else ("", md)
    meta = {}
    for line in fm.split("\n"):
        mm = re.match(r"^([^\s:-][^:]*):\s*'?([^'\n]*)'?\s*$", line)
        if mm and mm.group(2):
            meta[mm.group(1).strip()] = mm.group(2).strip()
    return meta, body


def kdate(s):
    """2026-11-13 또는 2026.11.13 → 2026. 11. 13."""
    y, m, d = re.split(r"[-.]", s.strip().rstrip("."))[:3]
    return f"{int(y)}. {int(m)}. {int(d)}."


def _ann_dates(line):
    # <개정 2013.5.28, 2018.3.27> → <개정 2013. 5. 28., 2018. 3. 27.> (꺾쇠, 대괄호 주석 안의 날짜만)
    def fix(seg):
        return re.sub(r"(\d{4})\.(\d{1,2})\.(\d{1,2})\.?(?!\d)", lambda m: f"{m.group(1)}. {int(m.group(2))}. {int(m.group(3))}.", seg.group(0))
    return re.sub(r"<[^<>]*\d{4}\.\d{1,2}\.\d{1,2}[^<>]*>|\[[^\[\]]*\d{4}\.\d{1,2}\.\d{1,2}[^\[\]]*\]", fix, line)


def _quotes(line):
    out, open_ = [], True
    for ch in line:
        if ch == '"':
            out.append("“" if open_ else "”"); open_ = not open_
        else:
            out.append(ch)
    return "".join(out)


def circled(n):
    n = int(n)
    if 1 <= n <= 20: return chr(0x2460 + n - 1)
    if 21 <= n <= 35: return chr(0x3251 + n - 21)
    if 36 <= n <= 50: return chr(0x32B1 + n - 36)
    return f"<{n}>"


def clean(line):
    line = line.rstrip()
    line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
    # 미러는 ⑯ 이상의 항 번호를 "<16> <16>"처럼 적는다
    line = re.sub(r"^\s*<(\d{1,2})>\s*(?:<\1>\s*)?", lambda m: circled(m.group(1)) + " ", line)
    line = re.sub(r"<(\d{1,2})>", lambda m: circled(m.group(1)), line)  # 문장 안의 "<50>까지 생략" 같은 표기
    line = re.sub(r"\\([\\`*_{}\[\]()#+\-.!<>|~])", r"\1", line)
    line = line.strip().replace(" ", " ")
    return _ann_dates(_quotes(line))


def parse(md, adm=False):
    """미러 Markdown → (meta, 조문 목록, 부칙 목록). 조문: {label, key, path, lines}"""
    meta, body = front_matter(md)
    title = meta.get("제목") or meta.get("행정규칙명") or ""
    arts, buchik, stack, cur, in_b = [], [], [], None, False
    art_inline = re.compile(r"^(제\d+(?:-\d+)*조(?:의\d+)*)\s*\(([^)]*)\)\s*(.*)$")
    for raw in body.split("\n"):
        h = re.match(r"^(#{1,6})\s+(.+?)\s*$", raw)
        if h:
            lv, tx = len(h.group(1)), h.group(2).strip()
            if re.match(r"^부\s*칙", tx):
                in_b, cur = True, None; continue
            am = re.match(r"^(제\d+(?:-\d+)*조(?:의\d+)*)\s*(?:\(([^)]*)\))?\s*(.*)$", tx)
            if am and (lv >= 5 or re.match(r"^제\d+(?:-\d+)*조", tx)) and not re.match(r"^제\d+(?:-\d+)*[편장절관]", tx):
                key, ttl, rest = am.group(1), am.group(2), am.group(3)
                cur = {"key": key, "label": f"{key}({ttl})" if ttl else key, "path": " > ".join(t for _, t in stack), "lines": [], "deleted": (not ttl and "삭제" in rest)}
                if rest and ttl: cur["lines"].append(rest)
                arts.append(cur); continue
            if tx == title:
                continue
            stack = [(l, t) for l, t in stack if l < lv] + [(lv, tx)]
            cur = None; continue
        if in_b:
            bm = re.match(r"^\s*부\s*칙(?:\([^)]*\))?\s*<([^>]*)>", raw)
            if bm:
                cur = {"src": bm.group(1), "lines": []}; buchik.append(cur); continue
            if cur is not None: cur["lines"].append(raw)
            continue
        if adm:
            am = art_inline.match(raw.strip())
            if am:
                key, ttl, rest = am.groups()
                cur = {"key": key, "label": f"{key}({ttl})", "path": " > ".join(t for _, t in stack), "lines": [rest] if rest else [], "deleted": False}
                arts.append(cur); continue
        if cur is not None:
            cur["lines"].append(raw)
    for a in arts + buchik:
        a["lines"] = [c for c in (clean(l) for l in a["lines"]) if c]
    out = []
    for a in arts:
        txt = " ".join(a["lines"])
        if a["deleted"] or not txt.strip() or re.fullmatch(r"(<삭제[^>]*>|삭제\s*<[^>]*>|삭제)", txt.strip()):
            continue
        out.append(a)
    return meta, out, buchik


def split_chunks(label, path, kind, first, rest_lines):
    """조문 하나를 3,800자 이내 조각들로. first: 표제 뒤에 붙는 첫 줄(조문) 또는 None(부칙은 표제 다음 빈 줄)."""
    lines = ([f"{label} {first}"] if first is not None and kind == "art" else [label, ""] if kind == "buchik" else [label]) + rest_lines
    # 한 줄이 조각 한도를 넘으면 문장 경계에서 줄을 나눈다
    fixed = []
    for ln in lines:
        while len(ln) > LIMIT - 100:
            cut = ln.rfind(". ", 0, LIMIT - 100)
            if cut < LIMIT // 3: cut = ln.rfind(" ", 0, LIMIT - 100)
            if cut <= 0: break
            fixed.append(ln[:cut + 1]); ln = ln[cut + 1:].lstrip()
        fixed.append(ln)
    lines = fixed
    parts, buf, size = [], [], 0
    for ln in lines:
        if buf and size + len(ln) + 1 > LIMIT:
            parts.append(buf); buf, size = [], 0
        buf.append(ln); size += len(ln) + 1
    if buf: parts.append(buf)
    n = len(parts)
    return [{"a": label if n == 1 else f"{label} ({i}/{n})", "x": path, "k": kind, "t": "\n".join(p).strip("\n")} for i, p in enumerate(parts, 1)]


def build(meta, arts, buchik, *, doc_id, law_kind, keys=None, buchik_from=None, head, overrides=None, drop_buchik=()):
    chunks = [{"a": "머리말", "x": "", "k": "body", "t": head}]
    overrides = overrides or {}
    for a in arts:
        if keys is not None and a["key"] not in keys:
            continue
        if a["key"] in overrides:
            chunks.extend(overrides[a["key"]]); continue
        first, rest = (a["lines"][0], a["lines"][1:]) if a["lines"] else ("", [])
        chunks.extend(split_chunks(a["label"], a["path"], "art", first, rest))
    for b in buchik:
        m = re.match(r"\s*(?:[^제]*?)제\s*([\d-]+)\s*호\s*,\s*(\d{4}\.\s*\d{1,2}\.\s*\d{1,2})", b["src"])
        if not m:
            continue
        no, dt = m.group(1), m.group(2).replace(" ", "")
        if no in drop_buchik:
            continue
        y, mo, d = (int(v) for v in dt.split(".")[:3])
        if buchik_from and (y, mo, d) < buchik_from:
            continue
        label = f"부칙 <{law_kind} 제{no}호, {y}. {mo}. {d}.>" if law_kind else f"부칙 <제{no}호, {y}. {mo}. {d}.>"
        chunks.extend(split_chunks(label, "부칙", "buchik", None, b["lines"]))
    return chunks


NORM = lambda t: re.sub(r"[\s“”\"‘’'.,·ㆍ]", "", re.sub(r"<[^<>]*>|\[[^\[\]]*\]", "", t))


def assign_ids(doc_id, new, old_chunks, start):
    """같은 표제와 같은 내용이면 기존 ID를 쓴다. 나머지는 새 ID. 쓰이지 않은 기존 조각은 legacy로."""
    base = lambda a: re.sub(r" \(\d+/\d+\)$", "", a)
    def groups(cs):
        g = {}
        for c in cs:
            g.setdefault((c["k"], base(c["a"])), []).append(c)
        return g
    og, ng = groups(old_chunks), groups(new)
    swap = {}
    for key, ns in ng.items():
        os_ = og.get(key)
        if os_ and (len(ns) > 1 or len(os_) > 1) and NORM("".join(c["t"] for c in ns)) == NORM("".join(c["t"] for c in os_)):
            swap[key] = [dict(c) for c in os_]
    if swap:
        out, done = [], set()
        for c in new:
            key = (c["k"], base(c["a"]))
            if key in swap:
                if key not in done: out.extend(swap[key]); done.add(key)
            else:
                out.append(c)
        new = out
    pool = {}
    for c in old_chunks:
        pool.setdefault((c["a"], NORM(c["t"])), []).append(c)
    used, nid, reused = set(), start, 0
    for c in new:
        hit = pool.get((c["a"], NORM(c["t"])))
        hit = next((h for h in (hit or []) if h["id"] not in used), None)
        if hit:
            c["id"] = hit["id"]; used.add(hit["id"]); reused += 1
            if hit["t"] != c["t"]:
                c["t"] = hit["t"]  # 내용이 같으면 기존 표기를 유지(따옴표, 날짜 표기 차이로 바뀌지 않게)
        else:
            c["id"] = f"c{nid}"; nid += 1
        c["d"] = doc_id
    retired = [c for c in old_chunks if c["id"] not in used]
    return [{"id": c["id"], "d": c["d"], "a": c["a"], "x": c["x"], "k": c["k"], "t": c["t"]} for c in new], retired, nid, reused
