#!/usr/bin/env bash
set -euo pipefail


# export QT_QPA_PLATFORM=wayland  # Set the platform to Wayland

export QT_QPA_PLATFORM=xcb
export POOL_COACH_DISPLAY_SIZE=1800x900

cd "$(dirname "$0")"
exec .venv/bin/python -m pool_coach "$@"
