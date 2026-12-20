#!/usr/bin/env bash
# qtile-fix.sh — создаёт конфиг Qtile с темой (чёрный/красный/жёлтый),
# проверяет его и перезапускает панель.
# Запуск: bash qtile-fix.sh

set -euo pipefail

# --- Кого чиним: root или обычного пользователя -------------------------------
if [ "$(id -u)" -eq 0 ]; then
    HOME_DIR="/root"
else
    HOME_DIR="$HOME"
fi
QDIR="$HOME_DIR/.config/qtile"
QCONF="$QDIR/config.py"

echo "==> Пользователь: $(id -un), конфиг будет в: $QCONF"

# --- Проверяем, что qtile установлен -----------------------------------------
if ! command -v qtile >/dev/null 2>&1; then
    echo "!! qtile не найден. Установи: sudo pacman -S qtile"
    exit 1
fi

# --- Бэкап старого конфига, если он есть -------------------------------------
if [ -f "$QCONF" ]; then
    BACKUP="$QCONF.bak.$(date +%Y%m%d_%H%M%S)"
    cp "$QCONF" "$BACKUP"
    echo "==> Старый конфиг сохранён как: $BACKUP"
fi

mkdir -p "$QDIR"

# --- Пишем конфиг с твоей темой ----------------------------------------------
cat > "$QCONF" <<'EOF'
from libqtile import bar, layout, widget
from libqtile.config import Click, Drag, Group, Key, Screen
from libqtile.lazy import lazy

mod = "mod4"

# Тема: чёрный + красный + жёлтый
bg     = "#0a0a0a"
fg     = "#e0e0e0"
red    = "#ff5555"
yellow = "#ffcc00"
dark   = "#1a1a1a"

keys = [
    Key([mod], "Return", lazy.spawn("gnome-terminal")),
    Key([mod], "w", lazy.window.kill()),
    Key([mod, "control"], "r", lazy.restart()),
    Key([mod, "control"], "q", lazy.shutdown()),
]

groups = [Group(i) for i in "123456789"]
for i in groups:
    keys.extend([
        Key([mod], i.name, lazy.group[i.name].toscreen()),
        Key([mod, "shift"], i.name, lazy.window.togroup(i.name)),
    ])

layouts = [
    layout.MonadTall(border_focus=red, border_width=2),
    layout.Max(),
]

widget_defaults = dict(
    font="monospace",
    fontsize=13,
    padding=6,
    background=bg,
    foreground=fg,
)

screens = [
    Screen(
        top=bar.Bar(
            [
                widget.GroupBox(this_current_screen_border=red,
                                this_screen_border=yellow,
                                active=fg, inactive=dark),
                widget.WindowName(foreground=yellow),
                widget.Spacer(),
                widget.Clock(format="%H:%M  %d.%m", foreground=red),
            ],
            28,
            background=bg,
        ),
    ),
]

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(),
         start=lazy.window.get_position()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
auto_fullscreen = True
EOF

echo "==> Конфиг записан: $QCONF"

# --- Проверка конфига ---------------------------------------------------------
echo "==> Проверяю конфиг (qtile check)..."
if qtile check; then
    echo "==> Конфиг корректен."
else
    echo "!! В конфиге ошибка — смотри вывод выше. Исправь строку и запусти скрипт снова."
    exit 1
fi

# --- Перезапуск Qtile, если он уже запущен ------------------------------------
if pgrep -f "qtile start" >/dev/null 2>&1; then
    echo "==> Qtile запущен — перезапускаю панель..."
    qtile restart && echo "==> Готово: панель перезапущена с новым конфигом."
else
    echo "==> Qtile сейчас не запущен. Запусти его: startx  (или через ly)"
fi
