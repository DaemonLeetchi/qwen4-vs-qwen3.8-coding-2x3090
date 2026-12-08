# Banc qualité : 24 tâches de code (Python, JS, PHP/Laravel)

Chaque tâche (`tasks/<id>/`) contient :
- `repo/` : le code de départ ;
- `task.json` : la consigne donnée à l'agent ;
- `hidden/` : les tests cachés, que l'agent ne voit pas ;
- `solution/` : une solution de référence.

`run.py validate` vérifie que chaque tâche **échoue au départ** et **réussit avec la solution** (16/16 validées le 29/11/2026).

| # | Tâche | Langage | Type | Diff. |
|---|---|---|---|---|
| 01 | jours ouvrés (bornes, week-ends) | Python | bugfix | ★ |
| 02 | cache LRU (récence + O(1)) | Python | bugfix + perf | ★★ |
| 03 | relevé bancaire CSV (guillemets, montants FR, Decimal) | Python | parsing | ★★ |
| 04 | CLI todo (priorités, done, filtres, compatibilité) | Python | feature | ★★ |
| 05 | factoriser un calcul de prix dupliqué dans 3 fichiers + TVA paramétrable | Python | refactor multi-fichiers | ★★★ |
| 06 | doublons d'emails en O(n²) sur 200 000 lignes | Python | performance | ★ |
| 07 | fuite entre clients en prod, à partir d'un ticket (ISSUE.md) | Python | debug | ★★ |
| 08 | fetch asynchrone avec limite de concurrence + timeout | Python | async | ★★★ |
| 09 | slugify d'après une spécification (accents, ligatures, troncature) | Python | spec → code | ★★ |
| 10 | stats de logs (normalisation des routes, p50/p95, taux d'erreur) | Python | feature + algo | ★★★ |
| 11 | dépôt SQLite : injections SQL, LIKE littéral, pagination | Python | sécurité | ★★★ |
| 12 | écrire des tests pour roman.py (notés par 7 mutants) | Python | écriture de tests | ★★ |
| 13 | debounce (this/args, leading/trailing, cancel/flush) | JS | bugfix + feature | ★★★ |
| 14 | routeur (paramètres, joker, query, priorité, 405) | JS | feature | ★★★ |
| 15 | store JSON : callbacks → async + écritures concurrentes | JS | refactor + concurrence | ★★★ |
| 16 | deepMerge : pollution de prototype, immutabilité | JS | sécurité | ★★ |

## Utilisation
```powershell
.\.venv\Scripts\python.exe bench\quality\run.py validate
.\.venv\Scripts\python.exe bench\quality\run.py run --agent opencode --label vllm-int8-opencode --attempts 2
.\.venv\Scripts\python.exe bench\quality\run.py run --agent opencode --label ollama-q4-opencode --base http://localhost:11434/v1 --model qwen3.8-agent
.\.venv\Scripts\python.exe bench\quality\run.py report
```
L'agent reçoit la consigne dans `TASK.md` et travaille dans une copie de la tâche, initialisée comme dépôt git (`runs/<label>/<tâche>/essaiN/`). Les journaux de l'agent et de la notation y sont conservés.

## Tâches PHP / Laravel (ajoutées le 01/12/2026)
Elles tournent **dans WSL** (Ubuntu 26.04), agents compris : l'agent doit pouvoir lancer `php artisan test` lui-même.
Chaque dossier de travail est une copie du squelette Laravel partagé (`~/bench-php/laravel-skeleton`, Laravel 13, PHPUnit 12, PHP 8.5),
sur laquelle on superpose `repo/`. Les dossiers de travail sont sur le disque Linux (`~/bench-php/runs`) : `/mnt/c` est trop lent pour `vendor/`.
La notation copie `hidden/` dans `tests_hidden/` avec sa propre config PHPUnit (`php-hidden-phpunit.xml`, SQLite en mémoire).

| # | Tâche | Type | Diff. |
|---|---|---|---|
| 17 | inscription à un événement : FormRequest, normalisation e-mail/téléphone, unicité par événement, événement complet/passé | validation | ★★ |
| 18 | tags sur les articles : migration + pivot en cascade, relation plusieurs-à-plusieurs, sync par slug, liste des articles publiés | feature Eloquent | ★★ |
| 19 | liste des commandes en N+1 → au plus 3 requêtes SQL, réponse identique | performance | ★★ |
| 20 | API de notes : assignation de masse, IDOR (403), injection SQL et LIKE littéral, routes sans auth | sécurité | ★★★ |
| 21 | catalogue : filtres, tri en liste blanche, pagination plafonnée, ressource API, liens qui gardent la query string | feature API | ★★★ |
| 22 | écrire les tests d'une classe IBAN (notés par 8 mutants) | écriture de tests | ★★ |
| 23 | ticket : relances envoyées au mauvais client (état d'un singleton qui fuit entre jobs du worker) + échéance du jour | debug | ★★ |
| 24 | calcul de prix copié dans contrôleur, commande et job → service unique + TVA configurable | refactor multi-fichiers | ★★★ |

Validées le 01/12/2026 : chaque tâche échoue au départ et réussit avec sa solution (8/8).

```bash
# Une fois : PHP (apt), puis le squelette Laravel et les agents dans WSL
bash /path/to/repo/bench/quality/php-setup.sh
npm config set prefix ~/.npm-global && npm install -g opencode-ai@1.19.6 @qwen-code/qwen-code@0.29.1
# Banc (depuis WSL, vLLM démarré côté Windows ; WSL joint Windows par la passerelle)
cd /path/to/repo
H=$(ip route | awk '/default/{print $3}')
python3 bench/quality/run.py validate --lang php
python3 -u bench/quality/run.py run --agent opencode --label vllm-int8-opencode-php --lang php --attempts 2 --base http://$H:8000/v1
python3 -u bench/quality/run.py run --agent qwen     --label vllm-int8-qwen-php     --lang php --attempts 2 --base http://$H:8000/v1
```
Sans `--lang`, `run.py` prend les tâches Python/JS sous Windows et les tâches PHP sous Linux.
Le `AGENTS.md` livré avec le squelette Laravel (il demande d'installer Laravel Boost) est retiré par `php-setup.sh`.
