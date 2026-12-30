"""수록 외 조회 도구가 쓰는 법령 파일 교정표(lawx_law.json)를 만든다.

legalize-kr 저장소는 이름이 같은 법령이 둘이면 먼저 나온 것(대개 폐지된 옛 법)이 "법률.md"를 차지하고
현행법은 "법률(법률).md"처럼 괄호가 붙는다. 두 파일의 시행일과 폐지 여부를 비교해 현행 파일을 고른다.
  alt:   {"근로기준법/법률": "법률(법률)", ...}
  kinds: 모법이 없는 총리령, 부령, 대법원규칙의 파일 이름 {"의약품등의안전에관한규칙": "총리령", ...}

사용: git -C <legalize-kr 클론> -c core.quotepath=off ls-tree -r --name-only HEAD kr > lk.txt
      python3 tools/build_law_index.py lk.txt 2026-12-30
"""
import sys,re,urllib.parse,urllib.request,json,concurrent.futures as cf
P=[l.strip()[3:] for l in open(sys.argv[1],encoding='utf-8')]; S=set(P)
def head(p):
    for _ in range(3):
        try:
            t=urllib.request.urlopen('https://raw.githubusercontent.com/legalize-kr/legalize-kr/main/kr/'+urllib.parse.quote(p),timeout=40).read().decode()
            g=lambda k:(re.search('^'+k+r": *'?([^'\n]*)",t,re.M) or [0,''])[1]
            return p,g('제목'),g('시행일자'),g('공포일자'),len(t),bool(re.search('폐지한다',t[:3000]) and len(t)<4000)
        except Exception as e: err=str(e)
    return p,'ERR '+err,'','',0,False
V=[p for p in P if re.search(r'\([^/]*\)\.md$',p)]
G={}
for v in V: G.setdefault(re.sub(r'\([^/]*\)\.md$','.md',v),[]).append(v)
need=sorted({x for b,vs in G.items() for x in [b]+vs if x in S})
H={r[0]:r for r in cf.ThreadPoolExecutor(12).map(head,need)}
alt={}
for b,vs in sorted(G.items()):
    c=[H[x] for x in [b]+vs if x in H]; best=max(c,key=lambda r:(not r[5],r[2],r[4]))
    if best[0]!=b: alt[b[:-3]]=best[0].rsplit('/',1)[1][:-3]; 
    print('교정' if best[0]!=b else '유지',b[:-3],[(r[0].rsplit('/',1)[1],r[2],r[4]) for r in c])
D={}
for p in P:
    a,f=p.split('/',1); D.setdefault(a,[]).append(f[:-3])
kinds={}
for a,f in D.items():
    if not set(f)&{'법률','시행령','시행규칙','대통령령'}:
        k=[x for x in f if re.fullmatch(r'총리령|[가-힣]+부령|대법원규칙',x)]
        if len(k)==1: kinds[a]=k[0]
print(len(alt),len(kinds),[k for k in kinds if '의약품' in k or '의료' in k][:12])
json.dump({'src':'legalize-kr/legalize-kr','at':sys.argv[2],'alt':alt,'kinds':kinds},open('lawx_law.json','w'),ensure_ascii=False,separators=(',',':'))
