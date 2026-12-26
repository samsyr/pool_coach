#!/usr/bin/env bash
set -euo pipefail

export QT_QPA_PLATFORM=xcb
export POOL_COACH_DISPLAY_SIZE=${POOL_COACH_DISPLAY_SIZE:-960x540}
export POOL_COACH_THREADS=${POOL_COACH_THREADS:-4}

cd "$(dirname "$0")"

# Pelkän tiedostonimen pitää löytyä projektin conf/sample_videos/ -hakemistosta.
# Esimerkkejä: ./run.sh demo.mp4 | ./run.sh /polku/video.mp4 | ./run.sh 0
# Ilman lähdettä käytetään sovelluksen oletusvideota.
if [[ $# -gt 0 && $1 != -* ]]; then
    set -- --source "$@"
fi

args=()
while (($#)); do
    case "$1" in
        --source)
            if (($# < 2)) || [[ $2 == -* ]]; then
                printf 'Anna lähteeksi videotiedosto tai kameran numero.\n' >&2
                exit 2
            fi
            source_arg=$2
            shift
            ;;
        --source=*) source_arg=${1#--source=} ;;
        *) args+=("$1"); shift; continue ;;
    esac
    shift
    if [[ ! $source_arg =~ ^[0-9]+$ ]]; then
        if [[ $source_arg != */* ]]; then
            source_arg="$PWD/conf/sample_videos/$source_arg"
        fi
        if [[ ! -f $source_arg || ! -r $source_arg ]]; then
            printf 'Videota ei löydy tai sitä ei voi lukea: %s\n' "$source_arg" >&2
            exit 2
        fi
    fi
    args+=(--source "$source_arg")
done

exec .venv/bin/python -m pool_coach "${args[@]}"
