#!/usr/bin/env bash
#
# Database backup for the trip planner.
#
# Two ways to use it:
#   - On the host where the app runs, it writes the copy to BACKUP_DIR.
#   - On another host, the copy is obtained by transferring the file from
#     the host that ran the backup.
#
# Environment variables (all optional):
#   COMPOSE       Compose command. Default: docker compose
#   BACKUP_DIR    Destination folder. Default: $HOME/Documents
#                 Must be outside the project: backups are never versioned.
#   BACKUP_KEEP   Number of copies to keep. Default: 14
#
# Cron example: 0 3 * * * COMPOSE="docker compose -f compose.yaml" /path/to/trip_planner/scripts/backup.sh
set -euo pipefail

cd "$(dirname "$0")/.."
read -r -a compose_cmd <<< "${COMPOSE:-docker compose}"
destination="${BACKUP_DIR:-$HOME/Documents}"
keep="${BACKUP_KEEP:-14}"

project_root="$(pwd -P)"
destination_real="$(realpath -m -- "$destination")"
if [[ "$destination_real" == "$project_root" || "$destination_real" == "$project_root"/* ]]; then
    echo "Backup recusado: BACKUP_DIR aponta para dentro do projeto ($destination_real). Escolha uma pasta fora do repositório." >&2
    exit 1
fi

if [[ -z "$("${compose_cmd[@]}" ps --status running -q app)" ]]; then
    echo "Backup falhou: o serviço app não está em execução. Suba o app antes de gerar a cópia." >&2
    exit 1
fi

stamp="$(date +%Y%m%d-%H%M%S)"
temp="/tmp/backup-$stamp.sqlite3"
file="$destination/db-$stamp.sqlite3"

# SQLite backup API: consistent while the app runs (AGENTS.md section 12).
copy_py='import sqlite3, sys
source = sqlite3.connect("/data/db.sqlite3")
target = sqlite3.connect(sys.argv[1])
source.backup(target)
print(target.execute("PRAGMA integrity_check").fetchone()[0])
target.close()
source.close()'

trap '"${compose_cmd[@]}" exec -T app rm -f "$temp" || true' EXIT

mkdir -p "$destination"
result="$("${compose_cmd[@]}" exec -T app python -c "$copy_py" "$temp")"
if [[ "$result" != "ok" ]]; then
    echo "Backup falhou na verificação de integridade: $result" >&2
    exit 1
fi

container="$("${compose_cmd[@]}" ps -q app)"
docker cp "$container:$temp" "$file"

ls -1t "$destination"/db-*.sqlite3 | tail -n +"$((keep + 1))" | xargs -r rm --
echo "Backup salvo em $file (mantidas as $keep cópias mais recentes)."
