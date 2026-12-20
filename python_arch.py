#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
════════════════════════════════════════════════════════════════════
  PYTHON ARCH · ИНФЕРНО — универсальный установщик для разработчика
  Объединяет: база системы · русификация · экран входа · тема
              раскладка Alt+Shift · wine и игры · yay · автологин
              прогресс в терминале · pbar · pacup · starship
              startx и драйверы графики
  Запуск:     sudo python3 python_arch.py
  Превью:     python3 python_arch.py --preview
════════════════════════════════════════════════════════════════════
"""
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# ────────────────────────── палитра «Инферно» ──────────────────────
RED  = "\033[1;31m"
YEL  = "\033[1;33m"
ORG  = "\033[1;38;5;208m"
DIM  = "\033[2;37m"
BLD  = "\033[1;37m"
RST  = "\033[0m"
BAR  = "═" * 68

GRAD = [196, 202, 208, 214, 220, 226]   # красный → жёлтый

PY_ART = [
    " ██████╗ ██╗   ██╗████████╗██╗  ██╗ ██████╗ ███╗   ██╗",
    " ██╔══██╗╚██╗ ██╔╝╚══██╔══╝██║  ██║██╔═══██╗████╗  ██║",
    " ██████╔╝ ╚████╔╝    ██║   ███████║██║   ██║██╔██╗ ██║",
    " ██╔═══╝   ╚██╔╝     ██║   ██╔══██║██║   ██║██║╚██╗██║",
    " ██║        ██║      ██║   ██║  ██║╚██████╔╝██║ ╚████║",
    " ╚═╝        ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝",
]


def banner():
    """Баннер ИНФЕРНО для меню установщика."""
    print()
    for i, line in enumerate(PY_ART):
        color = GRAD[min(i * len(GRAD) // len(PY_ART), len(GRAD) - 1)]
        print(f"\033[1;38;5;{color}m{line}\033[0m")
    print(f"{RED}{'РАБОЧАЯ СТАНЦИЯ РАЗРАБОТЧИКА PYTHON'.center(54)}{RST}")
    print(f"{DIM}{BAR}{RST}")


def ok(msg):    print(f"  {YEL}▸{RST} {msg}")
def done(msg):  print(f"  {RED}✔{RST} {msg}")
def warn(msg):  print(f"  {ORG}!{RST} {msg}")
def head(msg):  print(f"\n{RED}◆ {BLD}{msg}{RST}")
def dim(msg):   print(f"  {DIM}{msg}{RST}")


def run(cmd, check=False, capture=False):
    r = subprocess.run(cmd, shell=True,
                       capture_output=capture, text=capture)
    if check and r.returncode != 0:
        err(f"команда завершилась с ошибкой: {cmd}")
    return r


def err(msg):
    print(f"  {RED}✘{RST} {msg}")


def ask(question, default_yes=False):
    hint = "[Y/n]" if default_yes else "[y/N]"
    try:
        ans = input(f"  {YEL}?{RST} {question} {DIM}{hint}{RST} ").strip().lower()
    except EOFError:
        return False
    if not ans:
        return default_yes
    return ans in ("y", "yes", "д", "да", "1")


def installed(pkg):
    return run(f"pacman -Qq {pkg}", capture=True).returncode == 0


def backup(path):
    """Бэкап файла с меткой времени — без перезаписи безвозвратно."""
    if os.path.exists(path):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copy2(path, f"{path}.bak-{stamp}")
        dim(f"бэкап: {path}.bak-{stamp}")


def need_root():
    if os.geteuid() != 0:
        err("нужны права root: запустите через sudo python3 python_arch.py")
        return True
    return False


def real_user():
    name = os.environ.get("SUDO_USER", "")
    return name if name and name != "root" else ""


def user_home():
    u = real_user()
    return os.path.expanduser(f"~{u}") if u else os.path.expanduser("~")


def pac(pkgs):
    """Установить пакеты, пропуская уже установленные."""
    todo = [p for p in pkgs if not installed(p)]
    if not todo:
        dim("все пакеты уже установлены")
        return
    ok("устанавливаю: " + " ".join(todo))
    run(f"pacman -S --needed --noconfirm {' '.join(todo)}", check=True)


def iface():
    r = run("ls /sys/class/net | grep -E '^(w|en)' | head -1",
            capture=True)
    return r.stdout.strip() or "wlan0"


# ═══════════════════════ МОДУЛЬ 1 · БАЗА СИСТЕМЫ ════════════════════

def m_base():
    head("МОДУЛЬ 1 · БАЗА СИСТЕМЫ")
    if not ask("установить базу: сеть iwd, qtile, python-стек, звук?"):
        return
    ok("обновляю базы пакетов")
    run("pacman -Sy --noconfirm", check=True)

    # сеть: чистый iwd + systemd-networkd + resolved
    ok("настраиваю сеть: iwd + systemd-networkd")
    os.makedirs("/etc/iwd", exist_ok=True)
    backup("/etc/iwd/main.conf")
    with open("/etc/iwd/main.conf", "w") as f:
        f.write("""[General]
EnableNetworkConfiguration=true

