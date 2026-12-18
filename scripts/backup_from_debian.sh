#!/usr/bin/env bash
#
# Create a database backup on the Debian host and pull it to this computer.
set -euo pipefail

remote="radino@192.168.0.117"
remote_project_dir="/home/radino/Scrips/trip_planner"
remote_backup_dir="/home/radino/Documents/Docker_db_file/trip_planner"
local_backup_dir="${LOCAL_BACKUP_DIR:-$HOME/Documents/Docker_db_file/trip_planner}"
backup_keep="${BACKUP_KEEP:-14}"

for command in ssh scp sha256sum realpath sed; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "Comando necessário não encontrado: $command" >&2
        exit 1
    fi
done

if [[ ! "$backup_keep" =~ ^[1-9][0-9]*$ ]]; then
    echo "BACKUP_KEEP deve ser um inteiro positivo." >&2
    exit 1
fi

project_root="$(cd "$(dirname "$0")/.." && pwd -P)"
destination_real="$(realpath -m -- "$local_backup_dir")"
if [[ "$destination_real" == "$project_root" || "$destination_real" == "$project_root"/* ]]; then
    echo "Backup recusado: LOCAL_BACKUP_DIR aponta para dentro do projeto." >&2
    exit 1
fi

mkdir -p "$local_backup_dir"

control_dir="$(mktemp -d "${TMPDIR:-/tmp}/tp-ssh.XXXXXX")"
control_socket="$control_dir/c"
temporary_file=""
cleanup() {
    ssh -S "$control_socket" -O exit "$remote" >/dev/null 2>&1 || true
    if [[ -n "$temporary_file" ]]; then
        rm -f -- "$temporary_file"
    fi
    rm -f -- "$control_socket"
    rmdir -- "$control_dir"
}
trap cleanup EXIT

ssh_options=(-o ControlMaster=auto -o "ControlPath=$control_socket" -o ControlPersist=10m)

remote_command="cd '$remote_project_dir' &&
COMPOSE='docker compose -f compose.yaml' BACKUP_DIR='$remote_backup_dir' BACKUP_KEEP='$backup_keep' bash scripts/backup.sh &&
printf 'BACKUP_FILE=%s\\n' \"\$(ls -1t '$remote_backup_dir'/db-*.sqlite3 | head -n 1)\""
# These trusted host paths are intentionally expanded into the command run on Debian.
# shellcheck disable=SC2029
remote_output="$(ssh "${ssh_options[@]}" "$remote" "$remote_command")"
remote_file="$(printf '%s\n' "$remote_output" | sed -n 's/^BACKUP_FILE=//p')"

if [[ -z "$remote_file" ]]; then
    echo "Não foi possível identificar o arquivo de backup criado no Debian." >&2
    exit 1
fi

case "$remote_file" in
    "$remote_backup_dir"/db-*.sqlite3) ;;
    *)
        echo "Caminho de backup inesperado retornado pelo Debian: $remote_file" >&2
        exit 1
        ;;
esac

printf '%s\n' "$remote_output" | sed '/^BACKUP_FILE=/d'

filename="${remote_file##*/}"
local_file="$local_backup_dir/$filename"
temporary_file="$(mktemp "$local_backup_dir/.${filename}.XXXXXX")"

scp "${ssh_options[@]}" "$remote:$remote_file" "$temporary_file"

# remote_file is restricted to the expected backup directory and filename above.
# shellcheck disable=SC2029
remote_checksum="$(ssh "${ssh_options[@]}" "$remote" "sha256sum '$remote_file'" | sed 's/[[:space:]].*$//')"
local_checksum="$(sha256sum "$temporary_file" | sed 's/[[:space:]].*$//')"
if [[ "$remote_checksum" != "$local_checksum" ]]; then
    echo "Falha na verificação de integridade da transferência do backup." >&2
    exit 1
fi

mv -f -- "$temporary_file" "$local_file"
temporary_file=""
printf 'Backup copiado e verificado: %s\n' "$local_file"
