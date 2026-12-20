#!/usr/bin/env bash
# kb-setup.sh — постоянное переключение раскладки us/ru (Alt+Shift)
# Настройка ставится в ~/.xinitrc перед запуском Qtile,
# а в конфиг Qtile добавляется страховочный хук startup_once.

set -euo pipefail

XKB_CMD="setxkbmap -layout us,ru -option grp:alt_shift_toggle"
XINITRC="$HOME/.xinitrc"
QTILE_CONF="$HOME/.config/qtile/config.py"

echo "==> Пользователь: $USER"

# --- 1. Хук в конфиг Qtile (запуск setxkbmap при старте сессии) ---
if [ -f "$QTILE_CONF" ]; then
    if grep -q "grp:alt_shift_toggle" "$QTILE_CONF"; then
        echo "==> Хук раскладки в config.py уже есть"
    else
        cat >> "$QTILE_CONF" <<'EOF'

# Переключение раскладки при старте Qtile
from libqtile import hook, subprocess

@hook.subscribe.startup_once
def set_kb_layout():
    subprocess.run(["setxkbmap", "-layout", "us,ru",
                    "-option", "grp:alt_shift_toggle"])
EOF
        echo "==> Хук добавлен в config.py"
    fi
else
    echo "!! Конфиг Qtile не найден: $QTILE_CONF"
fi

# --- 2. Строка в ~/.xinitrc (на случай запуска без Qtile-хука) ---
if [ -f "$XINITRC" ] && grep -q "grp:alt_shift_toggle" "$XINITRC"; then
    echo "==> setxkbmap уже прописан в .xinitrc"
else
    if [ -f "$XINITRC" ]; then
        cp "$XINITRC" "$XINITRC.bak.$(date +%Y%m%d_%H%M%S)"
        sed -i '/^exec /i '"$XKB_CMD"' &' "$XINITRC"
    else
        printf '%s &\nexec dbus-launch --exit-with-session qtile start\n' "$XKB_CMD" > "$XINITRC"
    fi
    echo "==> setxkbmap добавлен в .xinitrc (бэкап сохранён при наличии)"
fi

# --- 3. Проверка конфига и применение прямо сейчас, если Qtile запущен ---
if command -v qtile >/dev/null 2>&1 && [ -f "$QTILE_CONF" ]; then
    if qtile check >/dev/null 2>&1; then
        echo "==> Конфиг Qtile корректен"
        if pgrep -f "qtile start" >/dev/null 2>&1; then
            DISPLAY=:0 qtile cmd-obj -o cmd -f restart \
                && echo "==> Qtile перезапущен — раскладка уже активна"
        else
            echo "==> Qtile не запущен — настройка применится при следующем startx"
        fi
    else
        echo "!! qtile check нашёл ошибки — перезапуск отложен"
        echo "!! Проверь вручную: qtile check"
    fi
fi

echo "==> Готово. Переключение: Alt+Shift (us/ru)"
