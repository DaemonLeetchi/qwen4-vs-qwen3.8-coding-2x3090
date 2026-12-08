"""Banc limite de puissance GPU : vitesse + températures + conso, pour une limite donnée.

Déroulé d'une mesure :
  1. vérifie que la limite réellement appliquée aux 2 GPU = --watts (sinon s'arrête) ;
  2. enregistre nvidia-smi chaque seconde (temp, conso, fréquence, ventilateur) ;
  3. lance bench/speed.py (balayage 1K→128K + 10 tours d'agent), label <prefix>-pl<W> (défaut vllm-int8) ;
  4. charge soutenue (--soak-min minutes de génération continue) pour atteindre
     l'équilibre thermique, comme pendant un vrai travail d'agent ;
  5. écrit un résumé dans bench/power/summary.jsonl.

Exemples (vLLM démarré, rien d'autre sur les GPU) :
  .venv\\Scripts\\python.exe -u bench\\power\\power_test.py --watts 350
  .venv\\Scripts\\python.exe -u bench\\power\\power_test.py --watts 300
  .venv\\Scripts\\python.exe bench\\power\\power_test.py compare
La limite se change dans une console administrateur : bench\\power\\set-power-limit.ps1 300
"""
import argparse, csv, json, statistics, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "bench"))
from speed import stream_chat, filler, nonce  # noqa: E402

FIELDS = "timestamp,index,temperature.gpu,power.draw,power.limit,clocks.sm,fan.speed,utilization.gpu"


def current_limits():
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,power.limit", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, check=True).stdout
    return {int(i): float(w) for i, w in (l.split(",") for l in out.strip().splitlines())}


def read_log(path, t_from, t_to):
    """Lignes nvidia-smi entre deux instants (epoch), par GPU."""
    per = {}
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) < 8:
                continue
            try:
                ts = time.mktime(time.strptime(row[0].strip().split(".")[0], "%Y/%m/%d %H:%M:%S"))
                g = int(row[1]); vals = [float(x) for x in row[2:8]]
            except ValueError:
                continue
            if t_from <= ts <= t_to:
                per.setdefault(g, []).append(vals)
    return per


def stats(per):
    res = {}
    for g, rows in sorted(per.items()):
        col = lambda i: [r[i] for r in rows]
        busy = [r for r in rows if r[5] >= 50] or rows  # utilisation >= 50 % : instants de calcul
        res[g] = {"temp_avg": round(statistics.mean(col(0)), 1), "temp_max": max(col(0)),
                  "power_avg_busy": round(statistics.mean(r[1] for r in busy), 1), "power_max": max(col(1)),
                  "clock_avg_busy": round(statistics.mean(r[3] for r in busy)), "fan_max": max(col(4)),
                  "samples": len(rows)}
    return res


