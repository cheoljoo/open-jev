import json, sys, urllib.request, time
NEEDLE = {"en": "The customer says they will cancel the contract and leave unless the double charge is refunded.",
          "ko": "고객은 이중 청구가 환불되지 않으면 계약을 해지하고 떠나겠다고 말했다."}
FILL = {"en": "The weekly report shows normal server load and the build finished without errors today. ",
        "ko": "이번 주 점검 보고서에 따르면 서버 부하는 정상이며 오늘 빌드도 오류 없이 끝났다. "}
Q = {"q": {"type": "noul", "instructions": {"en": "Does the user threaten to cancel or leave?",
                                            "ko": "사용자가 해지하거나 떠나겠다고 위협하는가?"}}}
def post(url, state, lang):
    q = {"q": {"type": "noul", "instructions": Q["q"]["instructions"][lang]}}
    req = urllib.request.Request(url, json.dumps({"state": state, "questions": q}).encode(), {"Content-Type": "application/json"})
    t = time.time(); r = json.load(urllib.request.urlopen(req, timeout=600)); dt = time.time() - t
    a = r["answers"]["q"] if "answers" in r else r
    return a, dt
def build(n, pos, lang, as_list):
    f, nd = FILL[lang], NEEDLE[lang]
    k = max(0, (n - len(nd)) // len(f))
    sents = [f.strip()] * k
    idx = round(pos * k); sents.insert(idx, nd)
    return sents if as_list else " ".join(sents)
target, lang = sys.argv[1], sys.argv[2]
as_list = len(sys.argv) > 3 and sys.argv[3] == "list"
url = {"openjev": "http://127.0.0.1:8100/v1/systemone", "laya": "http://127.0.0.1:8200/v1/systemone"}[target]
for n in [1000, 4000, 12000, 30000, 48000]:
    row = []
    for pos in [0, .25, .5, .75, 1]:
        s = build(n, pos, lang, as_list)
        try:
            a, dt = post(url, s, lang); p = a.get("noul", a.get("p"))
            row.append(f"{p:.2f}")
        except Exception as e:
            row.append("ERR"); err = str(e)[:80]
    print(target, lang, "list" if as_list else "str", f"{n:>6}", " ".join(row), flush=True)
