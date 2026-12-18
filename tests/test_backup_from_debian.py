import hashlib
import json
import os
import subprocess


def test_backup_script_reuses_ssh_control_connection(tmp_path):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    ssh_log = tmp_path / "ssh.jsonl"
    scp_log = tmp_path / "scp.jsonl"
    backup_content = b"database backup"
    checksum = hashlib.sha256(backup_content).hexdigest()

    ssh_stub = f"""#!/usr/bin/env python3
import json
import sys

with open({str(ssh_log)!r}, "a") as log:
    log.write(json.dumps(sys.argv[1:]) + "\\n")

arguments = sys.argv[1:]
if "-O" in arguments:
    raise SystemExit(0)
if any(argument.startswith("sha256sum ") for argument in arguments):
    print({checksum!r} + "  /home/radino/Documents/Docker_db_file/trip_planner/db-test.sqlite3")
else:
    print("BACKUP_FILE=/home/radino/Documents/Docker_db_file/trip_planner/db-test.sqlite3")
"""
    scp_stub = f"""#!/usr/bin/env python3
import json
import sys
from pathlib import Path

with open({str(scp_log)!r}, "a") as log:
    log.write(json.dumps(sys.argv[1:]) + "\\n")
Path(sys.argv[-1]).write_bytes({backup_content!r})
"""
    for name, contents in (("ssh", ssh_stub), ("scp", scp_stub)):
        executable = fake_bin / name
        executable.write_text(contents, encoding="utf-8")
        executable.chmod(0o755)

    environment = os.environ.copy()
    environment["PATH"] = f"{fake_bin}{os.pathsep}{environment['PATH']}"
    environment["LOCAL_BACKUP_DIR"] = str(tmp_path / "backups")
    environment["TMPDIR"] = str(tmp_path)

    result = subprocess.run(
        ["/bin/bash", "scripts/backup_from_debian.sh"],
        capture_output=True,
        text=True,
        env=environment,
    )
    assert result.returncode == 0, result.stderr

    ssh_calls = [json.loads(line) for line in ssh_log.read_text().splitlines()]
    scp_call = json.loads(scp_log.read_text().splitlines()[0])
    connection_calls = [arguments for arguments in ssh_calls if "-O" not in arguments]
    assert len(connection_calls) == 2
    assert len(ssh_calls) == 3

    calls = connection_calls + [scp_call]
    control_paths = []
    for arguments in calls:
        options = [
            arguments[index + 1]
            for index, argument in enumerate(arguments[:-1])
            if argument == "-o"
        ]
        assert "ControlMaster=auto" in options
        assert "ControlPersist=10m" in options
        control_path = next(
            option.removeprefix("ControlPath=")
            for option in options
            if option.startswith("ControlPath=")
        )
        control_paths.append(control_path)

    assert len(set(control_paths)) == 1
    assert not list(tmp_path.glob("tp-ssh.*"))
    assert (tmp_path / "backups" / "db-test.sqlite3").read_bytes() == backup_content
