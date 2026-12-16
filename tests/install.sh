#!/usr/bin/env bash
# Validate only the filesystem transaction. Never contact the real session manager.
set -eu
cd "$(dirname "$0")/.."
export HOME
HOME=$(mktemp -d /tmp/yukino-install.XXXXXXXX)
export XDG_CONFIG_HOME="$HOME/config"
export PATH="$HOME/bin:$PATH"
mkdir "$HOME/bin"
cat > "$HOME/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
echo "$@" >> "$HOME/requests"
EOF
printf '#!/usr/bin/env bash\nexit 0\n' > "$HOME/bin/qs"
chmod 755 "$HOME/bin/"*
./install.sh
test -x "$HOME/.local/bin/yukino-pet"
diff -r app "$HOME/.local/share/yukino-pet/app"
./install.sh --no-start
test "$(grep -c ' enable ' "$HOME/requests")" == 1
echo user-data > "$XDG_CONFIG_HOME/yukino-pet/settings.ini"
./uninstall.sh
test ! -e "$HOME/.local/share/yukino-pet"
test ! -L "$HOME/.local/bin/yukino-pet"
test ! -e "$XDG_CONFIG_HOME/systemd/user/yukino-pet.service"
test "$(cat "$XDG_CONFIG_HOME/yukino-pet/settings.ini")" == user-data
echo 'Preserving config on uninstall OK'
