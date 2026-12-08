"""Banc qualité : fait résoudre des tâches de code par un agent branché sur un modèle local,
puis note le résultat avec des tests cachés.

  python bench/quality/run.py validate                       # chaque tâche échoue au départ et passe avec sa solution
  python bench/quality/run.py run --agent opencode --label vllm-int8 [--tasks 01,05] [--attempts 2]
  python bench/quality/run.py report                         # tableau récapitulatif

Tâches PHP/Laravel (lang = "php") : à lancer depuis WSL avec python3, après bench/quality/php-setup.sh.
  python3 bench/quality/run.py validate --lang php
  python3 bench/quality/run.py run --agent opencode --label vllm-int8-opencode-php --lang php --attempts 2

Résultats : bench/quality/results.jsonl ; dossiers de travail : bench/quality/runs/<label>/...
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
TASKS = HERE / "tasks"
IS_WIN = os.name == "nt"
# Sous Linux (WSL), on travaille sur le disque Linux : /mnt/c est trop lent pour vendor/ de Laravel.
RUNS = Path(os.environ.get("BENCH_RUNS") or (HERE / "runs" if IS_WIN else Path.home() / "bench-php" / "runs"))
PHP_SKELETON = Path(os.environ.get("BENCH_PHP_SKELETON") or Path.home() / "bench-php" / "laravel-skeleton")
PHP_PHPUNIT_XML = HERE / "php-hidden-phpunit.xml"
RESULTS = HERE / "results.jsonl"
VENV_PY = PROJECT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
AGENTS_DIR = HERE / "agents"

INSTRUCTION = "Lis le fichier TASK.md a la racine du dossier courant et realise la tache demandee."
TASK_SUFFIX = (
    "\n\n---\nContexte : tu travailles dans le dossier courant (dépôt git). Fais les modifications "
    "directement dans les fichiers. Pour vérifier, tu peux lancer `python -m pytest -q` (Python) "
    "ou `node --test` (JavaScript). Travaille en autonomie sans poser de question et termine "
    "quand la tâche est faite. Ne modifie pas TASK.md.\n"
)
TASK_SUFFIX_PHP = (
    "\n\n---\nContexte : tu travailles dans le dossier courant, une application Laravel (dépôt git). "
    "Fais les modifications directement dans les fichiers. Pour vérifier, tu peux lancer "
    "`php artisan test` (base SQLite en mémoire). Pas d'accès réseau : n'installe aucun paquet. "
    "Travaille en autonomie sans poser de question et termine quand la tâche est faite. "
    "Ne modifie pas TASK.md.\n"
)


# --------------------------------------------------------------------------- agents
def agent_env():
    env = os.environ.copy()
    env["PATH"] = str(VENV_PY.parent) + os.pathsep + env.get("PATH", "")
    npm_global = Path.home() / ".npm-global" / "bin"   # agents installés sans sudo dans WSL
    if not IS_WIN and npm_global.is_dir():
        env["PATH"] = str(npm_global) + os.pathsep + env["PATH"]
    env["PYTHONUTF8"] = "1"
    return env


def agent_command(agent: str, base_url: str, model: str):
    """Retourne (argv, env) pour lancer l'agent en mode non interactif."""
    env = agent_env()
    if agent == "opencode":
        exe = shutil.which("opencode")
        cfg = json.loads((AGENTS_DIR / "opencode.json").read_text(encoding="utf-8"))
        cfg["provider"]["local"]["options"]["baseURL"] = base_url
        cfg["model"] = f"local/{model}"
        env["OPENCODE_CONFIG_CONTENT"] = json.dumps(cfg)
        env["OPENCODE_DISABLE_MODELS_FETCH"] = "1"   # pas de téléchargement du catalogue models.dev
        env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"    # n'importe pas les CLAUDE.md/skills de Claude Code
        return [exe, "run", "--model", f"local/{model}", INSTRUCTION], env
    if agent == "qwen":
        exe = shutil.which("qwen")
        env.update({"OPENAI_BASE_URL": base_url, "OPENAI_API_KEY": "local", "OPENAI_MODEL": model})
        # --model : sinon ~/.qwen/settings.json (model.name) l emporte sur OPENAI_MODEL
        return [exe, "--model", model, "--yolo", "-p", INSTRUCTION], env
    if agent == "aider":
        exe = shutil.which("aider")
        env.update({"OPENAI_API_BASE": base_url, "OPENAI_API_KEY": "local"})
        return [exe, "--model", f"openai/{model}", "--yes-always", "--no-auto-commits",
                "--no-show-model-warnings", "--message-file", "TASK.md"], env
    raise SystemExit(f"agent inconnu : {agent}")



