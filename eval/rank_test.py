import json, random, sys, time, urllib.request
URL = "http://127.0.0.1:8100"
COMP = {"ko": ["블루투스", "CarPlay", "내비게이션", "OTA 업데이트", "음성인식", "후방 카메라", "Wi-Fi", "디스플레이", "오디오", "부팅"],
        "en": ["Bluetooth", "CarPlay", "navigation", "OTA update", "voice recognition", "rear camera", "Wi-Fi", "display", "audio", "boot"]}
SYMP = {"ko": ["연결이 끊김", "재부팅이 반복됨", "화면이 깜빡임", "소리가 나지 않음", "응답이 지연됨", "크래시가 발생함", "설정이 저장되지 않음", "시간이 맞지 않음"],
        "en": ["connection drops", "keeps rebooting", "screen flickers", "no sound is produced", "responds slowly", "crashes", "settings are not saved", "shows wrong time"]}
FILL = {"ko": "재현 절차는 시동 후 5분 이내이며 로그에는 특이사항이 없고 같은 차종 두 대에서 확인됨. 담당 부서에 전달 예정이며 고객 불만이 접수되었음. ",
        "en": "Steps: start the vehicle and wait five minutes; logs show nothing unusual; seen on two vehicles of the same model. Forwarded to the owner team; customer complaint received. "}
def query(lang, c, s):
    return f"{COMP[lang][c]}에서 {SYMP[lang][s]}" if lang == "ko" else f"{COMP[lang][c]}: {SYMP[lang][s]}"
def ticket(lang, c, s, rng, variant):
    if lang == "ko":
        head = [f"[{COMP[lang][c]}] {SYMP[lang][s]} 현상 보고. ", f"{COMP[lang][c]} 사용 중 {SYMP[lang][s]}. 고객이 동일 증상을 재현함. "][variant]
    else:
        head = [f"[{COMP[lang][c]}] Report: {SYMP[lang][s]}. ", f"While using {COMP[lang][c]}, {SYMP[lang][s]}. The customer reproduced it. "][variant]
    return head + FILL[lang] * rng.choice([1, 2])
def post(path, body):
    r = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=900))
def trial(lang, N, rng):
    c, s = rng.randrange(10), rng.randrange(8)
    cands, rel = [], rng.randrange(N)
    for i in range(N):
        if i == rel: cands.append(ticket(lang, c, s, rng, 1)); continue
        while True:
            c2 = c if rng.random() < .3 else rng.randrange(10); s2 = rng.randrange(8)
            if (c2, s2) != (c, s): break
        cands.append(ticket(lang, c2, s2, rng, rng.randrange(2)))
    return query(lang, c, s), cands, rel
def pointwise(lang, N, trials, seed):
    rng = random.Random(seed); hit1 = hit3 = 0; tt = 0
    for _ in range(trials):
        q, cands, rel = trial(lang, N, rng)
        t = time.time()
        # premise = each candidate ticket, hypothesis = the current issue (entailment = "this ticket reports that issue")
        ents = []
        for i in range(0, N, 50):
            chunk = cands[i:i+50]
            ents += [post("/v1/entail", {"premise": cand, "hypotheses": [q]})["entailment"][0] for cand in chunk] if False else \
                    [sum(post("/v1/entail", {"premise": cand, "hypotheses": [q]})["entailment"]) for cand in chunk]
        tt += time.time() - t
        order = sorted(range(N), key=lambda i: -ents[i])
        hit1 += order[0] == rel; hit3 += rel in order[:3]
    return hit1 / trials, hit3 / trials, tt / trials
def listwise(lang, N, pos_frac, rng, absent=False):
    q, cands, rel = trial(lang, N, rng)
    if absent: cands[rel] = ticket(lang, (rng.randrange(1, 10)), rng.randrange(8), rng, 0)
    cands[rel], cands[round(pos_frac * (N - 1))] = cands[round(pos_frac * (N - 1))], cands[rel]
    state = "\n".join(f"[{i+1}] {t}" for i, t in enumerate(cands))
    ins = f"Does any ticket report this issue: {q}?" if lang == "en" else f"다음 문제를 보고한 티켓이 있는가: {q}"
    r = post("/v1/systemone", {"state": state, "questions": {"q": {"type": "noul", "instructions": ins}}})
    return r["answers"]["q"]["noul"], len(state)
if __name__ == "__main__":
    mode, lang = sys.argv[1], sys.argv[2]
    if mode == "point":
        for N in [10, 30, 100]:
            a, b, t = pointwise(lang, N, int(sys.argv[3]), 1)
            print(f"pointwise {lang} N={N:>3} top1={a:.2f} top3={b:.2f} sec/ticket={t:.2f}", flush=True)
    else:
        for N in [10, 30, 100]:
            row = []; ln = 0
            for pf in [0, .5, 1]:
                vals = []
                for k in range(5):
                    v, ln = listwise(lang, N, pf, random.Random(100 + k)); vals.append(v)
                row.append(f"{sum(vals)/len(vals):.2f}")
            neg = [listwise(lang, N, .5, random.Random(200 + k), True)[0] for k in range(5)]
            print(f"listwise {lang} N={N:>3} chars={ln} yes(pos 0/50/100%)={' '.join(row)} no-answer-ctrl={sum(neg)/len(neg):.2f}", flush=True)
