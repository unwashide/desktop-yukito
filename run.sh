#!/usr/bin/env bash
set -euo pipefail
base=$(dirname "$(readlink -f -- "$0")")
if [[ -f "$base/.yukino-install" ]]; then
    export YUKINO_INSTALLED=1
fi
# Software rendering avoids a persistent GPU context and large driver caches.
export QT_QUICK_BACKEND=${YUKINO_RENDERER:-software}
export QT_QPA_PLATFORM=wayland
if [[ "$QT_QUICK_BACKEND" == software ]]; then
    # This process needs only wl_shm. Avoid creating an unused GLX/EGL context.
    unset __GLX_VENDOR_LIBRARY_NAME DISPLAY
    export __EGL_VENDOR_LIBRARY_FILENAMES="" QT_WAYLAND_DISABLE_HW_INTEGRATION=1
    export MALLOC_CONF="thp:never,narenas:2,dirty_decay_ms:500,muzzy_decay_ms:0"
fi
case "${1:-start}" in
    start) exec qs --no-duplicate --path "$base/app" ;;
    show) exec qs --path "$base/app" ipc call pet restore ;;
    hide|status|menu|quit) exec qs --path "$base/app" ipc call pet "$1" ;;
    *) echo 'yukino-pet [start|status|hide|show|menu|quit]' >&2; exit 2 ;;
esac
