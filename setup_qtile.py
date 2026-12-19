#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
setup_qtile.py — установщик окружения Qtile + Everforest Dark (v1.4)
Запуск: python setup_qtile.py   (в установленной Arch, под своим пользователем)
Лог: ~/.local/share/setup-qtile.log
"""

import os, sys, subprocess, shutil

C_RESET, C_BLUE, C_YEL, C_GRN, C_RED, C_GRY = ("\033[0m", "\033[1;34m",
    "\033[1;33m", "\033[1;32m", "\033[1;31m", "\033[90m")
HOME = os.path.expanduser("~")
LOG = os.path.join(HOME, ".local/share/setup-qtile.log")

PY_LOGO = r"""
            __
   ______  / /_  ____ _
  / ____/ / __ \/ __ `/    QTILE + PYTHON
 / /___  / / / / /_/ /     v1.4
 \____/ /_/ /_/\__,_/
"""

def log(msg):
    print(msg)
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f: f.write(msg + "\n")
    except Exception: pass

def run(cmd, check=True, quiet=False):
    if not quiet: log("$ " + cmd)
    r = subprocess.run(cmd, shell=True, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if not quiet and r.stdout: log(r.stdout)
    if check and r.returncode != 0:
        log(C_RED + "[!!] команда не удалась: " + cmd + C_RESET); sys.exit(1)
    return r

def ok(msg):   log("  " + C_GRN + "[ OK ]" + C_RESET + " " + msg)
def info(msg): log("  " + C_YEL + "[ .. ]" + C_RESET + " " + msg)

def print_banner():
    print(C_BLUE + PY_LOGO + C_RESET)
    line = "█" * 22
    print(C_YEL + line + C_RESET)
    print(C_YEL + "QTILE SETUP".center(22) + C_RESET)
    print(C_YEL + line + C_RESET)
    print(C_GRY + "  Qtile + Everforest Dark + vim + neofetch (логотип Python)"
          + C_RESET)

def step(n, title):
    log("\n" + C_BLUE + "=== Шаг %d/8: %s ===" % (n, title) + C_RESET)

# палитра Everforest Dark — 13 цветов
EVER = {"bg": "#2f383e",  "bg2": "#3a4750", "fg": "#d3c6aa",
        "red": "#e67e80", "orng": "#e69875", "yell": "#dbbc7f",
        "aqua": "#a7c080", "blue": "#7fbbb3", "purp": "#d699b6",
        "grey": "#9da9a0", "grey2": "#859289", "green": "#83c092",
        "black": "#2b3339"}

def write(path, content, executable=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    if executable: os.chmod(path, 0o755)
    info("записан " + path)

def s1_check():
    step(1, "Проверка системы")
    if sys.platform != "linux":
        log(C_RED + "[!!] нужен Arch Linux" + C_RESET); sys.exit(1)
    r = run("pacman -V", check=False, quiet=True)
    if r.returncode != 0:
        log(C_RED + "[!!] pacman не найден — это не Arch" + C_RESET); sys.exit(1)
    info("пользователь: " + os.environ.get("USER", "?"))
    ok("система проверена")

def s2_packages():
    step(2, "Пакеты")
    pkgs = ("xorg-server xorg-xinit xorg-xrandr xf86-input-libinput "
            "qtile picom rofi feh network-manager-applet "
            "xfce4-terminal neofetch vim python-pip "
            "python-psutil python-xdg python-dbus-next ttf-jetbrains-mono "
            "pulseaudio pavucontrol brightnessctl")
    run("sudo pacman -Sy --noconfirm --needed " + pkgs)
    ok("пакеты установлены")

def s3_qtile_config():
    step(3, "Конфиг Qtile — тема Everforest Dark")
    cfg = """# ~/.config/qtile/config.py — Everforest Dark
from libqtile import bar, layout, widget, hook
from libqtile.config import Key, Group, Screen
from libqtile.lazy import lazy
from subprocess import call

E = {
    "bg": "%(bg)s",  "bg2": "%(bg2)s", "fg": "%(fg)s",
    "red": "%(red)s", "org": "%(orng)s", "yel": "%(yell)s",
    "aqua": "%(aqua)s", "blue": "%(blue)s", "purp": "%(purp)s",
    "grey": "%(grey)s", "grey2": "%(grey2)s", "green": "%(green)s",
}
FONT = "JetBrains Mono 12"

mod = "mod4"
keys = [
    Key([mod], "Return", lazy.spawn("xfce4-terminal")),
    Key([mod], "d", lazy.spawn("rofi -show drun")),
    Key([mod], "f", lazy.window.toggle_floating()),
    Key([mod], "q", lazy.window.kill()),
    Key([mod, "control"], "r", lazy.restart()),
    Key([mod, "control"], "q", lazy.shutdown()),
    Key([mod], "h", lazy.layout.left()), Key([mod], "l", lazy.layout.right()),
    Key([mod], "j", lazy.layout.down()), Key([mod], "k", lazy.layout.up()),
    Key([mod, "control"], "h", lazy.layout.grow_left()),
    Key([mod, "control"], "l", lazy.layout.grow_right()),
]

groups = [Group(str(i), layout="monadtall") for i in range(1, 7)]
for i in range(1, 7):
    keys += [Key([mod], str(i), lazy.group[str(i)].toscreen())]

layouts = [
    layout.MonadTall(border_width=2, border_focus=E["aqua"],
                     border_normal=E["grey2"], margin=6),
    layout.Max(),
]

widget_defaults = dict(font=FONT, fontsize=12, padding=4,
                       background=E["bg"], foreground=E["fg"])

def bar_widgets():
    import glob
    widgets = [
        widget.TextBox("A", color=E["aqua"], **widget_defaults),
        widget.GroupBox(active=E["grey"], inactive=E["grey2"],
                        this_current_screen_border=E["aqua"],
                        this_screen_border=E["green"], **widget_defaults),
        widget.WindowName(color=E["fg"], **widget_defaults),
        widget.Systray(icon_size=16, **widget_defaults),
        widget.KeyboardLayout(configured_keyboards=["ru", "us"],
                              display_map={"ru": "ru", "us": "us"},
                              **widget_defaults),
    ]
    if glob.glob("/sys/class/power_supply/BAT*"):
        widgets.append(widget.Battery(format="{percent:2.0f}%%",
                                      low_battery=E["red"],
                                      **widget_defaults))
    widgets.append(widget.Clock(format="%%H:%%M", **widget_defaults))
    return widgets

screens = [Screen(top=bar.Bar(bar_widgets(), 26, background=E["bg"]))]

@hook.subscribe.startup_once
def autostart():
    call("picom -b", shell=True)
    call("feh --bg-color '%%s'" %% E["bg"], shell=True)
""" % EVER
    write(os.path.join(HOME, ".config/qtile/config.py"), cfg)
    write(os.path.join(HOME, ".xinitrc"), "exec qtile start\n")

def s4_vim():
    step(4, "vim: плагины и everforest-тема")
    vimrc = """" ~/.vimrc — Everforest Dark + Python
"""
    # (содержимое собирается ниже — двойные кавычки внутри запрещены)
    vimrc_body = "\n".join([
        "set nocompatible",
        "filetype plugin indent on",
        "syntax on",
        "set number relativenumber termguicolors",
        "set tabstop=4 shiftwidth=4 expandtab",
        "call plug#begin('~/.vim/plugged')",
        "Plug 'tpope/vim-sensible'",
        "Plug 'scrooloose/nerdtree'",
        "Plug 'itchyny/lightline.vim'",
        "Plug 'sainnhe/everforest'",
        "call plug#end()",
        "colorscheme everforest",
        "set background=dark",
        "let g:lightline = {'colorscheme': 'everforest'}",
        "autocmd VimEnter * NERDTree",
        "nnoremap <F2> :NERDTreeToggle<CR>",
        "autocmd BufNewFile,BufRead *.py setlocal colorcolumn=79",
        "\" ~/.vimrc — Everforest Dark + Python",
    ])
    write(os.path.join(HOME, ".vimrc"), vimrc_body)
    run("curl -fLo ~/.vim/autoload/plug.vim --create-dirs "
        "https://raw.githubusercontent.com/junegunn/vim-plug/master/plug.vim",
        check=False)
    run("vim -es -u ~/.vimrc -c 'PlugInstall --sync' -c qa", check=False)
    ok("vim настроен (NERDTree по F2, everforest)")

def s5_python_tools():
    step(5, "Python-инструменты")
    run("pip install --user --upgrade pylint mypy ipython black flake8",
        check=False)
    ok("pylint, mypy, ipython, black, flake8")

def s6_wallpaper():
    step(6, "Обои Everforest (градиент)")
    wp_dir = os.path.join(HOME, ".local/share/backgrounds")
    os.makedirs(wp_dir, exist_ok=True)
    wp = os.path.join(wp_dir, "everforest.png")
    import zlib, struct
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data)))
    cols, rows = 512, 512
    def hx(i):
        s = "%06x" % i
        return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    c0, c1 = hx(int(EVER["bg"][1:], 16)), hx(int(EVER["grey2"][1:], 16))
    def px(y):
        t = y / (rows - 1)
        return bytes(int(c0[k]*(1-t) + c1[k]*t) for k in range(3))
    raw = b"".join(b"\x00" + b"".join(px(y) for _ in range(cols))
                   for y in range(rows))
    ihdr = struct.pack(">IIBBBBB", cols, rows, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(wp, "wb") as f: f.write(png)
    run("feh --bg-fill " + wp, check=False)
    ok("обои: " + wp)

def s7_neofetch_logo():
    step(7, "Логотип Python в neofetch + автозапуск")
    ascii_logo = (
        "\n"
        "${c1}            __\n"
        "   ______  / /_  ____ _\n"
        "  / ____/ / __ \\/ __ \\\n"
        " / /___  / / / / /_/ /\n"
        " \\____/ /_/ /_/\\__,_/\n"
        "\n"
        "${c2}   python-made arch\n")
    write(os.path.join(HOME, ".config/neofetch/python.ascii"), ascii_logo)
    bashrc = os.path.join(HOME, ".bashrc")
    marker = "# логотип Python при каждом запуске терминала (setup_qtile.py)"
    block = (marker + "\n"
             "if command -v neofetch >/dev/null 2>&1; then\n"
             "    neofetch --ascii \"$HOME/.config/neofetch/python.ascii\""
             " --ascii_colors 4 3\n"
             "fi\n")
    with open(bashrc, "a+", encoding="utf-8") as f:
        f.seek(0)
        if marker not in f.read():
            f.write("\n" + block)
    ok("ascii-логотип записан, автозапуск в .bashrc добавлен")

def s8_final():
    step(8, "Итоговая проверка")
    def check(desc, cond):
        if cond: ok(desc)
        else: log("  " + C_RED + "[FAIL]" + C_RESET + " " + desc)
    check("qtile установлен", shutil.which("qtile") is not None)
    check("конфиг Qtile на месте",
          os.path.exists(os.path.join(HOME, ".config/qtile/config.py")))
    check(".xinitrc с автозапуском qtile",
          os.path.exists(os.path.join(HOME, ".xinitrc")))
    check("vimrc с everforest", os.path.exists(os.path.join(HOME, ".vimrc")))
    check("обои Everforest",
          os.path.exists(os.path.join(HOME, ".local/share/backgrounds/everforest.png")))
    check("логотип Python в neofetch",
          os.path.exists(os.path.join(HOME, ".config/neofetch/python.ascii")))
    check("автозапуск в .bashrc",
          "python.ascii" in open(os.path.join(HOME, ".bashrc")).read())
    log(C_GRN + "\n  Готово! Перезапусти Qtile: Super+Ctrl+R" + C_RESET)

def main():
    if os.geteuid() == 0:
        print(C_RED + "запусти под своим пользователем, не от root" + C_RESET)
        sys.exit(1)
    print_banner()
    s1_check(); s2_packages(); s3_qtile_config(); s4_vim()
    s5_python_tools(); s6_wallpaper(); s7_neofetch_logo(); s8_final()

if __name__ == "__main__":
    main()
