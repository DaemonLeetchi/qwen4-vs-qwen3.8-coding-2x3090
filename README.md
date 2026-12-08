# Qwen4-35B-A3B vs Qwen3.8-27B as a local coding agent on 2× RTX 3090 (Windows + WSL2, vLLM)

Field report from a home setup: a 100 % local coding agent (Qwen Code) served by vLLM with tensor parallelism on two RTX 3090 cards, under Windows 11 with WSL2 and Docker Desktop.
It compares **Qwen3.8-27B (INT8 W8A16)** with **Qwen4-35B-A3B (community W4A16 build)** on speed and on a private benchmark of **24 realistic coding tasks**: Python, JavaScript and PHP/Laravel, graded by hidden tests. The tasks are published here.

**TL;DR**

| | Qwen3.8-27B INT8 W8A16 | **Qwen4-35B-A3B W4A16, `reasoning_effort=low`** |
|---|---|---|
| Coding benchmark (24 tasks × 2 attempts) | 44/48 | **45/48** |
| Average agent time per task | 308 s | **104 s** (≈3× faster) |
| Prefill (8k–128k tokens) | ~1 200–1 700 t/s | **~6 650–7 230 t/s** |
| Decode, single stream | 70–97 t/s | **122–151 t/s** |
| Time to first token, agent turn (prefix cache) | 3.1–4.5 s | **0.6–0.8 s** |
| Weights per GPU | ~14 GB | 11.9 GiB |

With the default `reasoning_effort=high`, Qwen4 was **slower** than the 27B on wall-clock time. It thinks very long on some tasks, without a better score. `low` was the key setting (see below).

---

## Hardware and software

