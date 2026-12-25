#!/usr/bin/env bash
set -euo pipefail


# export QT_QPA_PLATFORM=wayland  # Set the platform to Wayland

export QT_QPA_PLATFORM=xcb

cd "$(dirname "$0")"
PYTHONPATH=src .venv/bin/python src/pool_coach.py
