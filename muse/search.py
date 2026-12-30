#!/usr/bin/env python3
"""상장규정 및 실사 자료 검색 도구 (파이썬 표준 라이브러리만 사용)

원문은 ../corpus, 동의어와 검색 가중치, 개정 안내는 ../index.html에서 그때그때 읽는다.
그래서 앱을 고치면 이 도구에도 바로 반영되고, 이 폴더에는 따로 고칠 사본이 없다.

  python3 muse/search.py list                                  수록 자료 목록
  python3 muse/search.py search "검색어1" "검색어2" [--docs KQ,KQS] [--kind buchik] [-k 8]
  python3 muse/search.py get KQS 제28조                        조문 전문 (별표는 "별표 6")
  python3 muse/search.py read c162 c7872                       조각 전문
  python3 muse/search.py notice                                기준일 이후 변경사항과 최근 개정
  python3 muse/search.py scope                                 수록 범위, 규정 위계, 주제별로 볼 자료
  python3 muse/search.py check                                 자료와 도구가 제대로 읽히는지 점검

--kind: art 조문, buchik 부칙, annex 별표, guide 실무가이드, case 심사사례, gl 거래소 가이드라인, dd 실사 솔루션
"""
import argparse, json, math, os, re, sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as _f: APP = _f.read()

def cut(a, b):
    try: i = APP.index(a); return APP[i:APP.index(b, i)]
    except ValueError: sys.exit("index.html에서 '%s' 부분을 찾지 못했습니다. 앱 구조가 바뀌었으니 muse/search.py를 함께 고쳐야 합니다." % a)
TEST = r"/((?:\\.|[^/\\])+)/i?\.test\(q\)"
def ids(s): return re.findall(r'"([A-Z0-9]+)"', s)
def law_table():
    out = []
    for rx, v in re.findall(TEST + r" \? (\[[^\]]*\]|\(isV \? \[[^\]]*\] : \[[^\]]*\]\))", cut("const law =", "const pref = law")):
        a = ids(v)
        if "자본시장법" in rx: p, d = ["CM"], ["CME"]
        elif v.startswith("("): p, d = a[1:], a[:1]
        elif "isV" in v: p, d = [a[1]], [a[0]]
        elif "isS" in v: p = d = [a[1]]
        else: p = d = a
        out.append((rx, p, d))
    return out
SYN = json.loads(cut("const SYN = [", "\n];")[len("const SYN = "):] + "]")
LAW = law_table()
DOC_BOOST = [(r, ids(v)) for r, v in re.findall(TEST + r" \? (\[[^\]]*\])", cut("const dn =", "if (dn && !ak)"))]
RX = dict(re.findall(r"\b(\w+) = " + TEST, cut("const kospi =", "const bm =")))

def load():
    with open(os.path.join(ROOT, "corpus", "index.json"), encoding="utf-8") as f: ix = json.load(f)
    chunks = []
    for p in ix["parts"]:
        with open(os.path.join(ROOT, p["f"]), encoding="utf-8") as f: chunks += json.load(f)
    chunks.sort(key=lambda c: int(re.sub(r"\D", "", c["id"])))
    return {d["id"]: d for d in ix["docs"]}, chunks

def rule(start, end="\n"):
    t = cut(start, end)
    for a, b in (("search_rules", "search"), ("read_chunks", "read"), ("get_article", "get"), ("[[c123]]", "[c123]"), ("${DOCS.length}", str(len(load()[0])))): t = t.replace(a, b)
    return t.strip()
def notice():
    at = re.search(r'const RECENT_AT = "([^"]+)"', APP)
    print("# 기준일 이후 변경사항\n\n점검일: %s\n'예정'으로 적힌 사항은 오늘 날짜와 비교해 시행일이 지났으면 실제 시행 여부를 웹에서 확인한 뒤 답한다.\n" % (at[1] if at else "미확인"))
    print(cut("const CHANGES = `", "`;")[len("const CHANGES = `"):])
    print("\n# 최근 시행된 주요 개정\n")
    for e in re.split(r"\n\s*\{ ?id:", cut("const RECENT = [", "\n];"))[1:]:
        g = lambda k: (re.search(r'\b%s:\s*"((?:\\.|[^"\\])*)"' % k, e) or ["", ""])[1]
        m = re.search(r"\bmore:\s*(\[.*?\])\s*,\s*refs", e, re.S)
        print("- %s 시행 %s%s: %s %s" % (g("date"), g("title"), "" if re.search(r"\bapp:\s*true", e) else " (수록 원문 미반영)", g("sum"), "; ".join(json.loads(m[1])) if m else ""))
def scope():
    print("# 수록 범위\n\n" + rule("이 앱은 코스닥 전용이며", " 반드시 도구로"))
    for t, s, e in (("규정 위계", "[규정 위계]", "\n"), ("거래소 가이드라인 사용법", "[거래소 가이드라인] GL", "\n\n"), ("초격차 기술 특례", "[초격차 기술 특례] 규정", "\n"), ("주제별로 볼 자료", "   지배구조·이사회·독립이사", "2) 핵심 조문은")):
        print("\n# %s\n\n%s" % (t, rule(s, e)))