- **GPUs:** 2× RTX 3090 24 GB, PCIe 4.0 x8 each, **no NVLink, no P2P** (`NCCL_P2P_DISABLE=1`). The display runs on the iGPU. Power limit **300 W per card** (see [Power limit](#power-limit-350-w-vs-300-w)).
- **Host:** Ryzen 9 7900X, 64 GB RAM (WSL2 limited to 48 GB), NVMe.
- **OS:** Windows 11, WSL2 (Ubuntu 26.04, kernel 6.18), Docker Desktop 29.8, NVIDIA driver 610.88.
- **Serving:** vLLM, tensor parallel = 2. Qwen3.8-27B uses `vllm/vllm-openai:v0.33.0`. Qwen4 uses `vllm/vllm-openai:qwen4`, pinned to digest `sha256:63a160daa7b2c7eac713d2097c6d84d52d4ccf9a935788acdd610a563d39d286` (the one tested by the recipe author).
- **Agent:** [Qwen Code](https://github.com/QwenLM/qwen-code) 0.29.1 (Windows, Python/JS tasks) and 0.29.6 (WSL, PHP tasks), headless `--yolo -p`, temperature 0.6.

### Models

| | Checkpoint | Notes |
|---|---|---|
| Qwen3.8-27B | [`lued/Qwen3.8-27B-INT8-W8A16-MTP`](https://huggingface.co/lued/Qwen3.8-27B-INT8-W8A16-MTP) | dense, INT8 weights, MTP head (3 draft tokens), FP8 KV cache, 262k context |
| Qwen4-35B-A3B | [`Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE`](https://huggingface.co/Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE) | MoE (3B active), routed experts INT4 (W4A16), attention BF16, 20B n-gram table in FP8 **read from disk** (`--engram-config.disk_offload=true`), MTP, 262k context |

The Qwen4 setup follows the excellent day-0 recipe [tonyd2wild/Qwen4-35B-A3B-RTX3090](https://github.com/tonyd2wild/Qwen4-35B-A3B-RTX3090) ("tier 1", no P2P), with three changes measured here:
`num_speculative_tokens` 1 → **2**, `--max-num-batched-tokens` 2048 → **8192**, and a server-side default `--default-chat-template-kwargs={"reasoning_effort":"low"}`.
Both compose files are in [`compose/`](compose/).

---

## Speed (`bench/speed.py`)

Single stream, synthetic code prompts, 512 generated tokens. "Agent" = 10 turns of a growing conversation (23k → 60k tokens) with the prefix cache on. Raw data: [`results/speed.jsonl`](results/speed.jsonl).

| Configuration | Prefill 8k / 32k / 128k (t/s) | Decode, sweep | Decode, agent turns | TTFT, agent turn |
|---|---|---|---|---|
| Qwen3.8-27B INT8, MTP=3, 300 W | 1 697 / 1 577 / 1 203 | 70–81 t/s | 84–97 t/s | 3.2–4.5 s |
| Qwen4 W4A16, MTP=1, batch 2048 (recipe default) | 5 819 / 5 681 / 5 527 | 115–121 t/s | 112–133 t/s | 0.70–0.88 s |
| **Qwen4 W4A16, MTP=2, batch 8192 (kept)** | **7 230 / 7 030 / 6 657** | **136–147 t/s** | **122–151 t/s** | **0.62–0.79 s** |
| Qwen4 W4A16, MTP=3, batch 8192 | 7 177 / 7 006 / 6 606 | 127–141 t/s | 144–159 t/s | 0.61–0.75 s |

- **MTP=2 vs MTP=3:** roughly equal. The 3rd draft token is accepted only 17–25 % of the time and it costs KV cache, so I kept 2. With MTP=2, the KV cache holds ~497k tokens (1.9× the 262k context).
- **Recipe vs WSL2 without P2P:** the recipe author reports ~151 t/s single-stream without NVLink (MTP=1). I measured 115–121 t/s with the same settings under WSL2. WSL2 also logs `Pinned host memory is not available on this platform` (pageable host memory for the n-gram rows). This is not blocking, but probably part of the gap.
- **Power:** at 300 W per card, the GPUs averaged ~260 W during agent work. A MoE with 3B active parameters is bound by communication and latency, not by compute.
- **Startup:** ~2.5 min for the first start (JIT), ~1 min after that.

---

## Coding benchmark (`bench/quality/`)

24 tasks written for this setup (task statements in French), each with a starting repo, a prompt, **hidden tests** the agent never sees, and a reference solution. `run.py validate` checks that every task fails at the start and passes with the reference solution.

- **Python (12):** bug fixes, an LRU cache, CSV parsing with French amounts, a CLI, a multi-file refactor, an O(n²) fix, a prod bug from a ticket, async with concurrency limits, slugify from a spec, log stats, SQL injection, and writing tests (graded by mutants).
- **JavaScript (4):** a debounce function, a router (params, wildcard, priority, 405), callbacks → async with concurrent writes, and a prototype-pollution-safe deepMerge.
- **PHP/Laravel 13 (8, run inside WSL):** FormRequest validation, a many-to-many relation, N+1 queries → at most 3 queries, API security (mass assignment, IDOR, SQL injection), a filtered and sorted catalogue API, writing tests (graded by mutants), a singleton leaking state between queue jobs, and a pricing refactor.

Each task gets 2 attempts. A task counts as passed only if **all** hidden tests pass. Raw data: [`results/quality.jsonl`](results/quality.jsonl).

### Results

| | Python/JS (32) | PHP/Laravel (16) | **Total** | Hidden tests passed | Avg agent time per task |
|---|---|---|---|---|---|
| Qwen Code + Qwen3.8-27B INT8 | 28/32 | 16/16 | **44/48** | 98.6 % | 308 s |
| OpenCode + Qwen3.8-27B INT8 | — | — | **42/48** | 95.1 % | 203 s |
| **Qwen Code + Qwen4-35B-A3B W4A16, `low`** | **30/32** | **15/16** | **45/48** | **99.0 %** | **104 s** |
| Qwen Code + Qwen4, `high` (stopped after 14 attempts) | 13/14 | — | — | 99 % | 146 s |

<details><summary>Per task (passed attempts · average time)</summary>

| Task | Qwen3.8-27B INT8 | Qwen4-35B-A3B W4A16 low |
|---|---|---|
| 01-py-jours-ouvres | 2/2 · 110 s | 2/2 · 26 s |
| 02-py-cache-lru | 2/2 · 70 s | 2/2 · 46 s |
| 03-py-releve-bancaire | 2/2 · 84 s | 2/2 · 34 s |
| 04-py-cli-todo | 2/2 · 138 s | 2/2 · 35 s |
| 05-py-refacto-prix | 1/2 · 171 s | 1/2 · 64 s |
| 06-py-perf-doublons | 2/2 · 72 s | 2/2 · 73 s |
| 07-py-bug-prod-config | 2/2 · 119 s | 2/2 · 26 s |
| 08-py-async-concurrence | 2/2 · 138 s | 2/2 · 42 s |
| 09-py-slugify-spec | 2/2 · 139 s | 2/2 · 64 s |
| 10-py-stats-logs | 2/2 · 107 s | 2/2 · 28 s |
| 11-py-sql-securite | 2/2 · 117 s | 2/2 · 47 s |
| 12-py-ecrire-tests | 2/2 · 324 s | 2/2 · 117 s |
| 13-js-debounce | 1/2 · 301 s | 2/2 · 100 s |
| 14-js-routeur | 0/2 · 344 s | 1/2 · 188 s |
| 15-js-store-async | 2/2 · 164 s | 2/2 · 59 s |
| 16-js-fusion-securite | 2/2 · 148 s | 2/2 · 125 s |
| 17-php-inscription-validation | 2/2 · 493 s | 2/2 · 256 s |
| 18-php-relation-tags | 2/2 · 441 s | 1/2 · 43 s |
| 19-php-perf-n-plus-1 | 2/2 · 218 s | 2/2 · 115 s |
| 20-php-securite-notes | 2/2 · 715 s | 2/2 · 173 s |
| 21-php-api-catalogue | 2/2 · 1066 s | 2/2 · 184 s |
| 22-php-ecrire-tests | 2/2 · 777 s | 2/2 · 149 s |
| 23-php-bug-relances | 2/2 · 532 s | 2/2 · 60 s |
| 24-php-refacto-prix | 2/2 · 614 s | 2/2 · 440 s |

</details>

**Qwen4's three failures:**
- **05:** after the refactor, the VAT rate was still hard-coded (`Decimal("0.20")`) in the 3 calling modules.
- **14:** a named route parameter accepted an empty value.
- **18:** the JSON response leaked the Eloquent `pivot` field.

### The reasoning effort matters more than the model

With the default `reasoning_effort=high`, Qwen4 was **13 % slower than the 27B** on the first 10 tasks. It was faster on 7 of them, but it thought for several minutes on 3 (e.g. 248 s vs 50 s on task 03). Switching the server default to `low` cut the average time per task by ~2.3× and did not lower the score.
On a small test prompt, `low` produced 34 % fewer tokens than `high`, with the same answer.

### Pitfall: agents with automatic memory contaminate benchmarks

Qwen Code writes **automatic memory notes** to `~/.qwen/memories` (global) and `~/.qwen/projects/<dir>/memory`, and reads them back in later sessions. During the first Qwen4 PHP run, it wrote a note about a pitfall it had just debugged (a silent SQLite `ORDER BY` on a non-existent column, which is exactly the trap of task 21). That note was visible to all later attempts. It also polluted the user's personal memory with benchmark notes.

`run.py run --isolate` now gives each attempt a **fresh home directory** with only a copy of the agent config. The PHP numbers above come from this isolated run. For the record, the non-isolated run scored 16/16 at 262 s per task. The isolated run was actually *faster* (178 s per task): run-to-run variance dominates, and task 21 took 998, 177, 104 and 263 s over 4 attempts.
**If you benchmark agents that have memory, isolate them.**

---

## Power limit: 350 W vs 300 W

Each run uses `bench/power/power_test.py`: the speed benchmark, then 10 min of sustained generation to reach thermal equilibrium, with `nvidia-smi` logged every second. Temperatures and power are averaged over the last 5 min. Raw data: [`results/power-limit.jsonl`](results/power-limit.jsonl).

| Model @ limit | Prefill 32k / 128k | Decode, sweep | Decode, agent turns | Sustained decode | GPU0 / GPU1 °C | Power (both GPUs, sustained) |
|---|---|---|---|---|---|---|
| Qwen3.8-27B @ 350 W | 1 642 / 1 253 t/s | 78.4 t/s | 95.5 t/s | 80.9 t/s | 67.9 / 60.2 | 646 W |
| Qwen3.8-27B @ 300 W | 1 577 / 1 203 t/s | 76.1 t/s | 94.4 t/s | 82.1 t/s | 67.0 / 58.0 | 596 W |
| Qwen4-35B-A3B @ 350 W | 7 269 / 6 897 t/s | 143.9 t/s | 163.9 t/s | 154.8 t/s | 69.9 / 53.9 | 525 W |
| Qwen4-35B-A3B @ 300 W | 7 282 / 6 823 t/s | 139.4 t/s | 147.2 t/s | 148.6 t/s | 68.9 / 53.5 | 510 W |

- **Qwen3.8-27B (dense):** it hits the limit. At 300 W, prefill drops by ~4 %, decode stays the same, and you save 50 W.
- **Qwen4-35B-A3B (MoE, 3B active):** it stays around **255–270 W per card under sustained load, even with a 350 W limit**. A 300 W limit only clips short peaks: prefill is unchanged and decode drops by ~4 % (up to ~10 % on short agent turns), for only ~15 W saved.
- **Qwen4 at 300 W vs the 27B at 300 W:** ~85 W less, for ~1.8× the decode speed and ~4.5× the prefill speed.

---

## Caveats

- **This is one machine, 24 tasks and 2 attempts each.** Times vary a lot from one attempt to the next, so read the averages as orders of magnitude. A 44 vs 45 score difference is noise. The useful signals are "at least as good" and "~3× faster".
- **The Qwen4 build is INT4 for the experts.** The author reports 92.7 % top-1 agreement with Qwen's official FP8 checkpoint. I did not see a quality problem on these tasks, but they are short and self-contained.
- **The 27B quality runs date from Nov 30 to Dec 1, 2026, at a 350 W limit and without memory isolation.** No benchmark memory notes from that period were found. The Qwen4 runs (Dec 8) were at 300 W.
- **Temperature 0.6** is my everyday setting. Qwen recommends 1.0 for thinking mode, and I did not test that.
- **Qwen Code version:** the Python/JS runs used 0.29.1 on Windows, the PHP runs used 0.29.6 in WSL.

## Reproduce

1. Start one of the compose files, e.g. `docker compose -f compose/qwen4-w4a16.yml up -d`. The model goes into a Docker volume named `hf-cache`, and the image digest is pinned.
2. Measure speed: `python bench/speed.py --model qwen4-35b-a3b --label mytest`.
3. Run the quality benchmark: `python bench/quality/run.py validate`, then `python bench/quality/run.py run --agent qwen --model qwen4-35b-a3b --label mytest --attempts 2 --isolate`. For the PHP tasks, run `bench/quality/php-setup.sh` once inside WSL/Linux, then add `--lang php`. See [`bench/quality/README.md`](bench/quality/README.md) (in French).
4. Get the per-task table: `python bench/quality/run.py report --label mytest`.

## License

MIT, for the scripts and the tasks. The tasks are now public, so they may end up in future models' training data. Keep that in mind if you reuse them as a "private" benchmark.

---

<details><summary>🇫🇷 Résumé en français</summary>

Sur 2× RTX 3090 (Windows 11 + WSL2, vLLM TP=2, sans P2P), **Qwen4-35B-A3B (build communautaire W4A16) avec `reasoning_effort=low`** fait au moins aussi bien que Qwen3.8-27B INT8 sur un banc de 24 tâches de code (45/48 contre 44/48), en étant environ **3 fois plus rapide** par tâche. Il lit le prompt environ 4 fois plus vite (~7 000 t/s) et génère environ 1,6 fois plus vite (~145 t/s).
Avec la réflexion par défaut (`high`), il était au contraire plus lent que le 27B.
Attention aux agents à mémoire automatique (Qwen Code) : il faut les isoler pendant un banc (`--isolate`).

</details>
