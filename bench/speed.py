"""Banc de vitesse pour un serveur compatible OpenAI (vLLM, llama.cpp...).

Mesure, pour plusieurs tailles de prompt : TTFT, debit de prefill, debit de decodage.
Scenario "agent" : N tours d'une conversation qui grossit, pour voir l'effet du cache de prefixe.

Stdlib uniquement. Exemples :
  python bench/speed.py --label solo-int8
  python bench/speed.py --sizes 1000,8000,32000,128000 --gen 512 --agent-turns 10
Resultats ajoutes (JSON lines) dans bench/results.jsonl.
"""
import argparse, http.client, json, random, string, time, urllib.parse
from pathlib import Path

CODE_SNIPPET = '''
def process_batch(items, cfg):
    """Traite un lot d'elements selon la configuration."""
    out = []
    for i, it in enumerate(items):
        if it.get("skip"):
            continue
        val = transform(it["value"], scale=cfg.scale, offset=cfg.offset + i)
        out.append({"id": it["id"], "value": val, "tag": cfg.tag})
    return out
'''


def filler(n_tokens: int) -> str:
    # ~1 token ~ 3.5 caracteres pour du code ; on calibre ensuite avec usage.prompt_tokens
    reps = max(1, int(n_tokens * 3.5 / len(CODE_SNIPPET)))
    return CODE_SNIPPET * reps


def nonce() -> str:
    return "".join(random.choices(string.ascii_lowercase, k=12))


def stream_chat(base, model, messages, gen, timeout=1800):
    u = urllib.parse.urlparse(base)
    conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=timeout)
    body = {
        "model": model, "messages": messages, "max_tokens": gen, "min_tokens": gen,
        "ignore_eos": True, "temperature": 0.0, "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": False},
    }
    t0 = time.perf_counter()
    conn.request("POST", u.path.rstrip("/") + "/chat/completions", json.dumps(body),
                 {"Content-Type": "application/json"})
    resp = conn.getresponse()
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status}: {resp.read()[:500]!r}")
    t_first, usage, text = None, None, []
    for raw in resp:
        line = raw.decode().strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        ev = json.loads(data)
        if ev.get("usage"):
            usage = ev["usage"]
        for ch in ev.get("choices", []):
            d = ch.get("delta", {})
            piece = (d.get("content") or "") + (d.get("reasoning_content") or d.get("reasoning") or "")
            if piece:
                if t_first is None:
                    t_first = time.perf_counter()
                text.append(piece)
    t_end = time.perf_counter()
    conn.close()
    p = usage["prompt_tokens"] if usage else None
    c = usage["completion_tokens"] if usage else None
    ttft = (t_first or t_end) - t0
    dec = (c - 1) / (t_end - t_first) if (c and t_first and t_end > t_first) else None
    return {"prompt_tokens": p, "completion_tokens": c, "ttft_s": round(ttft, 3),
            "prefill_tok_s": round(p / ttft, 1) if p else None,
            "decode_tok_s": round(dec, 2) if dec else None,
            "total_s": round(t_end - t0, 2), "text": "".join(text)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000/v1")
    ap.add_argument("--model", default="qwen3.8-27b")
    ap.add_argument("--label", default="unnamed")
    ap.add_argument("--sizes", default="1000,8000,32000,128000")
    ap.add_argument("--gen", type=int, default=512)
    ap.add_argument("--agent-turns", type=int, default=10)
    ap.add_argument("--agent-start", type=int, default=20000)
    ap.add_argument("--agent-step", type=int, default=4000)
    ap.add_argument("--out", default=str(Path(__file__).with_name("results.jsonl")))
    a = ap.parse_args()
    out = open(a.out, "a", encoding="utf-8")

    def log(rec):
        rec = {"label": a.label, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), **rec}
        rec.pop("text", None)
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(json.dumps(rec))

    # Chauffe (compilation, graphes CUDA)
    stream_chat(a.base, a.model, [{"role": "user", "content": "Bonjour"}], 16)

    for n in [int(s) for s in a.sizes.split(",") if s]:
        msg = f"[{nonce()}]\n" + filler(n) + "\nResume ce code en detail."
        r = stream_chat(a.base, a.model, [{"role": "user", "content": msg}], a.gen)
        log({"scenario": "sweep", "target_tokens": n, **r})

    if a.agent_turns:
        sys_prompt = f"[{nonce()}] Tu es un agent de code.\n" + filler(a.agent_start)
        msgs = [{"role": "system", "content": sys_prompt}]
        for t in range(a.agent_turns):
            msgs.append({"role": "user", "content": f"Sortie d'outil tour {t}:\n" + filler(a.agent_step)})
            r = stream_chat(a.base, a.model, msgs, 256)
            log({"scenario": "agent", "turn": t, **r})
            msgs.append({"role": "assistant", "content": r["text"]})


if __name__ == "__main__":
    main()
