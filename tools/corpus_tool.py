"""수록 원문(corpus) 분할 저장 도구.

구성
  corpus/index.json            목차: docs(원문 목록), parts(조각 파일 순서), legacy(개정 전 조각 파일)
  corpus/<문서ID>-<해시8>.json   문서 하나의 조각 배열(조각 순서 그대로)
  corpus/legacy-<해시8>.json     개정 전 조각(과거 답변의 조각 ID를 열기 위한 보관분)

파일 이름에 내용 해시를 붙여, 내용이 바뀐 문서만 새 이름이 되고 나머지는 기기 캐시를 그대로 쓴다.

사용
  python3 tools/corpus_tool.py split corpus.json   # 한 덩어리 corpus.json을 분할(최초 1회)
  python3 tools/corpus_tool.py check               # 분할본을 읽어 구조를 점검
다른 스크립트에서는 load()로 읽고 고친 뒤 save()로 쓴다.
"""
import hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CDIR = os.path.join(ROOT, "corpus")


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _h8(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def load():
    """분할본을 읽어 (docs, chunks, legacy)를 돌려준다. chunks는 파일 순서대로 이어 붙인다."""
    with open(os.path.join(CDIR, "index.json"), encoding="utf-8") as f:
        ix = json.load(f)
    chunks = []
    for p in ix["parts"]:
        with open(os.path.join(ROOT, p["f"]), encoding="utf-8") as f:
            part = json.load(f)
        assert len(part) == p["n"] and all(c["d"] == p["d"] for c in part), p["f"]
        chunks.extend(part)
    legacy = []
    if ix.get("legacy"):
        with open(os.path.join(ROOT, ix["legacy"]), encoding="utf-8") as f:
            legacy = json.load(f)
    return ix["docs"], chunks, legacy


def save(docs, chunks, legacy):
    """docs, chunks, legacy를 분할본으로 쓰고, 더는 쓰지 않는 조각 파일을 지운다."""
    ids = [d["id"] for d in docs]
    assert len(ids) == len(set(ids)), "문서 ID 중복"
    cids = [c["id"] for c in chunks]
    assert len(cids) == len(set(cids)), "조각 ID 중복"
    assert not (set(cids) & {c["id"] for c in legacy}), "현행 조각과 개정 전 조각의 ID가 겹침"
    # 문서별로 묶되, 조각 순서를 유지한다(같은 문서의 조각은 연속이어야 함)
    groups, order = {}, []
    for c in chunks:
        if c["d"] not in groups:
            groups[c["d"]] = []; order.append(c["d"])
        elif order[-1] != c["d"]:
            raise AssertionError(f"{c['d']} 조각이 연속해 있지 않음")
        groups[c["d"]].append(c)
    assert set(order) == set(ids), f"조각 없는 문서 또는 목록에 없는 문서: {set(ids) ^ set(order)}"
    for d in docs:
        d.setdefault("n", len(groups[d["id"]]))  # 새 문서만 채운다(기존 값은 그대로 둠)
    os.makedirs(CDIR, exist_ok=True)
    keep, parts = {"index.json"}, []
    for did in order:
        body = _dump(groups[did])
        name = f"{did}-{_h8(body)}.json"
        with open(os.path.join(CDIR, name), "w", encoding="utf-8") as f:
            f.write(body)
        keep.add(name); parts.append({"d": did, "f": "corpus/" + name, "n": len(groups[did])})
    lg = None
    if legacy:
        body = _dump(legacy)
        name = f"legacy-{_h8(body)}.json"
        with open(os.path.join(CDIR, name), "w", encoding="utf-8") as f:
            f.write(body)
        keep.add(name); lg = "corpus/" + name
    ix = {"v": 2, "docs": docs, "parts": parts, "legacy": lg, "chunks": len(chunks)}
    with open(os.path.join(CDIR, "index.json"), "w", encoding="utf-8") as f:
        f.write(_dump(ix))
    for name in os.listdir(CDIR):
        if name.endswith(".json") and name not in keep:
            os.remove(os.path.join(CDIR, name))
    return ix


def next_id(chunks, legacy):
    """새 조각에 쓸 다음 번호(c<n>)."""
    n = -1
    for c in list(chunks) + list(legacy):
        if c["id"].startswith("c") and c["id"][1:].isdigit():
            n = max(n, int(c["id"][1:]))
    return n + 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "split":
        with open(sys.argv[2], encoding="utf-8") as f:
            mono = json.load(f)
        ix = save(mono["docs"], mono["chunks"], mono.get("legacy", []))
        print(f"분할 완료: 문서 {len(ix['docs'])}종, 조각 {ix['chunks']}개, 파일 {len(ix['parts'])}개")
    elif cmd == "check":
        docs, chunks, legacy = load()
        print(f"문서 {len(docs)}종, 조각 {len(chunks)}개, 개정 전 조각 {len(legacy)}개")
    else:
        sys.exit("사용법: corpus_tool.py split <corpus.json> | check")
