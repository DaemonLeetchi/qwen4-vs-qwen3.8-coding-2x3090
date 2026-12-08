#!/usr/bin/env bash
# Prépare, dans WSL, le squelette Laravel partagé par les tâches PHP du banc qualité.
# Usage (depuis WSL) : bash /path/to/repo/bench/quality/php-setup.sh
# Prérequis (apt) : php-cli php-mbstring php-xml php-curl php-sqlite3 php-zip php-intl php-bcmath composer unzip
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="${BENCH_PHP_SKELETON:-$HOME/bench-php/laravel-skeleton}"
VERSION="${LARAVEL_VERSION:-13.*}"
if [ ! -d "$DEST" ]; then
  mkdir -p "$(dirname "$DEST")"
  composer create-project --no-interaction --prefer-dist "laravel/laravel:$VERSION" "$DEST"
fi
cd "$DEST"
# AGENTS.md / CLAUDE.md du squelette demandent à l'agent d'installer Laravel Boost (réseau) : hors sujet ici.
rm -f AGENTS.md CLAUDE.md
cp -r "$HERE/php-base/." "$DEST/"
php artisan --version
vendor/bin/phpunit --version | head -1