def check():
    docs, ch = load(); ix = Index(ch); bad = []
    for q, d in (("상장세칙 제28조", "KQS"), ("상법 제398조", "CO"), ("대표이사 대여금 정비", "DD"), ("별표 6 질적심사기준", "KQA"), ("중복상장 모회사 주주동의", "GLM")):
        r = ix.search(q, k=1)
        if not r or r[0]["d"] != d: bad.append(q)
    if len(SYN) < 30 or len(LAW) < 30 or len(RX) < 10 or len(DOC_BOOST) < 9: bad.append("검색 설정 추출")
    print("자료 %d종, 조각 %d개, %s" % (len(docs), len(ch), "정상" if not bad else "이상: " + ", ".join(bad)))
    sys.exit(1 if bad else 0)

def toks(s):
    out = []
    for w in re.findall(r"[가-힣]+|[a-z]+|[0-9]+", str(s).lower()):
        if "가" <= w[0] <= "힣" and len(w) > 1: out += [w[i:i+2] for i in range(len(w)-1)]
        else: out.append(w)
    return out
def sq(s): return re.sub(r"[^0-9a-z가-힣]", "", str(s).lower())
def art_key(s):
    m = re.search(r"제\s*(\d+(?:-\d+)*)\s*조(?:\s*의\s*(\d+))?", s)
    return m and "제%s조%s" % (m[1], "의" + m[2] if m[2] else "")
def has(name, q): return re.search(RX[name], q, re.I) is not None

class Index:
    def __init__(self, chunks):
        self.ch = chunks; self.post = defaultdict(list); self.len = []
        for i, c in enumerate(chunks):
            t = toks(" ".join([c["a"]]*3 + [c.get("x") or "", c["t"]]))
            self.len.append(len(t))
            for w, n in Counter(t).items(): self.post[w].append((i, n))
        self.avg = sum(self.len) / len(chunks)
    def search(self, q, docs=None, kind=None, k=8):
        ch, N = self.ch, len(self.ch)
        base = {t: 1.0 for t in toks(q)}; qn = sq(q)
        for g in SYN:
            if any(sq(t) in qn for t in g):
                for t in g:
                    for w in toks(t): base.setdefault(w, 0.3)
        sc = [0.0]*N
        for t, w in base.items():
            p = self.post.get(t)
            if not p: continue
            idf = math.log(1 + (N-len(p)+.5)/(len(p)+.5))
            for i, tf in p: sc[i] += w*idf*tf*2.2/(tf+1.2*(.25+.75*self.len[i]/self.avg))
        ak = art_key(q)
        if ak:
            v = re.search(r"시행령|영\s*제", q); s = "세칙" in q
            pref = None
            for rx, plain, dec in LAW:
                if re.search(rx, q): pref = dec if v else plain; break
            if pref == ["CM"] and "시행규칙" in q: pref = ["CMR"]
            if pref == ["CME"] and "시행규칙" in q: pref = ["CMR"]
            if pref == ["KT"] and s: pref = ["KTS"]
            if pref == ["YQ"] and s: pref = ["YQS"]
            if not pref:
                pref = (["EV"] if re.search("전문평가|운영지침", q) else ["RV"] if "실질심사" in q
                    else ["ISR" if s else "IS"] if re.search("증발공|발행.*공시.*규정", q) else ["UW"] if "인수" in q
                    else ["KDS" if s else "KD"] if "공시" in q else ["KQS" if s else "KQ"])
            for i, c in enumerate(ch):
                if c["a"].startswith(ak+"("): sc[i] += 40 if c["d"] in pref else 25
        else:
            for rx, ds in DOC_BOOST:
                if re.search(rx, q, re.I):
                    for i, c in enumerate(ch):
                        if c["d"] in ds: sc[i] *= 2.2
                    break
        f = {n: has(n, q) for n in RX}
        for i, c in enumerate(ch):
            if sc[i] <= 0: continue
            d = c["d"]
            if d == "DD" and not f["dq"]: sc[i] *= .4
            if d in ("YQ","YQS"): sc[i] *= 1 if f["kospi"] else .3
            elif d in ("KT","KTS"): sc[i] *= 1 if f["trade"] else .6
            elif d == "MS": sc[i] *= 1 if f["mon"] else .5
            elif d in ("NSTQ","NSTF","NSTN"): sc[i] *= 1 if f["nstq"] else .25
            elif d in ("CM","CME","CO"):
                m = re.match(r"제(\d+)조", c["a"]); n = int(m[1]) if m else 0
                if d == "CM" and not f["fin"] and (11 <= n <= 117 or 181 <= n <= 389): sc[i] *= .35
                elif d == "CME" and not f["fin"] and (15 <= n <= 118 or 209 <= n <= 353): sc[i] *= .35
                elif d == "CO" and n >= 638 and not f["ins"]: sc[i] *= .3
            if d in ("ITX","SJE","ITXE","CT","CTE","TXE") and not f["tx"]: sc[i] *= .4
            elif d in ("FX","FIA") and not f["fx"]: sc[i] *= .4
            elif d == "TT" and not f["tt"]: sc[i] *= .4
            elif d == "FIR" and not f["reg"]: sc[i] *= .6
            elif d == "IPA" and not f["tech"]: sc[i] *= .4
            elif d in ("PHI","ARB","MDI","MD") and not f["bio"]: sc[i] *= .5
            elif d == "CMR" and not f["reg"]: sc[i] *= .5
            elif d == "KOD" and not f["kb"]: sc[i] *= .4
        m = re.search(r"별표\s*(\d+)", q)
        if m:
            p = "SME" if re.search("중소기업|시행령", q) else "EV" if re.search(r"전문평가|운영지침|기술사업계획서|표준\s*목차|평가등급", q) else "KQA"
            for i, c in enumerate(ch):
                if c["a"].startswith("별표 %s(" % m[1]): sc[i] += 40 if c["d"] == p else 20
        tw = [w for w in map(sq, re.split(r"[\s,·/()「」?]+", q)) if len(w) >= 2 and not re.match(r"제\d", w)]
        for i, c in enumerate(ch):
            if sc[i] > 0:
                a = sq(c["a"]); sc[i] *= 1 + .5*min(sum(w in a for w in tw), 2)
        if not ak and re.search("초격차|딥테크|국가전략기술|첨단전략기술", q):
            top = max(sc); lst = re.search(r"초격차|딥테크|상장|특례|코스닥|심사|단수\s*평가|시가총액|전문평가", q)
            tgt = re.search(r"대상\s*기술|기술\s*목록|어떤\s*기술|무슨\s*기술|해당\s*기술|분야", q)
            for i, c in enumerate(ch):
                if lst and ((c["d"] == "KQS" and c["a"].startswith("제28조(")) or (c["d"] == "KQA" and c["a"].startswith("별표 7(") and "딥테크" in c["t"])): sc[i] = max(sc[i], top*1.05)
                elif tgt and c["d"] in ("NSTG","ADVG") and c["a"].startswith("별표 1("): sc[i] = max(sc[i], top)
        r = [i for i in range(N) if sc[i] > 0 and (not docs or ch[i]["d"] in docs) and (not kind or ch[i]["k"] == kind)]
        return [ch[i] for i in sorted(r, key=lambda i: -sc[i])[:k]]