def isolate_home(env, home: Path):
    """Dossier personnel neuf pour un essai : l'agent ne lit ni n'écrit la mémoire de l'utilisateur
    (~/.qwen/memories, ~/.qwen/projects/...). On n'y copie que la configuration (pas les notes)."""
    if home.exists():
        shutil.rmtree(home, ignore_errors=True)
    real = Path.home()
    (home / ".qwen").mkdir(parents=True)
    for name in ("settings.json", "output-language.md"):
        if (real / ".qwen" / name).exists():
            shutil.copy2(real / ".qwen" / name, home / ".qwen" / name)
    if (real / ".gitconfig").exists():
        shutil.copy2(real / ".gitconfig", home / ".gitconfig")
    env = {**env, "HOME": str(home)}
    if IS_WIN:
        env["USERPROFILE"] = str(home)
    return env

def kill_tree(proc):
    if IS_WIN:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:  # l'agent tourne dans son propre groupe de processus : on tue aussi php, node...
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run_proc(argv, cwd, env, timeout, log_path):
    t0 = time.perf_counter()
    # Git Bash exporte PWD ; OpenCode le préfère au vrai dossier courant et partirait de
    # la racine du projet. On l'aligne toujours sur le dossier de travail.
    env = {**env, "PWD": str(Path(cwd).resolve())}
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=not IS_WIN)
        try:
            rc = proc.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            rc, timed_out = -9, True
    return rc, timed_out, round(time.perf_counter() - t0, 1)


# --------------------------------------------------------------------------- tâches
def load_tasks(selection=None, lang=None):
    tasks = []
    for d in sorted(TASKS.iterdir()):
        if not (d / "task.json").exists():
            continue
        if selection and not any(d.name.startswith(s) for s in selection):
            continue
        t = json.loads((d / "task.json").read_text(encoding="utf-8"))
        if lang and t["lang"] != lang:
            continue
        # Sans --lang : Windows prend les tâches Python/JS, Linux (WSL) les tâches PHP.
        if not lang and (t["lang"] == "php") == IS_WIN:
            continue
        t["dir"] = d
        tasks.append(t)
    return tasks


def _force_rmtree(path: Path):
    def onexc(func, p, _exc):  # Git crée des fichiers en lecture seule sous Windows
        os.chmod(p, 0o700)
        func(p)
    shutil.rmtree(path, onexc=onexc)


def prepare_workdir(task, work: Path):
    if work.exists():
        _force_rmtree(work)
    if task["lang"] == "php":
        if IS_WIN:
            raise SystemExit("les tâches PHP se lancent depuis WSL (python3), voir l'en-tête de run.py")
        if not (PHP_SKELETON / "vendor").is_dir():
            raise SystemExit(f"squelette Laravel absent : {PHP_SKELETON} (lancer php-setup.sh)")
        work.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(PHP_SKELETON, work, symlinks=True)
        overlay(task["dir"] / "repo", work)
        suffix = TASK_SUFFIX_PHP
    else:
        shutil.copytree(task["dir"] / "repo", work)
        suffix = TASK_SUFFIX
    (work / "TASK.md").write_text(task["prompt"] + suffix, encoding="utf-8")
    git = ["git", "-c", "user.name=bench", "-c", "user.email=bench@local", "-c", "core.autocrlf=false"]
    subprocess.run(git + ["init", "-q"], cwd=work, check=True)
    subprocess.run(git + ["add", "-A"], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "etat initial"], cwd=work, check=True)


def overlay(src: Path, dst: Path):
    for p in src.rglob("*"):
        if p.is_file():
            target = dst / p.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)


