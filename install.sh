#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f -- "$0")")"
dest="$HOME/.local/share/yukino-pet"
bin="$HOME/.local/bin/yukino-pet"
config=${XDG_CONFIG_HOME:-"$HOME/.config"}
unit="$config/systemd/user/yukino-pet.service"
start=true
auto=keep
for opt in "$@"; do
    case "$opt" in
        --no-start) start=false ;;
        --no-autostart) auto=no ;;
        --autostart) auto=yes ;;
        *) echo 'install.sh [--no-start] [--no-autostart|--autostart]' >&2; exit 2 ;;
    esac
done
for tool in qs python3 systemctl; do
    command -v "$tool" >/dev/null || { echo "Не найден $tool" >&2; exit 1; }
done
[[ $EUID != 0 ]] || { echo 'Запустите установку без sudo.' >&2; exit 1; }
art=(app/sprites/{atlas.png,frames.json,signature.png})
for file in "${art[@]}"; do
    [[ -s "$file" ]]
done
if [[ -L "$dest" || ( -e "$dest" && ! -f "$dest/.yukino-install" ) ]] ||
   [[ ( -e "$bin" || -L "$bin" ) && $(readlink "$bin" || true) != "$dest/run.sh" ]] ||
   [[ -L "$unit" || ( -e "$unit" && ! -f "$dest/.yukino-install" ) ]]; then
    echo 'Путь приложения уже занят. Установка отменена.' >&2
    exit 1
fi
systemctl --user show-environment >/dev/null
if [[ -f "$dest/.yukino-install" ]]; then
    [[ ! -e "$unit" ]] || cmp -s "$dest/.yukino-install" "$unit" || {
        echo 'Служба изменена вручную, сохраните её отдельно перед обновлением.' >&2
        exit 1
    }
    if systemctl --user is-active --quiet yukino-pet.service; then
        systemctl --user stop yukino-pet.service
    fi
elif [[ $auto == keep ]]; then
    auto=yes
fi
install -d "$dest/app" "$(dirname "$bin")" "$(dirname "$unit")" "$config/yukino-pet"
install -m 755 run.sh "$dest/run.sh"
install -m 644 yukino-pet.service "$dest/.yukino-install"
install -m 644 yukino-pet.service "$unit"
for file in app/shell.qml app/*/*.qml app/physics/World.js app/ipc/bridge.py app/chat/gemma.py app/chat/voice{0..4}.wav "${art[@]}"; do
    install -D -m 644 "$file" "$dest/$file"
done
ln -sfn "$dest/run.sh" "$bin"
systemctl --user daemon-reload
case "$auto" in
    yes) systemctl --user enable yukino-pet.service ;;
    no) systemctl --user disable yukino-pet.service ;;
esac
if "$start"; then
    systemctl --user start yukino-pet.service
    systemctl --user is-active --quiet yukino-pet.service || {
        echo 'Нет сеанса Hyprland в пользовательском systemd.' >&2; exit 1;
    }
fi
echo "Юкино установлена в $dest"
