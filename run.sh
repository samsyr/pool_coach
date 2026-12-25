#!/usr/bin/env bash
set -euo pipefail


# export QT_QPA_PLATFORM=wayland  # Set the platform to Wayland

export QT_QPA_PLATFORM=xcb

cd "$(dirname "$0")"
exec .venv/bin/python -m pool_coach "$@"
