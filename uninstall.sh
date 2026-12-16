#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f -- "$0")")"
dest="$HOME/.local/share/yukino-pet"
bin="$HOME/.local/bin/yukino-pet"
config=${XDG_CONFIG_HOME:-"$HOME/.config"}
unit="$config/systemd/user/yukino-pet.service"
[[ $EUID != 0 ]] || exit 1
[[ -f "$dest/.yukino-install" && ! -L "$dest" ]] || {
    echo 'Установка Юкино не найдена.'; exit 0;
}
if [[ -e "$unit" ]]; then
    cmp -s "$dest/.yukino-install" "$unit" || {
        echo 'Файл службы изменён вручную. Удаление отменено.' >&2; exit 1;
    }
    systemctl --user disable --now yukino-pet.service
    unlink "$unit"
    systemctl --user daemon-reload
fi
if [[ -x "$dest/run.sh" ]]; then
    "$dest/run.sh" quit 2>/dev/null || true
fi
if [[ $(readlink "$bin" || true) == "$dest/run.sh" ]]; then unlink "$bin"; fi
for file in run.sh .yukino-install app/shell.qml app/*/*.qml app/physics/World.js app/ipc/bridge.py app/chat/gemma.py app/chat/voice{0..4}.wav \
            app/sprites/{atlas.png,frames.json,signature.png} app/sprites/anime/{1,2,3}x.{json,png} \
            app/sprites/anime/{512,768,1024}.json app/sprites/anime/{512,768,1024}/{0..109}.png; do
    [[ ! -f "$dest/$file" ]] || unlink "$dest/$file"
done
rmdir "$dest"/app/sprites/anime/{512,768,1024} "$dest"/app/{animation,behavior,chat,ipc,physics,render,settings,sprites/anime,sprites} "$dest/app" "$dest" 2>/dev/null || true
echo "Юкино удалена. Настройки сохранены в $config/yukino-pet."