def grade(task, work: Path):
    """Copie les tests cachés et les exécute. Retourne un dict de résultats."""
    hidden_dst = work / "tests_hidden"
    if hidden_dst.exists():
        shutil.rmtree(hidden_dst)
    shutil.copytree(task["dir"] / "hidden", hidden_dst)
    if task["lang"] == "php":  # config PHPUnit propre à la notation, indépendante de celle de l'agent
        shutil.copy2(PHP_PHPUNIT_XML, hidden_dst / "phpunit.xml")
    argv = shlex.split(task["test_cmd"])
    if argv[0] == "python":
        argv[0] = str(VENV_PY)
    log = work / "grade.raw.log"
    rc, timed_out, _ = run_proc(argv, work, agent_env(), 300, log)
    out = log.read_text(encoding="utf-8", errors="replace")
    if timed_out:
        out += "\n[TIMEOUT de la notation : 300 s]\n"
    (work / "grade.log").write_text(out, encoding="utf-8")
    passed = failed = None
    if task["lang"] == "python":
        mp, mf, me = (re.search(rf"(\d+) {w}", out) for w in ("passed", "failed", "error"))
        passed = int(mp[1]) if mp else 0
        failed = (int(mf[1]) if mf else 0) + (int(me[1]) if me else 0)
    elif task["lang"] == "php":
        passed, failed = parse_phpunit(out)
    else:
        mp, mf = re.search(r"(?:#|ℹ) pass (\d+)", out), re.search(r"(?:#|ℹ) fail (\d+)", out)
        passed, failed = (int(mp[1]) if mp else 0), (int(mf[1]) if mf else 0)
    total = passed + failed
    if timed_out:
        failed = max(failed, 1)
    total = passed + failed
    return {"ok": rc == 0 and not timed_out and failed == 0 and passed > 0, "tests_passed": passed,
            "tests_total": total, "score": round(passed / total, 3) if total else 0.0}


def parse_phpunit(out: str):
    """Résumé PHPUnit : « OK (5 tests, ...) » ou « Tests: 5, Assertions: 9, Errors: 1, Failures: 2. »"""
    ok = re.findall(r"^OK \((\d+) tests?", out, re.M)
    summary = re.findall(r"^Tests: (\d+),(.*)$", out, re.M)
    if summary and (not ok or out.rfind("Tests: ") > out.rfind("OK (")):
        total, rest = int(summary[-1][0]), summary[-1][1]
        bad = sum(int(n) for n in re.findall(r"(?:Errors|Failures): (\d+)", rest))
        return max(total - bad, 0), bad
    if ok:
        return int(ok[-1]), 0
    return 0, 0   # erreur fatale (syntaxe, classe absente...) : aucun test exécuté


def diff_stats(work: Path):
    r = subprocess.run(["git", "diff", "--shortstat", "HEAD"], cwd=work, capture_output=True, text=True)
    u = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=work,
                       capture_output=True, text=True)
    return r.stdout.strip(), len([x for x in u.stdout.splitlines() if not x.startswith("tests_hidden")])


# --------------------------------------------------------------------------- commandes
def cmd_validate(args):
    ok_all = True
    for t in load_tasks(args.tasks, args.lang):
        work = RUNS / "_validate" / t["id"]
        prepare_workdir(t, work)
        before = grade(t, work)
        overlay(t["dir"] / "solution", work)
        after = grade(t, work)
        good = (not before["ok"]) and after["ok"]
        ok_all &= good
        print(f"{'OK ' if good else 'KO '} {t['id']:28s} départ {before['tests_passed']}/{before['tests_total']}"
              f"  solution {after['tests_passed']}/{after['tests_total']}")
    print("==> toutes les tâches sont valides" if ok_all else "==> PROBLÈME : voir les lignes KO")
    return 0 if ok_all else 1