[Network]
RouteMetric=20
""")
    run("systemctl enable --now iwd systemd-networkd systemd-resolved")
    run("systemctl disable NetworkManager 2>/dev/null")

    # пакеты
    pac([
        "git", "base-devel", "iw", "iwd", "reflector",
        "xorg-server", "xorg-xinit", "xorg-xrdb", "libx11",
        "qtile", "dmenu", "picom",
        "gnome-terminal", "alacritty",
        "noto-fonts", "noto-fonts-emoji", "ttf-dejavu",
        "ttf-jetbrains-mono-nerd", "terminus-font",
        "python-pip", "python-virtualenv", "poetry",
        "ruff", "black", "mypy", "python-pytest",
        "neovim", "vim", "tmux", "fastfetch", "htop", "tree",
        "ripgrep", "fd", "fzf", "curl", "wget", "unzip", "rsync",
        "man-pages", "man-db", "bash-completion",
        "pipewire", "pipewire-pulse", "wireplumber", "pamixer",
        "intel-ucode" if run("lspci | grep -qi intel", capture=True).returncode == 0 else "amd-ucode",
        "docker", "docker-compose",
    ])

    # zram: быстрее свопа на диске
    ok("включаю zram-подкачку")
    os.makedirs("/etc/systemd", exist_ok=True)
    with open("/etc/systemd/zram-generator.conf", "w") as f:
        f.write("[zram0]\nzram-size = min(ram / 2, 8192)\n")

    # xinitrc: exec qtile
    home = user_home()
    if home and os.path.isdir(home):
        backup(f"{home}/.xinitrc")
        with open(f"{home}/.xinitrc", "w") as f:
            f.write("setxkbmap -option\nexec qtile start\n")
        u = real_user()
        if u:
            run(f"chown {u}:users {home}/.xinitrc")
    done("база системы готова")


# ═══════════════════════ МОДУЛЬ 2 · РУСИФИКАЦИЯ ═════════════════════

def m_locale():
    head("МОДУЛЬ 2 · РУСИФИКАЦИЯ")
    if not ask("включить русскую локаль и консольную раскладку?"):
        return
    ok("включаю ru_RU.UTF-8")
    backup("/etc/locale.gen")
    with open("/etc/locale.gen") as f:
        lines = f.readlines()
    with open("/etc/locale.gen", "w") as f:
        for ln in lines:
            if ln.startswith("#ru_RU.UTF-8"):
                f.write("ru_RU.UTF-8 UTF-8\n")
            else:
                f.write(ln)
    run("locale-gen", check=True)
    with open("/etc/locale.conf", "w") as f:
        f.write("LANG=ru_RU.UTF-8\n")
        f.write("LC_NUMERIC=C\n")
        f.write("LC_COLLATE=C\n")
    ok("console-раскладка: ru, шрифт ter-u16n")
    backup("/etc/vconsole.conf")
    with open("/etc/vconsole.conf", "w") as f:
        f.write("KEYMAP=ru\nFONT=ter-u16n\n")
    pac(["terminus-font"])
    done("система заговорит по-русски после перезагрузки")


# ═══════════════ МОДУЛЬ 3 · ЭКРАН ВХОДА «ИНФЕРНО» ═══════════════════

def build_issue():
    lines = []
    for i, art in enumerate(PY_ART):
        c = GRAD[min(i * len(GRAD) // len(PY_ART), len(GRAD) - 1)]
        lines.append(f"\033[1;38;5;{c}m{art}\033[0m")
    lines.append("\033[1;31m" + "РАБОЧАЯ СТАНЦИЯ РАЗРАБОТЧИКА PYTHON".center(54) + "\033[0m")
    lines.append("")
    lines.append("\033[2;37m \\s · \\l · \\4{" + iface() + "} · \\d \\t\033[0m")
    lines.append("")
    lines.append("\033[1;31m вход:\033[0m ")
    return "\n".join(lines) + "\n"


MOTD = """\033[1;31m
  ┌─────────────────────────── ИНФЕРНО · СПРАВКА ───────────────────────────┐
\033[0m\033[1;33m
   i  iwctl station wlan0 connect ИМЯ_СЕТИ      сеть (пароль: iwctl passphrase)
   i  startx                                    запуск рабочего стола
   i  sudo pacman -Syu                          обновление системы
   i  yay -S пакет                              установка из AUR
   i  fastfetch --logo python                   инфо о системе
   i  qtile cmd-obj -o cmd -f restart           перезапуск панели qtile
\033[0m\033[1;31m
  └─────────────────────────────────────────────────────────────────────────┘
\033[0m"""


def m_getty():
    head("МОДУЛЬ 3 · ЭКРАН ВХОДА «ИНФЕРНО»")
    if not ask("установить консольный экран входа и приветствие?"):
        return
    ok("пишу /etc/issue (баннер PYTHON)")
    backup("/etc/issue")
    with open("/etc/issue", "w") as f:
        f.write(build_issue())
    ok("пишу /etc/motd (справка по-русски)")
    backup("/etc/motd")
    with open("/etc/motd", "w") as f:
        f.write(MOTD)
    ok("пишу приветствие profile.d")
    os.makedirs("/etc/profile.d", exist_ok=True)
    backup("/etc/profile.d/90-dev-greeting.sh")
    with open("/etc/profile.d/90-dev-greeting.sh", "w") as f:
        f.write('# приветствие «Инферно»\n'
                'printf "\\033[1;31m◆ \\033[1;33m%s\\033[0m · \\033[1;33m%s\\033[0m'
                ' · python \\033[1;33m%s\\033[0m · ip \\033[1;33m%s\\033[0m · up \\033[1;33m%s\\033[0m\\n" '
                '"$(hostname)" "$(uname -r)" "$(python3 --version 2>/dev/null | cut -d\\  -f2)" '
                '"$(hostname -I 2>/dev/null | awk \'{print $1}\')" '
                '"$(uptime -p 2>/dev/null)"\n')
    run("chmod 644 /etc/profile.d/90-dev-greeting.sh")
    ok("снимаю маску с getty@tty1")
    run("systemctl unmask getty@tty1.service")
    run("systemctl enable getty@tty1.service")
    done("экран входа установлен")

# ═══════════════ МОДУЛЬ 4 · ТЕМА: QTILE·NVIM·ТЕРМИНАЛ ═══════════════

QTILE_CONF = r'''
# ── Qtile · ИНФЕРНО · чёрный фон, красные рамки, жёлтые акценты ──
import os
import subprocess

from libqtile import bar, layout, widget
from libqtile.config import Click, Drag, Group, Key, Screen
from libqtile.lazy import lazy

mod = "mod4"

# раскладка ru/us по Alt+Shift на уровне всей X-сессии
subprocess.Popen(["setxkbmap", "ru,us", "-option", "grp:alt_shift_toggle"])

C_BLACK = "#000000"
C_RED   = "#e5383b"
C_YEL   = "#f9dc5c"
C_TXT   = "#e8e8e8"
C_DIM   = "#7a7a7a"
FONT    = "JetBrainsMono Nerd Font"

keys = [
    Key([mod], "Return", lazy.spawn("gnome-terminal")),
    Key([mod], "d", lazy.spawn(
        "dmenu_run -fn %s -nb #000000 -nf %s -sb #e5383b -sf #f9dc5c" % (FONT, C_TXT))),
    Key([mod], "b", lazy.spawn("firefox")),
    Key([mod], "q", lazy.window.kill()),
    Key([mod, "control"], "r", lazy.restart()),
    Key([mod, "control"], "q", lazy.shutdown()),
    Key([mod], "h", lazy.layout.left()),
    Key([mod], "l", lazy.layout.right()),
    Key([mod], "j", lazy.layout.down()),
    Key([mod], "k", lazy.layout.up()),
    Key([mod, "shift"], "h", lazy.layout.shuffle_left()),
    Key([mod, "shift"], "l", lazy.layout.shuffle_right()),
    Key([mod, "shift"], "j", lazy.layout.shuffle_down()),
    Key([mod, "shift"], "k", lazy.layout.shuffle_up()),
    Key([mod], "Tab", lazy.next_layout()),
    Key([mod], "f", lazy.window.toggle_fullscreen()),
]

groups = [Group(i) for i in "123456789"]
for i in groups:
    keys.append(Key([mod], i.name, lazy.group[i.name].toscreen()))
    keys.append(Key([mod, "shift"], i.name, lazy.window.togroup(i.name)))

layouts = [
    layout.MonadTall(border_focus=C_RED, border_normal=C_BLACK, border_width=2),
    layout.Max(),
]

widget_defaults = dict(font=FONT, fontsize=13, padding=4)

screens = [
    Screen(
        top=bar.Bar(
            [
                widget.GroupBox(
                    active=C_TXT, inactive=C_DIM,
                    this_current_screen_border=C_YEL,
                    this_screen_border=C_RED,
                    other_current_screen_border=C_DIM,
                    block_highlight_text_color=C_YEL,
                    highlight_method="line",
                ),
                widget.WindowName(foreground=C_TXT),
                widget.Spacer(),
                widget.KeyboardLayout(
                    configured_keyboards=["us", "ru"],
                    display_map={"us": "ENG", "ru": "РУС"},
                    foreground=C_YEL,
                ),
                widget.Net(interface="IFACE_NAME", foreground=C_RED,
                           format="↓{down} ↑{up}"),
                widget.Clock(format="%d.%m %H:%M", foreground=C_YEL),
            ],
            26, background=C_BLACK,
        ),
    ),
]

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(),
         start=lazy.window.get_position()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []
follow_mouse_focus = True
bring_front_click = False
cursor_warp = False
auto_fullscreen = True
'''


def m_theme():
    head("МОДУЛЬ 4 · ТЕМА «ИНФЕРНО»")
    if not ask("установить тему qtile, nvim, gnome-terminal, fastfetch?"):
        return
    home = user_home()
    if not home:
        warn("не удалось определить пользователя — запускайте через sudo")
        return
    u = real_user()

    ok("пишу конфиг qtile")
    os.makedirs(f"{home}/.config/qtile", exist_ok=True)
    backup(f"{home}/.config/qtile/config.py")
    with open(f"{home}/.config/qtile/config.py", "w") as f:
        f.write(QTILE_CONF.replace("IFACE_NAME", iface()))
    if u:
        run(f"chown -R {u}:users {home}/.config")

    ok("пишу схему nvim pyinferno")
    os.makedirs(f"{home}/.config/nvim/colors", exist_ok=True)
    backup(f"{home}/.config/nvim/colors/pyinferno.vim")
    nvim_colors = r'''
" pyinferno — чёрный фон, красные ключевые слова, жёлтые строки
set background=dark
hi clear
syntax reset
let g:colors_name = "pyinferno"

hi Normal       ctermbg=0   ctermfg=7   guibg=#000000 guifg=#e8e8e8
hi Comment      ctermfg=8               guifg=#7a7a7a gui=italic
hi Keyword      ctermfg=1               guifg=#e5383b gui=bold
hi Statement    ctermfg=1               guifg=#e5383b gui=bold
hi Function     ctermfg=3               guifg=#f9dc5c
hi String       ctermfg=3               guifg=#f9dc5c
hi Number       ctermfg=3               guifg=#f9dc5c
hi Type         ctermfg=3               guifg=#f9dc5c gui=none
hi PreProc      ctermfg=1               guifg=#e5383b
hi Search       ctermbg=3   ctermfg=0   guibg=#f9dc5c guifg=#000000
hi Visual       ctermbg=1               guibg=#e5383b
hi StatusLine   ctermbg=1   ctermfg=7   guibg=#e5383b guifg=#f9dc5c gui=bold
hi StatusLineNC ctermbg=8   ctermfg=0   guibg=#333333 guifg=#7a7a7a
hi LineNr       ctermfg=8               guifg=#4a4a4a
hi CursorLineNr ctermfg=3               guifg=#f9dc5c
hi MatchParen   ctermbg=1   ctermfg=3   guibg=#e5383b guifg=#f9dc5c
hi PmenuSel     ctermbg=1   ctermfg=3   guibg=#e5383b guifg=#f9dc5c
'''
    with open(f"{home}/.config/nvim/colors/pyinferno.vim", "w") as f:
        f.write(nvim_colors)
    nvim_init = f"{home}/.config/nvim/init.vim"
    if not os.path.exists(nvim_init):
        with open(nvim_init, "w") as f:
            f.write("syntax on\nset number relativenumber\n"
                    "set tabstop=4 shiftwidth=4 expandtab\n"
                    "colorscheme pyinferno\n")
    else:
        backup(nvim_init)
        run(f"grep -q pyinferno {nvim_init} || "
            f"echo 'colorscheme pyinferno' >> {nvim_init}")

    ok("создаю профиль gnome-terminal «ИНФЕРНО»")
    os.makedirs(f"{home}/.local/bin", exist_ok=True)
    term_setup = f"{home}/.local/bin/terminal-inferno.sh"
    term_sh = r'''
#!/bin/sh
# профиль gnome-terminal «ИНФЕРНО»
UUID=$(uuidgen)
DCONF=$(which dconf || true)
[ -z "$DCONF" ] && { echo "dconf не найден"; exit 1; }
P=/org/gnome/terminal/legacy/profiles:
dconf write $P:/list "['$UUID']"
dconf write $P:/:$UUID/visible-name "'ИНФЕРНО'"
dconf write $P:/:$UUID/use-theme-colors "false"
dconf write $P:/:$UUID/background-color "'#000000'"
dconf write $P:/:$UUID/foreground-color "'#e8e8e8'"
dconf write $P:/:$UUID/cursor-color "'#f9dc5c'"
dconf write $P:/:$UUID/font "'JetBrainsMono Nerd Font 12'"
dconf write $P:/:$UUID/use-system-font "false"
dconf write $P:/default "'$UUID'"
echo "Профиль ИНФЕРНО установлен по умолчанию"
'''
    with open(term_setup, "w") as f:
        f.write(term_sh)
    run(f"chmod +x {term_setup}")
    if u:
        run(f"chown -R {u}:users {home}/.local")
        run(f"sudo -u {u} sh {term_setup}", check=False)

    ok("пишу конфиг fastfetch в цветах темы")
    os.makedirs(f"{home}/.config/fastfetch", exist_ok=True)
    ff_conf = r'''
{
  "logo": { "type": "python", "padding": { "top": 1, "left": 2 } },
  "display": {
    "separator": "  ",
    "color": { "keys": "red", "title": "yellow" }
  },
  "modules": [
    "title", "separator", "os", "kernel", "packages",
    "shell", "terminal", "cpu", "memory", "disk",
    "localip", "break", "colors"
  ]
}
'''
    backup(f"{home}/.config/fastfetch/config.jsonc")
    with open(f"{home}/.config/fastfetch/config.jsonc", "w") as f:
        f.write(ff_conf)
    if u:
        run(f"chown -R {u}:users {home}/.config")
    done("тема «Инферно» установлена — startx и смотрите")


# ═══════════════ МОДУЛЬ 5 · РАСКЛАДКА ALT+SHIFT ═════════════════════

def m_keyboard():
    head("МОДУЛЬ 5 · РАСКЛАДКА ALT+SHIFT")
    if not ask("настроить переключение ru/us: Alt+Shift в X, CapsLock в tty?"):
        return
    ok("X11: Alt+Shift для всей сессии")
    os.makedirs("/etc/X11/xorg.conf.d", exist_ok=True)
    backup("/etc/X11/xorg.conf.d/00-keyboard.conf")
    with open("/etc/X11/xorg.conf.d/00-keyboard.conf", "w") as f:
        f.write('Section "InputClass"\n'
                '    Identifier "system-keyboard"\n'
                '    MatchIsKeyboard "on"\n'
                '    Option "XkbLayout" "ru,us"\n'
                '    Option "XkbOptions" "grp:alt_shift_toggle"\n'
                'EndSection\n')
    ok("tty: CapsLock (ядро Linux не умеет переключать по Alt+Shift)")
    if os.path.exists("/etc/vconsole.conf"):
        with open("/etc/vconsole.conf") as f:
            vc = f.read()
        if "KEYMAP=" not in vc:
            vc = "KEYMAP=ru\n" + vc
        with open("/etc/vconsole.conf", "w") as f:
            f.write(vc)
    else:
        with open("/etc/vconsole.conf", "w") as f:
            f.write("KEYMAP=ru\nFONT=ter-u16n\n")
    ok("индикатор РУС/ENG уже встроен в панель qtile (модуль 4)")
    done("раскладка настроена")


# ═══════════════ МОДУЛЬ 6 · WINE · ДРАЙВЕРЫ · YAY ═══════════════════

def m_wine():
    head("МОДУЛЬ 6 · WINE И ИГРЫ")
    if not ask("установить wine, winetricks, драйверы и yay?"):
        return
    run("pacman -Sy --noconfirm", check=True)

    ok("включаю multilib")
    backup("/etc/pacman.conf")
    with open("/etc/pacman.conf") as f:
        conf_lines = f.readlines()
    out, in_ml, found = [], False, False
    for ln in conf_lines:
        s = ln.strip()
        if s.startswith("#[multilib]"):
            in_ml, found = True, True
            out.append("[multilib]\n")
        elif in_ml and s.startswith("#"):
            out.append(s.lstrip("#").lstrip() + "\n")
        elif in_ml and (not s or s.startswith("[")):
            in_ml = False
            out.append(ln)
        else:
            out.append(ln)
    if not found:
        out.append("\n[multilib]\nInclude = /etc/pacman.d/mirrorlist\n")
        warn("секция multilib не найдена — добавлена в конец")
    with open("/etc/pacman.conf", "w") as f:
        f.writelines(out)
    ml = run("grep -A1 '^\\[multilib\\]' /etc/pacman.conf", capture=True).stdout
    if "Include" in ml:
        done("multilib включён")
        run("pacman -Sy --noconfirm", check=True)
    else:
        err("multilib не включился — раскомментируйте его в /etc/pacman.conf "
            "вручную и перезапустите модуль")

    ok("определяю видеокарту")
    lspci = run("lspci", capture=True).stdout.lower()
    if "nvidia" in lspci:
        drv = ["nvidia-utils", "lib32-nvidia-utils",
               "vulkan-icd-loader", "lib32-vulkan-icd-loader"]
        done("видеокарта: NVIDIA")
    elif "amd" in lspci or "radeon" in lspci:
        drv = ["vulkan-radeon", "lib32-vulkan-radeon",
               "vulkan-icd-loader", "lib32-vulkan-icd-loader"]
        done("видеокарта: AMD")
    else:
        drv = ["vulkan-intel", "lib32-vulkan-intel",
               "vulkan-icd-loader", "lib32-vulkan-icd-loader"]
        done("видеокарта: Intel (по умолчанию)")
    pac(drv)

    ok("ставлю wine и 32/64-битные зависимости игр")
    pac([
        "wine-staging", "wine-mono", "winetricks",
        "lib32-giflib", "lib32-gnutls", "lib32-libpng",
        "lib32-alsa-plugins", "lib32-libpulse", "lib32-mpg123",
        "lib32-sqlite", "lib32-openal", "lib32-mesa",
        "giflib", "gnutls", "libpng", "openal", "mpg123",
    ])

    ok("собираю yay из AUR")
    u = real_user()
    if not u:
        warn("запустите скрипт через sudo от своего пользователя")
    elif installed("yay"):
        done("yay уже установлен")
    else:
        ok("проверяю зависимости сборки: git и base-devel")
        pac(["git", "base-devel"])
        build = f"/tmp/yay-build-{u}"
        run(f"rm -rf {build}")
        r = run(f"sudo -u {u} git clone --depth=1 "
                f"https://aur.archlinux.org/yay.git {build}")
        if r.returncode != 0:
            warn("не удалось склонировать yay (нет сети?)")
        else:
            run(f"sudo -u {u} sh -c 'cd {build} && makepkg -s --noconfirm'")
            pkgs = run(f"ls {build}/*.pkg.tar.zst", capture=True)
            if pkgs.returncode == 0 and pkgs.stdout.strip():
                run(f"pacman -U --noconfirm {' '.join(pkgs.stdout.split())}",
                    check=True)
            else:
                run(f"sudo -u {u} sh -c 'cd {build} && makepkg -si --noconfirm'")
            run(f"rm -rf {build}")
            if installed("yay"):
                done("yay готов: yay -S пакет")
            else:
                warn("yay не собрался — проверьте вывод makepkg")

    if ask("ставить Steam?"):
        pac(["steam"])
    if ask("ставить Lutris (сам тянет dxvk)?"):
        pac(["lutris"])
    if ask("ставить Bottles?"):
        pac(["bottles"])
    done("wine-стек готов")


# ═══════════════ МОДУЛЬ 7 · АВТОЛОГИН ═══════════════════════════════

def m_autologin():
    head("МОДУЛЬ 7 · АВТОЛОГИН НА TTY1")
    u = real_user() or input("  имя пользователя для автологина: ").strip()
    if not u:
        warn("не указан пользователь")
        return
    if not ask(f"входить на tty1 без пароля под «{u}»?"):
        return
    ok(f"пишу drop-in для getty@tty1 (автологин: {u})")
    os.makedirs("/etc/systemd/system/getty@tty1.service.d", exist_ok=True)
    with open("/etc/systemd/system/getty@tty1.service.d/autologin.conf", "w") as f:
        f.write(f'[Service]\n'
                f'ExecStart=\n'
                f'ExecStart=-/usr/bin/agetty --autologin {u} --noclear %I $TERM\n')
    run("systemctl daemon-reload")
    run("systemctl restart getty@tty1.service")
    done(f"автологин включён для {u}")
    warn("отключить: rm /etc/systemd/system/getty@tty1.service.d/autologin.conf")


# ═══════════════ МОДУЛЬ 8 · СТАТУС СИСТЕМЫ ══════════════════════════

def m_status():
    head("МОДУЛЬ 8 · СТАТУС СИСТЕМЫ")
    done(f"локаль: LANG={os.environ.get('LANG', '?')}")
    if os.path.exists("/etc/vconsole.conf"):
        with open("/etc/vconsole.conf") as f:
            done("vconsole: " + " ".join(f.read().split()))
    iwd_active = run("systemctl is-active iwd", capture=True).stdout.strip()
    done(f"сеть: интерфейс {iface()}, iwd "
         f"{'активен' if iwd_active == 'active' else 'не активен'}")
    done(f"qtile: {'установлен' if installed('qtile') else 'нет'} · "
         f"gnome-terminal: {'есть' if installed('gnome-terminal') else 'нет'}")
    done(f"wine: {'установлен' if installed('wine-staging') else 'нет'} · "
         f"yay: {'есть' if installed('yay') else 'нет'}")
    bin_dir = os.path.join(user_home(), ".local", "bin")
    done(f"pbar: {'есть' if os.path.exists(bin_dir + '/pbar') else 'нет'} · "
         f"pacup: {'есть' if os.path.exists(bin_dir + '/pacup') else 'нет'}")
    r = run("systemctl is-enabled getty@tty1.service", capture=True)
    done(f"getty@tty1: {r.stdout.strip() or '?'}")
    dim("железо: lspci · wifi: iwctl device list")


# ═════════════ МОДУЛЬ 9 · ПРОГРЕСС В ТЕРМИНАЛЕ ══════════════════════

PBAR_SRC = r'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pbar — универсальная полоса прогресса для терминала (тема «Инферно»).

Использование:
  pbar --demo                       живая демонстрация полосы
  pbar --label "Метка" --total N    считает строки из stdin и рисует полосу
  какая-то_команда | pbar          если во вводе есть проценты — покажет их
"""
import argparse
import re
import sys
import time

RED, YEL, DIM, BOLD, RST = "\033[38;5;203m", "\033[38;5;220m", "\033[2m", "\033[1m", "\033[0m"
W = 30


def draw(label, pct, extra=""):
    filled = int(W * min(pct, 1.0))
    if pct >= 1.0:
        bar = YEL + "█" * W + RST
        mark = YEL + "✔ готово" + RST
    else:
        bar = RED + "█" * filled + DIM + "░" * (W - filled) + RST
        mark = YEL + "%3d%%" % int(pct * 100) + RST
    tail = "  " + DIM + "· " + extra + RST if extra else ""
    sys.stdout.write("\r  " + BOLD + label + RST + " " + bar + " " + mark + tail + "   ")
    sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description="полоса прогресса «Инферно»")
    ap.add_argument("--label", default="Загрузка")
    ap.add_argument("--total", type=int, default=0, help="сколько строк ждать")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    if args.demo:
        for i in range(1, 61):
            draw(args.label, i / 60, "шаг %d из 60" % i)
            time.sleep(0.04)
        draw(args.label, 1.0)
        print()
        return

    if args.total > 0:
        n = 0
        for _ in sys.stdin:
            n += 1
            draw(args.label, n / args.total, "%d из %d" % (n, args.total))
        draw(args.label, 1.0)
        print()
        return

    # автозахват: ищем проценты или счётчик (m/n) во входном потоке
    pat = re.compile(r"(?:\((\d+)/(\d+)\))|(?:\b(\d+(?:\.\d+)?)%)")
    last = 0.0
    for line in sys.stdin:
        m = pat.search(line)
        if m:
            if m.group(3) is not None:
                last = float(m.group(3)) / 100.0
            else:
                last = int(m.group(1)) / int(m.group(2))
            draw(args.label, last)
    draw(args.label, 1.0)
    print()


if __name__ == "__main__":
    main()
'''

PACUP_SRC = r'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pacup — обновление системы с живой полосой прогресса в стиле «Инферно».

Использование:
  pacup                обновить систему (pacman -Syu)
  pacup --noconfirm    без вопросов
"""
import os
import re
import subprocess
import sys

RED, YEL, DIM, BOLD, RST = "\033[38;5;203m", "\033[38;5;220m", "\033[2m", "\033[1m", "\033[0m"
W = 30

print("\n  " + RED + "◆" + RST + " " + BOLD + "ОБНОВЛЕНИЕ СИСТЕМЫ" + RST
      + DIM + " · pacup · pacman -Syu" + RST + "\n")

args = (["sudo"] if os.geteuid() != 0 else []) + ["pacman", "-Syu"] + sys.argv[1:]
proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, bufsize=1)

cur, total, mib, pkgs, last_shown = 0, 0, 0.0, set(), -1


def bar(pct):
    filled = int(W * min(pct, 1.0))
    if pct >= 1.0:
        return YEL + "█" * W + RST
    return RED + "█" * filled + DIM + "░" * (W - filled) + RST


def redraw():
    if total:
        pct = cur / total
        sys.stdout.write("\r  Загрузка " + bar(pct) + " " + YEL + "%3d%%" % int(pct * 100) + RST
                         + "  " + DIM + "· %d/%d пакетов · %.1f MiB" % (cur, total, mib) + RST + "   ")
        sys.stdout.flush()


for line in proc.stdout:
    line = line.rstrip()
    m = re.search(r"\((\d+)/(\d+)\)", line)
    if m:
        cur, total = int(m.group(1)), int(m.group(2))
        pkgs.add(m.group(0))
        if last_shown != -1:
            sys.stdout.write("\n")
        redraw()
        last_shown = cur
        continue
    s = re.search(r"([\d.]+)\s+MiB", line)
    if s and total:
        mib += float(s.group(1))
        redraw()
        continue
    if line:
        sys.stdout.write("\n")
        last_shown = -1
        print("  " + DIM + "│" + RST + " " + line)
        if total:
            redraw()

proc.wait()
if total:
    sys.stdout.write("\n")
print("  " + YEL + "✔" + RST + " Обновление завершено: " + YEL + str(len(pkgs)) + RST
      + " пакетов, " + YEL + "%.1f MiB" % mib + RST)
sys.exit(proc.returncode)
'''

STARSHIP_SRC = r'''# Тема «Инферно» · чёрный фон, красный и жёлтый
add_newline = true

format = "$python$directory$git_branch$git_status$cmd_duration$line_break$character"

[directory]
style = "bold fg:203"
truncation_length = 3

[git_branch]
symbol = "⎇ "
style = "fg:220"

[git_status]
style = "fg:220"

[python]
symbol = "▸ "
style = "bold fg:220"

[cmd_duration]
min_time = 2000
style = "bold fg:203"

[character]
success_symbol = "[❯](bold fg:220)"
error_symbol = "[❯](bold fg:203)"
'''

ZSH_BLOCK = r'''
# >>> inferno-progress >>>
# Прогресс в терминале · тема «Инферно»
alias up='pacup'
alias pb='pbar --demo'
alias grep='grep --color=auto'
alias ls='ls --color=auto'
# пример: сборка с полосой → cmake .. 2>&1 | pbar --label "Сборка" --total 50
# <<< inferno-progress <<<
'''


def _write_user_file(path: Path, text: str):
    """Записать файл от имени пользователя, а не root."""
    path.write_text(text)
    path.chmod(0o644)
    u = real_user()
    if u:
        import pwd
        pw = pwd.getpwnam(u)
        os.chown(path, pw.pw_uid, pw.pw_gid)


def m_progress():
    head("МОДУЛЬ 9 · ПРОГРЕСС В ТЕРМИНАЛЕ")
    if not ask("установить полосы прогресса и ярлыки в терминал?"):
        return
    home = Path(user_home())
    bin_dir = home / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    ok("ставлю pbar — полосу прогресса для любой команды")
    _write_user_file(bin_dir / "pbar", PBAR_SRC)
    os.chmod(bin_dir / "pbar", 0o755)
    if run(f"{bin_dir}/pbar --demo").returncode == 0:
        done("pbar готов — самопроверка пройдена")
    else:
        warn("pbar установлен, но демо не прошло — проверьте вручную")

    ok("ставлю pacup — обновление системы с живой полосой")
    _write_user_file(bin_dir / "pacup", PACUP_SRC)
    os.chmod(bin_dir / "pacup", 0o755)
    done("команда «up» обновит систему с прогрессом загрузки")

    ok("добавляю ярлыки zsh: up, pb, цветные ls и grep")
    zshrc = home / ".zshrc"
    if zshrc.exists():
        backup(str(zshrc))
    text = zshrc.read_text() if zshrc.exists() else ""
    start, end = "# >>> inferno-progress >>>", "# <<< inferno-progress <<<"
    block = ZSH_BLOCK.strip("\n")
    if start in text and end in text:
        text = text.split(start)[0] + block + text.split(end, 1)[1]
    elif start in text:
        text = text.split(start)[0] + block
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    _write_user_file(zshrc, text)
    done("ярлыки записаны в ~/.zshrc")

    if shutil.which("starship"):
        ok("перекрашиваю приглашение starship в «Инферно»")
        st_cfg = home / ".config" / "starship.toml"
        st_cfg.parent.mkdir(parents=True, exist_ok=True)
        backup(str(st_cfg))
        _write_user_file(st_cfg, STARSHIP_SRC)
        done("красная стрелка ошибки, жёлтая — успех")
    else:
        warn("starship не найден — приглашение не трогаю (pacman -S starship)")

    done("новый терминал: «up» — обновление с полосой, «pb» — демо")
    done("полоса для любой команды: pytest 2>&1 | pbar --label Тесты --total 120")


# ═════════════ МОДУЛЬ 10 · STARTX И ДРАЙВЕРЫ ГРАФИКИ ════════════════

def m_xorg():
    head("МОДУЛЬ 10 · STARTX И ДРАЙВЕРЫ")
    if not ask("установить Xorg, драйверы видеокарты и запуск startx?"):
        return
    run("pacman -Sy --noconfirm", check=True)

    ok("ставлю Xorg и вход в графику")
    pac([
        "xorg-server", "xorg-xinit", "xorg-xrdb", "xorg-xrandr",
        "xorg-xset", "xf86-input-libinput", "mesa",
        "vulkan-icd-loader", "picom", "dmenu",
    ])

    ok("определяю видеокарту по lspci")
    vga = run("lspci 2>/dev/null | grep -i vga", capture=True).stdout.lower()
    if "nvidia" in vga:
        done("видеокарта: NVIDIA")
        ok("ставлю проприетарный драйвер NVIDIA")
        pac(["nvidia-dkms", "nvidia-utils", "nvidia-settings"])
        warn("nvidia-dkms соберёт модуль под ваше ядро — займёт пару минут")
    elif "amd" in vga or "radeon" in vga:
        done("видеокарта: AMD")
        ok("ставлю драйвер AMDGPU")
        pac(["xf86-video-amdgpu", "vulkan-radeon", "mesa-utils"])
    elif "intel" in vga:
        done("видеокарта: Intel")
        ok("ставлю драйвер Intel")
        pac(["vulkan-intel", "mesa-utils"])
    else:
        warn("видеокарта не определена — ставлю универсальный Mesa (modesetting)")
        pac(["vulkan-intel", "mesa-utils"])

    home = user_home()
    if home and os.path.isdir(home):
        ok(f"пишу {home}/.xinitrc — startx поднимет qtile")
        backup(f"{home}/.xinitrc")
        with open(f"{home}/.xinitrc", "w") as f:
            f.write("setxkbmap -option\nexec qtile start\n")
        u = real_user()
        if u:
            run(f"chown {u}:users {home}/.xinitrc")
            run(f"usermod -aG video {u}")
            done(f"пользователь {u} добавлен в группу video")
        if ask("запускать рабочий стол автоматически при входе (tty1)?"):
            zshrc = f"{home}/.zshrc"
            try:
                text = open(zshrc).read() if os.path.exists(zshrc) else ""
            except OSError:
                text = ""
            marker = "# >>> inferno-startx >>>"
            block = (marker + "\n"
                     'if [ -z "$DISPLAY" ] && [ "$(fgconsole)" = 1 ]; then\n'
                     "    exec startx\n"
                     "fi\n"
                     "# <<< inferno-startx <<<")
            if marker in text:
                warn("блок автозапуска уже в ~/.zshrc")
            else:
                backup(zshrc)
                with open(zshrc, "a") as f:
                    f.write("\n\n" + block + "\n")
                if u:
                    run(f"chown {u}:users {zshrc}")
                done("после перезагрузки рабочий стол запустится сам")
    done("startx готов: войдите в tty и введите startx")


# ═══════════════════════ МЕНЮ И ЗАПУСК ══════════════════════════════

MODULES = [
    ("1", "База системы — iwd, qtile, python-стек, звук, zram", m_base),
    ("2", "Русификация — локаль, консольная раскладка", m_locale),
    ("3", "Экран входа «Инферно» — баннер, справка, приветствие", m_getty),
    ("4", "Тема «Инферно» — qtile, nvim, терминал, fastfetch", m_theme),
    ("5", "Раскладка — Alt+Shift (X) и CapsLock (tty)", m_keyboard),
    ("6", "Wine и игры — драйверы, winetricks, yay", m_wine),
    ("7", "Автологин на tty1", m_autologin),
    ("8", "Статус системы — что уже установлено", m_status),
    ("9", "Прогресс в терминале — pbar, pacup, starship", m_progress),
    ("10", "startx и драйверы — Xorg, графика, автозапуск стола", m_xorg),
]


def module_ready(num):
    """Уже установлен — меню покажет «● готов»."""
    if num == "1":
        return installed("qtile") and installed("iwd")
    if num == "2":
        return "ru_RU" in run("locale -a", capture=True).stdout.replace(".utf8", ".UTF-8")
    if num == "3":
        try:
            with open("/etc/issue") as f:
                return "PYTHON" in f.read()
        except OSError:
            return False
    if num == "4":
        return os.path.exists(os.path.join(user_home(), ".config/qtile/config.py"))
    if num == "5":
        return os.path.exists("/etc/X11/xorg.conf.d/00-keyboard.conf")
    if num == "6":
        return installed("wine-staging")
    if num == "7":
        return os.path.exists("/etc/systemd/system/getty@tty1.service.d/autologin.conf")
    if num == "9":
        return os.path.exists(os.path.join(user_home(), ".local/bin/pbar"))
    if num == "10":
        return installed("xorg-server") and installed("xorg-xinit")
    return True


def menu():
    banner()
    print()
    for num, title, _ in MODULES:
        if module_ready(num):
            mark = f"{YEL}● готов{RST}"
        else:
            mark = f"{DIM}○ не готов{RST}"
        print(f"  {RED}{num}{RST}  {title:<53} {mark}")
    print(f"  {RED}A{RST}  {BLD}УСТАНОВИТЬ ВСЁ{RST}")
    print(f"  {RED}0{RST}  Выход")
    print(f"  {DIM}{BAR}{RST}")


def main():
    if "--preview" in sys.argv:
        banner()
        print(f"{DIM}  превью: меню без установки{RST}")
        return
    if need_root():
        return
    while True:
        menu()
        try:
            choice = input(f"  {YEL}выбор:{RST} ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if choice == "0":
            done("до встречи!")
            return
        if choice == "a":
            order = ["1", "10", "2", "3", "4", "5", "6", "9", "7"]
            ok("полная установка: " + " → ".join(order))
            for num in order:
                title, fn = next((t, f) for n, t, f in MODULES if n == num)
                head(f"МОДУЛЬ {num} · {title.split(' — ')[0].upper()}")
                fn()
            head("ГОТОВО")
            done("перезагрузите систему: reboot")
            return
        for num, _, fn in MODULES:
            if choice == num:
                fn()
                break
        else:
            warn("нет такого пункта")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{DIM}прервано{RST}")
