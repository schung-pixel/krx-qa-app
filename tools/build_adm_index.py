"""수록 외 조회 도구가 쓰는 행정규칙 목록(lawx_adm.json)을 만든다.

admrule-kr 저장소(국가법령정보 행정규칙 원문의 공개 미러)의 파일 목록에서 상장 실무와 관련된 기관의 고시, 예규, 훈령, 세칙만 골라
[규정명, 저장소 경로] 목록으로 저장한다. 도구는 규정명으로 경로를 찾아 본문.md를 받아 온다.

사용: git -C <admrule-kr 클론> ls-tree -r --name-only HEAD > list.txt
      python3 tools/build_adm_index.py list.txt 2026-11-28
"""
import json, os, re, sys

KINDS = r"(?:고시|예규|훈령|지침|공고)"
PATTERNS = [
    rf"^국무총리/금융위원회/{KINDS}/",
    r"^국무총리/금융위원회/금융감독원/(?:세칙|예규|지침|고시)/",
    rf"^국무총리/공정거래위원회/{KINDS}/",
    rf"^국무총리/식품의약품안전처/{KINDS}/",
    rf"^국무총리/개인정보보호위원회/{KINDS}/",
    rf"^국무총리/지식재산처/{KINDS}/",
    rf"^(?:중소벤처기업부|산업통상부|과학기술정보통신부|보건복지부|재정경제부|고용노동부|법무부)/_본부/{KINDS}/",
    rf"^재정경제부/국세청/{KINDS}/",
]
RX = [re.compile(p) for p in PATTERNS]
# 기관 우선순위(같은 이름이 여러 기관에 있을 때 앞선 기관을 고름)
ORDER = ["금융위원회", "금융감독원", "공정거래위원회", "중소벤처기업부", "산업통상부", "과학기술정보통신부", "식품의약품안전처",
         "보건복지부", "재정경제부", "국세청", "고용노동부", "지식재산처", "개인정보보호위원회", "법무부"]


def org_of(path):
    """경로에서 가장 안쪽 기관명(예: 국무총리/금융위원회/금융감독원/... → 금융감독원)."""
    found = [o for o in ORDER if f"/{o}/" in "/" + path + "/"]
    found.sort(key=lambda o: ("/" + path + "/").index(f"/{o}/"))
    return found[-1] if found else path.split("/")[0]


def main(listing, at):
    items = []
    for line in open(listing, encoding="utf-8"):
        p = line.strip()
        if not p.endswith("/본문.md"): continue
        d = p[: -len("/본문.md")]
        if not any(r.match(d) for r in RX): continue
        name = d.rsplit("/", 1)[1]
        name = re.sub(r"_\d{10,}$", "", name)  # 같은 이름 구분용 일련번호 꼬리
        items.append([name, d, org_of(d)])
    items.sort(key=lambda x: (ORDER.index(x[2]) if x[2] in ORDER else 99, x[0]))
    # 경로 = 접두(p[번호]) + "/" + 폴더명. 폴더명이 규정명과 같으면 생략해 용량을 줄인다
    pre, idx, rows = [], {}, []
    for n, d, _ in items:
        head, folder = d.rsplit("/", 1)
        if head not in idx: idx[head] = len(pre); pre.append(head)
        rows.append([n, idx[head]] + ([folder] if folder != n else []))
    out = {"src": "legalize-kr/admrule-kr", "at": at, "p": pre, "i": rows}
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "lawx_adm.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"행정규칙 {len(items)}건")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
