#!/usr/bin/env bash
# go.sh <expdir>   expdir contains manifest.json + case files; dir name == run name
#
# Needs the studio5000-sdk skill's vm.sh helper. Override its location with VM_SH.
set -euo pipefail
VM_SH="${VM_SH:-$HOME/.claude/skills/studio5000-sdk/scripts/vm.sh}"
if [[ ! -x "$VM_SH" ]]; then
  echo "vm.sh not found or not executable: $VM_SH (set VM_SH)" >&2
  exit 1
fi
HERE="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$1" && pwd)"; run="$(basename "$d")"
# vm.sh runs commands from the VM workspace, so workspace-relative paths work.
"$VM_SH" cmd "if exist projects\\$run rmdir /s /q projects\\$run & if exist out\\$run rmdir /s /q out\\$run" >/dev/null
"$VM_SH" put "$d" projects >/dev/null
"$VM_SH" run "$HERE/runner.py" "projects\\$run\\manifest.json"
mkdir -p "$HERE/results"; rm -rf "${HERE:?}/results/$run"
"$VM_SH" get "out/$run" "$HERE/results/" >/dev/null || true
