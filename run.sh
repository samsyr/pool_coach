#!/usr/bin/env bash
set -euo pipefail


# export QT_QPA_PLATFORM=wayland  # Set the platform to Wayland

export QT_QPA_PLATFORM=xcb
export POOL_COACH_DISPLAY_SIZE=${POOL_COACH_DISPLAY_SIZE:-960x540}
export POOL_COACH_THREADS=${POOL_COACH_THREADS:-4}

cd "$(dirname "$0")"
exec .venv/bin/python -m pool_coach "$@"