def snippet(c, q, n=420):
    qt = set(toks(q)); L = [l for l in c["t"].split("\n") if l.strip()]
    if not L: return ""
    b = max(range(len(L)), key=lambda i: len(qt & set(toks(L[i]))))
    s = "\n".join(L[b:]); return s[:n] + ("…" if len(s) > n else "")
def show(docs, c, body):
    m = docs[c["d"]]
    print("\n[%s] %s | 「%s」 %s | %s | 기준일 %s" % (c["id"], c["d"], m["full"], c["a"], m["level"], m["base"]))
    if c.get("x"): print("위치: " + c["x"])
    print(body)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for n in ("list", "notice", "scope", "check"): s.add_parser(n)
    a = s.add_parser("search"); a.add_argument("q", nargs="+"); a.add_argument("--docs"); a.add_argument("--kind"); a.add_argument("-k", type=int, default=8)
    a = s.add_parser("get"); a.add_argument("doc"); a.add_argument("art")
    a = s.add_parser("read"); a.add_argument("ids", nargs="+")
    o = p.parse_args()
    if o.cmd in ("notice", "scope", "check"): return globals()[o.cmd]()
    docs, ch = load()
    if o.cmd == "list":
        for m in docs.values(): print("%s | %s | %s | 기준일 %s" % (m["id"], m["full"], m["level"], m["base"]))
        print("\n자료 %d종, 조각 %d개" % (len(docs), len(ch)))
    elif o.cmd == "search":
        ix = Index(ch); ds = o.docs.upper().split(",") if o.docs else None
        bad = [d for d in ds or [] if d not in docs]
        if bad: print("없는 자료 ID: " + ", ".join(bad))
        for q in o.q:
            print("\n===== 검색: " + q); r = ix.search(q, ds, o.kind, o.k)
            if not r: print("결과 없음. 다른 검색어로 다시 찾으십시오.")
            for c in r: show(docs, c, snippet(c, q))
    elif o.cmd == "get":
        d = o.doc.upper(); k = art_key(o.art) or o.art.strip()
        r = [c for c in ch if c["d"] == d and (c["a"].startswith(k+"(") or c["a"] == k)]
        if not r: sys.exit("%s에 %s이(가) 없습니다. search로 찾으십시오." % (d, k))
        for c in r: show(docs, c, c["t"])
    else:
        by = {c["id"]: c for c in ch}
        for i in o.ids:
            if i in by: show(docs, by[i], by[i]["t"])
            else: print("\n[%s] 없는 조각 ID입니다. 인용하지 마십시오." % i)
if __name__ == "__main__": main()
