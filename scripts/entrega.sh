#!/usr/bin/env sh

if command -v pwsh >/dev/null 2>&1; then
    pwsh -NoProfile -File "$(dirname "$0")/entrega.ps1"
    exit $?
fi
if command -v powershell >/dev/null 2>&1; then
    powershell -NoProfile -File "$(dirname "$0")/entrega.ps1"
    exit $?
fi
echo "PowerShell no está disponible; use scripts/entrega.ps1 desde Windows." >&2
exit 1