def soak(base, model, minutes):
    """Génération continue : prompt ~8K (préfixe réutilisé) + 1024 tokens, en boucle."""
    sys_prompt = f"[{nonce()}] Tu es un agent de code.\n" + filler(8000)
    t_end = time.time() + minutes * 60
    dec, n = [], 0
    while time.time() < t_end:
        msgs = [{"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"Tour {n} [{nonce()}] : explique ce code en detail."}]
        r = stream_chat(base, model, msgs, 1024)
        if r["decode_tok_s"]:
            dec.append(r["decode_tok_s"])
        n += 1
        print(f"  soak {n:3d}  {r['decode_tok_s']} tok/s  ({int((t_end - time.time()) // 60)} min restantes)", flush=True)
    return {"soak_requests": n, "soak_decode_avg": round(statistics.mean(dec), 1) if dec else None}


def speed_summary(label, since):
    rows = [json.loads(l) for l in open(ROOT / "bench" / "results.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r["label"] == label and r["ts"] >= since]
    sw = [r for r in rows if r["scenario"] == "sweep"]
    ag = [r for r in rows if r["scenario"] == "agent" and r["turn"] > 0]
    pre = [r["prefill_tok_s"] for r in sw if r["target_tokens"] in (8000, 32000)]
    return {"prefill_8k_32k": round(statistics.mean(pre)) if pre else None,
            "prefill_128k": next((r["prefill_tok_s"] for r in sw if r["target_tokens"] == 128000), None),
            "decode_sweep": round(statistics.mean(r["decode_tok_s"] for r in sw), 1) if sw else None,
            "agent_ttft_avg": round(statistics.mean(r["ttft_s"] for r in ag), 2) if ag else None,
            "agent_decode_avg": round(statistics.mean(r["decode_tok_s"] for r in ag), 1) if ag else None}


def run(a):
    lim = current_limits()
    if any(abs(w - a.watts) > 1 for w in lim.values()):
        sys.exit(f"Limite appliquée {lim} != {a.watts} W. Lancer d'abord (admin) : bench\\power\\set-power-limit.ps1 {a.watts}")
    label = f"{a.prefix}-pl{a.watts}"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    log_path = HERE / f"smi-{a.prefix}-pl{a.watts}-{stamp}.csv"
    logger = subprocess.Popen(["nvidia-smi", f"--query-gpu={FIELDS}", "--format=csv,noheader,nounits",
                               "-lms", "1000", "-f", str(log_path)])
    try:
        print(f"== {label} : repos 30 s (température de départ)", flush=True)
        time.sleep(30)
        t0 = time.time(); since = time.strftime("%Y-%m-%d %H:%M:%S")
        print("== speed.py", flush=True)
        subprocess.run([sys.executable, "-u", str(ROOT / "bench" / "speed.py"), "--label", label,
                        "--base", a.base, "--model", a.model], check=True)
        t1 = time.time()
        print(f"== charge soutenue {a.soak_min} min", flush=True)
        sk = soak(a.base, a.model, a.soak_min)
        t2 = time.time()
    finally:
        time.sleep(2); logger.terminate()
    tail = max(t1, t2 - min(300, (t2 - t1) / 2))  # dernières 5 min de la charge soutenue = équilibre
    rec = {"label": label, "watts": a.watts, "ts": since, "smi_log": log_path.name,
           **speed_summary(label, since), **sk,
           "gpu_speed_phase": stats(read_log(log_path, t0, t1)),
           "gpu_soak_steady": stats(read_log(log_path, tail, t2))}
    with open(HERE / "summary.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps(rec, ensure_ascii=False, indent=1))


def compare():
    recs = [json.loads(l) for l in open(HERE / "summary.jsonl", encoding="utf-8")]
    last = {}
    for r in recs:
        last[r["label"]] = r   # dernière mesure par modèle et par limite
    print("| Mesure | Prefill 8–32K | Prefill 128K | Décodage | TTFT agent | Décodage soutenu "
          "| GPU0 °C (max) | GPU1 °C (max) | Conso GPU0+1 | Ventilo max |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for lab in sorted(last, key=lambda k: (k.rsplit("-pl", 1)[0], -last[k]["watts"])):
        r = last[lab]; s = r["gpu_soak_steady"]; g0, g1 = s.get("0", s.get(0)), s.get("1", s.get(1))
        print(f"| {lab} | {r['prefill_8k_32k']} t/s | {r['prefill_128k']} t/s | {r['decode_sweep']} t/s "
              f"| {r['agent_ttft_avg']} s | {r['soak_decode_avg']} t/s "
              f"| {g0['temp_avg']} ({g0['temp_max']:.0f}) | {g1['temp_avg']} ({g1['temp_max']:.0f}) "
              f"| {g0['power_avg_busy'] + g1['power_avg_busy']:.0f} W | {g0['fan_max']:.0f} / {g1['fan_max']:.0f} % |")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "compare":
        compare(); sys.exit()
    ap = argparse.ArgumentParser()
    ap.add_argument("--watts", type=int, required=True)
    ap.add_argument("--soak-min", type=int, default=10)
    ap.add_argument("--base", default="http://localhost:8000/v1")
    ap.add_argument("--model", default="qwen3.8-27b")
    ap.add_argument("--prefix", default="vllm-int8", help="début du label (ex. qwen4-w4a16) : label = <prefix>-pl<W>")
    run(ap.parse_args())