def cmd_run(args):
    tasks = load_tasks(args.tasks, args.lang)
    exe = agent_command(args.agent, args.base, args.model)[0][0]
    vr = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60)
    agent_version = (vr.stdout.strip().splitlines() or ["?"])[-1]
    print(f"{len(tasks)} tâches x {args.attempts} essai(s), agent={args.agent} {agent_version}, label={args.label}")
    done = set()
    if args.resume and RESULTS.exists():
        for l in RESULTS.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                if r["label"] == args.label:
                    done.add((r["task"], r["attempt"]))
        print(f"reprise : {len(done)} essai(s) déjà faits, ignorés")
    with open(RESULTS, "a", encoding="utf-8") as res:
        for attempt in range(1, args.attempts + 1):
            for t in tasks:
                if (t["id"], attempt) in done:
                    continue
                work = RUNS / args.label / t["id"] / f"essai{attempt}"
                prepare_workdir(t, work)
                argv, env = agent_command(args.agent, args.base, args.model)
                if args.isolate:   # mémoire de l'agent repartie de zéro à chaque essai
                    env = isolate_home(env, work.parent / f"home{attempt}")
                rc, timed_out, dur = run_proc(argv, work, env, t["timeout_s"], work.parent / f"agent{attempt}.log")
                g = grade(t, work)
                shortstat, new_files = diff_stats(work)
                rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "label": args.label, "agent": args.agent,
                       "agent_version": agent_version,
                       "model": args.model, "isolated": bool(args.isolate), "task": t["id"], "category": t["category"],
                       "difficulty": t["difficulty"], "attempt": attempt, "agent_rc": rc,
                       "timed_out": timed_out, "duration_s": dur, "diff": shortstat,
                       "new_files": new_files, **g}
                res.write(json.dumps(rec, ensure_ascii=False) + "\n")
                res.flush()
                mark = "✅" if g["ok"] else ("⏱️" if timed_out else "❌")
                print(f"{mark} essai {attempt} {t['id']:28s} {g['tests_passed']}/{g['tests_total']} "
                      f"tests  {dur:6.0f} s", flush=True)
    return cmd_report(argparse.Namespace(label=[args.label]))


def cmd_report(args):
    if not RESULTS.exists():
        print("aucun résultat")
        return 0
    recs = [json.loads(l) for l in RESULTS.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.label:
        recs = [r for r in recs if r["label"] in args.label]
    labels = sorted({r["label"] for r in recs})
    tasks = sorted({r["task"] for r in recs})
    print("| tâche | " + " | ".join(labels) + " |")
    print("|---|" + "---|" * len(labels))
    for t in tasks:
        cells = []
        for lb in labels:
            rs = [r for r in recs if r["label"] == lb and r["task"] == t]
            cells.append(f"{sum(r['ok'] for r in rs)}/{len(rs)} ({sum(r['score'] for r in rs) / len(rs):.0%})"
                         if rs else "—")
        print(f"| {t} | " + " | ".join(cells) + " |")
    tot = []
    for lb in labels:
        rs = [r for r in recs if r["label"] == lb]
        tot.append(f"**{sum(r['ok'] for r in rs)}/{len(rs)}** réussies, tests {sum(r['score'] for r in rs) / len(rs):.0%}, "
                   f"{sum(r['duration_s'] for r in rs) / len(rs):.0f} s/tâche")
    print("| **total** | " + " | ".join(tot) + " |")
    return 0


def main():
    # Sortie redirigée vers un fichier sous Windows = cp1252, qui ne sait pas écrire ✅/❌.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--tasks", type=lambda s: s.split(","))
    v.add_argument("--lang", choices=["python", "javascript", "php"])
    r = sub.add_parser("run")
    r.add_argument("--agent", required=True, choices=["opencode", "qwen", "aider"])
    r.add_argument("--label", required=True)
    r.add_argument("--base", default="http://localhost:8000/v1")
    r.add_argument("--model", default="qwen3.8-27b")
    r.add_argument("--attempts", type=int, default=1)
    r.add_argument("--tasks", type=lambda s: s.split(","))
    r.add_argument("--lang", choices=["python", "javascript", "php"])
    r.add_argument("--resume", action="store_true", help="ignore les essais déjà présents pour ce label")
    r.add_argument("--isolate", action="store_true",
                   help="dossier personnel neuf par essai (mémoire de l'agent isolée de celle de l'utilisateur)")
    p = sub.add_parser("report")
    p.add_argument("--label", nargs="*")
    a = ap.parse_args()
    sys.exit({"validate": cmd_validate, "run": cmd_run, "report": cmd_report}[a.cmd](a))


if __name__ == "__main__":
    main()
