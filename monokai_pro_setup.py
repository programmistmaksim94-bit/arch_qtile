#!/usr/bin/env python3
"""Monokai Pro setup для Arch Linux — один файл, только стандартная библиотека.

Применяет палитру Monokai Pro к:
  * xfce4-terminal  — меняет только цветовые ключи, шрифт сохраняется;
  * Zsh             — Powerlevel10k / Starship / базовый prompt;
  * Neovim          — Python-IDE: LSP pyright, автодополнение, Telescope,
                      nvim-tree, lualine, Treesitter, ruff + black;
  * Vim             — coc.nvim (coc-pyright) + ALE;
  * Qtile           — бар одной сплошной жёлтой лентой 14px,
                      мод+b прячет бар, мод+shift+b показывает;
  * обои            — по флагу --wallpaper или файл wallpaper.png рядом.

Скрипт идемпотентен: повторный запуск обновляет конфиги, а не дублирует их.
Перед изменениями делает бэкапы вида имя.bak.YYYYMMDD-HHMMSS.

Запуск:
    python3 monokai_pro_setup.py --dry-run        # посмотреть план
    python3 monokai_pro_setup.py                  # применить всё
    python3 monokai_pro_setup.py --only terminal qtile
    python3 monokai_pro_setup.py --wallpaper ~/pics/wall.png
"""
from __future__ import annotations

import argparse
import datetime
import os
import pathlib
import shutil
import subprocess
import sys

STEPS = ["terminal", "zsh", "neovim", "vim", "qtile", "wallpaper"]

MARK_START = "# >>> monokai_pro_setup >>>"
MARK_END = "# <<< monokai_pro_setup <<<"


# ---------------------------------------------------------------- утилиты
def check_root() -> bool:
    """True, если запущено от root — так нельзя."""
    return hasattr(os, "geteuid") and os.geteuid() == 0


def backup(path: pathlib.Path):
    """Копия файла рядом с оригиналом. Возвращает путь к бэкапу или None."""
    if path.exists():
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        bak = path.with_name(path.name + ".bak." + stamp)
        shutil.copy2(path, bak)
        return bak
    return None


# ---------------------------------------------------------------- runner
class Runner:
    """Собирает план и делает записи. В dry-run ничего не пишет."""

    def __init__(self, dry_run: bool):
        self.dry_run = dry_run
        self.acted = []
        self.skipped = []
        self.failed = []

    def say(self, msg: str) -> None:
        print("  " + msg)

    def plan(self, msg: str) -> None:
        if self.dry_run:
            print("  [dry-run] " + msg)

    def skip(self, msg: str) -> None:
        self.skipped.append(msg)
        print("  ~ пропущено: " + msg)

    def done(self, msg: str) -> None:
        self.acted.append(msg)

    def write(self, path: pathlib.Path, content: str, title: str) -> None:
        """Запись файла целиком с бэкапом."""
        path = pathlib.Path(path).expanduser()
        if self.dry_run:
            self.plan(title + " -> " + str(path))
            self.done(title)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        bak = backup(path)
        if bak:
            self.say("бэкап: " + bak.name)
        path.write_text(content, encoding="utf-8")
        self.done(title + " -> " + str(path))

    def edit(self, path: pathlib.Path, transform, title: str, fresh: str = "") -> None:
        """transform(текст) -> текст; если файла нет, пишет fresh."""
        path = pathlib.Path(path).expanduser()
        if self.dry_run:
            self.plan(title + " -> " + str(path))
            self.done(title)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            bak = backup(path)
            if bak:
                self.say("бэкап: " + bak.name)
            new_text = transform(path.read_text(encoding="utf-8", errors="replace"))
        else:
            new_text = fresh
        path.write_text(new_text, encoding="utf-8")
        self.done(title + " -> " + str(path))


def replace_marked(text: str, block: str) -> str:
    """Обновляет наш блок между маркерами, иначе добавляет в конец."""
    start = text.find(MARK_START)
    end = text.find(MARK_END)
    if start != -1 and end != -1 and end > start:
        tail = text[end + len(MARK_END):].lstrip("\n")
        return text[:start] + block + ("\n" + tail if tail else "\n")
    return text.rstrip("\n") + "\n\n" + block if text.strip() else block


# ================================================================ терминал
TERMINAL_COLORS = {
    "colorPalette": "#2D2A2E;#FF6188;#A9DC76;#FFD866;#78DCE8;#AB9DF2;#78DCE8;#FCFCFA;#727072;#FF6188;#A9DC76;#FFD866;#78DCE8;#AB9DF2;#78DCE8;#FCFCFA",
    "colorForeground": "#FCFCFA",
    "colorBackground": "#2D2A2E",
    "colorCursor": "#FFD866",
    "colorCursorForeground": "#2D2A2E",
    "colorBoldIsBright": "false",
}


def update_terminalrc(text: str) -> str:
    lines = text.splitlines()
    keys_found = set()
    out = []
    for line in lines:
        key = line.split("=", 1)[0].strip() if "=" in line else None
        if key in TERMINAL_COLORS:
            out.append(key + "=" + TERMINAL_COLORS[key])
            keys_found.add(key)
        else:
            out.append(line)
    missing = [k for k in TERMINAL_COLORS if k not in keys_found]
    if missing:
        at = 0
        for i, line in enumerate(out):
            if line.strip().lower() == "[general]":
                at = i + 1
                break
        else:
            out.insert(0, "[General]")
            at = 1
        for k in reversed(missing):
            out.insert(at, k + "=" + TERMINAL_COLORS[k])
    return "\n".join(out) + "\n"


def step_terminal(r: Runner) -> None:
    rc = pathlib.Path("~/.config/xfce4-terminal/terminalrc").expanduser()
    if r.dry_run:
        r.plan("палитра Monokai Pro -> " + str(rc))
        r.done("xfce4-terminal")
        return
    if rc.exists():
        r.edit(rc, update_terminalrc, "xfce4-terminal (обновление цветов)")
    else:
        body = "\n".join(k + "=" + v for k, v in TERMINAL_COLORS.items())
        r.edit(rc, update_terminalrc, "xfce4-terminal (создание)",
               fresh="[General]\n" + body + "\n")
    r.say("xfce4-terminal готов; шрифт и прочие настройки не тронуты")


# ================================================================ zsh
P10K_BLOCK = MARK_START + """
# Цвета Monokai Pro для Powerlevel10k
typeset -g POWERLEVEL9K_DIR_FOREGROUND='#AB9DF2'
typeset -g POWERLEVEL9K_DIR_SHORTENED_FOREGROUND='#727072'
typeset -g POWERLEVEL9K_VCS_CLEAN_FOREGROUND='#A9DC76'
typeset -g POWERLEVEL9K_VCS_MODIFIED_FOREGROUND='#FF6188'
typeset -g POWERLEVEL9K_VCS_UNTRACKED_FOREGROUND='#FC9867'
typeset -g POWERLEVEL9K_PROMPT_CHAR_OK_VIINS_CONTENT_EXPANSION='%F{#A9DC76}>%f'
typeset -g POWERLEVEL9K_PROMPT_CHAR_ERROR_VIINS_CONTENT_EXPANSION='%F{#FF6188}>%f'
""" + MARK_END

BASIC_ZSH_BLOCK = MARK_START + """
# Базовый prompt Monokai Pro
autoload -Uz compinit && compinit
setopt autocd
HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
PROMPT='%F{#AB9DF2}%~%f %# %F{#A9DC76}>%f '
alias ls='ls --color=auto'
""" + MARK_END

STARSHIP_TOML = """# monokai_pro_setup.py — тема Monokai Pro
add_newline = true

[character]
success_symbol = "[OK](bold #A9DC76)"
error_symbol = "[X](bold #FF6188)"

[directory]
style = "bold #AB9DF2"

[git_branch]
style = "bold #A9DC76"

[git_status]
style = "#FF6188"

[cmd_duration]
min_time = 2000
style = "bold #FFD866"

[python]
symbol = "py "
style = "#FFD866"
"""


def step_zsh(r: Runner) -> None:
    home = pathlib.Path.home()
    p10k = home / ".p10k.zsh"
    p10k2 = home / ".config/zsh/.p10k.zsh"
    starship_cfg = home / ".config/starship.toml"
    starship_bin = shutil.which("starship")

    if p10k.exists() or p10k2.exists():
        rc = home / ".zshrc"
        r.edit(rc, lambda t: replace_marked(t, P10K_BLOCK + "\n"), "Zsh (Powerlevel10k)")
    elif starship_bin or starship_cfg.exists():
        r.write(starship_cfg, STARSHIP_TOML, "Zsh (Starship)")
    else:
        rc = home / ".zshrc"
        r.edit(rc, lambda t: replace_marked(t, BASIC_ZSH_BLOCK + "\n"), "Zsh (базовый)")


# ================================================================ neovim
NVIM_INIT_LUA = """\
-- init.lua — сгенерировано monokai_pro_setup.py
-- IDE подключается из lua/plugins/monokai_pro_ide.lua (import = "plugins").
vim.g.mapleader = " "
vim.opt.number = true
vim.opt.termguicolors = true
vim.opt.expandtab = true
vim.opt.shiftwidth = 4
vim.opt.tabstop = 4
vim.opt.clipboard = "unnamedplus"

local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not (vim.uv or vim.loop).fs_stat(lazypath) then
  vim.fn.system({
    "git", "clone", "--filter=blob:none",
    "https://github.com/folke/lazy.nvim.git", "--branch=stable", lazypath,
  })
end
vim.opt.rtp:prepend(lazypath)

require("lazy").setup({
  { import = "plugins" },
}, {
  install = { colorscheme = { "monokai-pro" } },
})
"""

NVIM_IDE_LUA = """\
-- lua/plugins/monokai_pro_ide.lua — Python-IDE в палитре Monokai Pro.
-- Сгенерировано monokai_pro_setup.py. Подключается через { import = "plugins" }.
-- Внешние зависимости: sudo pacman -S pyright ruff python-black
return {
  {
    "loctux/monokai-pro.nvim",
    lazy = false,
    priority = 1000,
    config = function()
      pcall(vim.cmd.colorscheme, "monokai-pro")
    end,
  },
  {
    "nvim-lualine/lualine.nvim",
    config = function()
      require("lualine").setup({
        options = { theme = "auto", section_separators = "", component_separators = "" },
      })
    end,
  },
  {
    "neovim/nvim-lspconfig",
    dependencies = { "hrsh7th/cmp-nvim-lsp" },
    config = function()
      local caps = require("cmp_nvim_lsp").default_capabilities()
      require("lspconfig").pyright.setup({
        capabilities = caps,
        settings = {
          python = {
            analysis = {
              autoSearchPaths = true,
              useLibraryCodeForTypes = true,
              diagnosticMode = "workspace",
            },
          },
        },
      })
      local opts = { noremap = true, silent = true }
      vim.keymap.set("n", "gd", vim.lsp.buf.definition, opts)
      vim.keymap.set("n", "K", vim.lsp.buf.hover, opts)
      vim.keymap.set("n", "gi", vim.lsp.buf.implementation, opts)
      vim.keymap.set("n", "gr", vim.lsp.buf.references, opts)
      vim.keymap.set("n", "<leader>rn", vim.lsp.buf.rename, opts)
      vim.keymap.set("n", "<leader>ca", vim.lsp.buf.code_action, opts)
      vim.diagnostic.config({
        virtual_text = true,
        signs = {
          text = {
            [vim.diagnostic.severity.ERROR] = "✗",
            [vim.diagnostic.severity.WARN] = "⚠",
          },
        },
      })
      vim.api.nvim_set_hl(0, "DiagnosticError", { fg = "#FF6188" })
      vim.api.nvim_set_hl(0, "DiagnosticWarn", { fg = "#FFD866" })
    end,
  },
  {
    "hrsh7th/nvim-cmp",
    dependencies = {
      "hrsh7th/cmp-nvim-lsp",
      "hrsh7th/cmp-buffer",
      "hrsh7th/cmp-path",
      "L3MON4D3/LuaSnip",
      "saadparwaiz1/cmp_luasnip",
    },
    config = function()
      local cmp = require("cmp")
      local luasnip = require("luasnip")
      cmp.setup({
        snippet = { expand = function(args) luasnip.lsp_expand(args.body) end },
        mapping = cmp.mapping.preset.insert({
          ["<C-Space>"] = cmp.mapping.complete(),
          ["<Tab>"] = cmp.mapping(function(fallback)
            if cmp.visible() then
              cmp.select_next_item()
            elseif luasnip.expand_or_jumpable() then
              luasnip.expand_or_jump()
            else
              fallback()
            end
          end, { "i", "s" }),
          ["<S-Tab>"] = cmp.mapping(function(fallback)
            if cmp.visible() then
              cmp.select_prev_item()
            elseif luasnip.jumpable(-1) then
              luasnip.jump(-1)
            else
              fallback()
            end
          end, { "i", "s" }),
          ["<CR>"] = cmp.mapping.confirm({ select = true }),
        }),
        sources = cmp.config.sources({
          { name = "nvim_lsp" },
          { name = "luasnip" },
        }, {
          { name = "buffer" },
          { name = "path" },
        }),
      })
    end,
  },
  {
    "nvim-treesitter/nvim-treesitter",
    build = ":TSUpdate",
    config = function()
      require("nvim-treesitter.configs").setup({
        ensure_installed = { "python", "bash", "lua", "yaml", "toml", "json" },
        highlight = { enable = true },
      })
    end,
  },
  {
    "nvimtools/none-ls.nvim",
    dependencies = { "nvim-lua/plenary.nvim" },
    config = function()
      local nls = require("null-ls")
      nls.setup({
        sources = {
          nls.builtins.diagnostics.ruff,
          nls.builtins.formatting.black,
        },
      })
      vim.keymap.set("n", "<leader>f", function()
        vim.lsp.buf.format({ async = true })
      end)
    end,
  },
  {
    "nvim-telescope/telescope.nvim",
    dependencies = { "nvim-lua/plenary.nvim" },
    keys = {
      { "<leader>ff", "<cmd>Telescope find_files<cr>", desc = "Файлы" },
      { "<leader>fg", "<cmd>Telescope live_grep<cr>", desc = "Grep по проекту" },
      { "<leader>fb", "<cmd>Telescope buffers<cr>", desc = "Буферы" },
    },
  },
  {
    "nvim-tree/nvim-tree.lua",
    keys = { { "<leader>e", "<cmd>NvimTreeToggle<cr>", desc = "Файловое дерево" } },
    config = function()
      require("nvim-tree").setup({})
    end,
  },
  {
    "lukas-reineke/indent-blankline.nvim",
    main = "ibl",
    config = function()
      require("ibl").setup({})
    end,
  },
  {
    "windwp/nvim-autopairs",
    event = "InsertEnter",
    config = function()
      require("nvim-autopairs").setup({})
    end,
  },
  {
    "numToStr/Comment.nvim",
    keys = {
      { "<leader>/", "<cmd>lua require('Comment.api').toggle.lin()<cr>", desc = "Комментарий" },
    },
    config = function()
      require("Comment").setup({})
    end,
  },
}
"""


def step_neovim(r: Runner) -> None:
    nvim_dir = pathlib.Path("~/.config/nvim").expanduser()
    init = nvim_dir / "init.lua"
    ide = nvim_dir / "lua/plugins/monokai_pro_ide.lua"

    if init.exists():
        r.edit(ide, lambda _: NVIM_IDE_LUA, "Neovim IDE (модуль)")
        r.say("свой init.lua не тронут; проверь, что в lazy.setup есть { import = 'plugins' }")
    else:
        r.write(init, NVIM_INIT_LUA, "Neovim init.lua")
        r.edit(ide, lambda _: NVIM_IDE_LUA, "Neovim IDE (модуль)")
    r.say("плагины подтянутся при первом запуске nvim; сервер и инструменты:")
    r.say("sudo pacman -S pyright ruff python-black")


# ================================================================ vim
VIMRC_BLOCK = MARK_START + """
" Python-IDE для Vim: coc.nvim (pyright) + ALE (ruff/black)
set nocompatible
set number
set termguicolors
set expandtab shiftwidth=4 tabstop=4
set signcolumn=yes

call plug#begin('~/.vim/plugged')
Plug 'neoclide/coc.nvim', {'branch': 'release'}
Plug 'dense-analysis/ale'
Plug 'sickill/vim-monokai'
call plug#end()

colorscheme monokai

" coc-pyright поставится при первом запуске vim
let g:coc_global_extensions = ['coc-pyright']

nmap <silent> gd <Plug>(coc-definition)
nmap <silent> K :call CocActionAsync('doHover')<CR>
nmap <silent> gr <Plug>(coc-references)
nmap <leader>rn <Plug>(coc-rename)

let g:ale_linters = {'python': ['ruff']}
let g:ale_fixers = {'python': ['black']}
let g:ale_fix_on_save = 1
let g:ale_sign_error = '✗'
let g:ale_sign_warning = '⚠'
highlight ALEErrorSign guifg=#FF6188
highlight ALEWarningSign guifg=#FFD866
""" + MARK_END


def step_vim(r: Runner) -> None:
    vimrc = pathlib.Path("~/.vimrc").expanduser()
    if not vimrc.exists() and shutil.which("vim") is None:
        r.skip("Vim не установлен и ~/.vimrc нет")
        return
    r.edit(vimrc, lambda t: replace_marked(t, VIMRC_BLOCK + "\n"), "Vim (IDE-блок)")
    r.say("в Vim выполни :PlugInstall (нужен vim-plug: sudo pacman -S vim-plug)")


# ================================================================ qtile
QTILE_CONFIG = """# ~/.config/qtile/config.py
# Сгенерировано monokai_pro_setup.py — палитра Monokai Pro.
# Бар: одна сплошная жёлтая лента 14px; мод+b прячет её, мод+shift+b возвращает.
from libqtile import bar, layout, widget
from libqtile.config import Group, Key, Screen
from libqtile.lazy import lazy

colors = {
    "bg": "#2D2A2E",
    "bg2": "#423F42",
    "fg": "#FCFCFA",
    "comment": "#727072",
    "red": "#FF6188",
    "orange": "#FC9867",
    "yellow": "#FFD866",
    "green": "#A9DC76",
    "blue": "#78DCE8",
    "violet": "#AB9DF2",
}

mod = "mod4"
terminal = "xfce4-terminal"

keys = [
    Key([mod], "Return", lazy.spawn(terminal), desc="Терминал"),
    Key([mod], "d", lazy.spawn("rofi -show drun"), desc="Меню приложений"),
    Key([mod], "w", lazy.window.kill(), desc="Закрыть окно"),
    Key([mod, "control"], "r", lazy.restart(), desc="Перезапуск Qtile"),
    Key([mod, "control"], "q", lazy.shutdown(), desc="Выход"),
    Key([mod], "b", lazy.hide_bar(), desc="Спрятать бар"),
    Key([mod, "shift"], "b", lazy.show_bar(), desc="Показать бар"),
    Key([mod], "Left", lazy.layout.left(), desc="Влево"),
    Key([mod], "Right", lazy.layout.right(), desc="Вправо"),
    Key([mod], "Down", lazy.layout.down(), desc="Вниз"),
    Key([mod], "Up", lazy.layout.up(), desc="Вверх"),
    Key([mod, "shift"], "Down", lazy.layout.shuffle_down(), desc="Окно вниз"),
    Key([mod, "shift"], "Up", lazy.layout.shuffle_up(), desc="Окно вверх"),
    Key([mod, "control"], "Left", lazy.layout.shrink(), desc="Сузить"),
    Key([mod, "control"], "Right", lazy.layout.grow(), desc="Расширить"),
    Key([mod, "control"], "n", lazy.layout.normalize(), desc="Сбросить размеры"),
    Key([mod], "Tab", lazy.next_layout(), desc="Следующая раскладка"),
]

groups = [Group(i) for i in "12345"]

for i in groups:
    keys.extend([
        Key([mod], i.name, lazy.group[i.name].toscreen(), desc="Стол " + i.name),
        Key([mod, "shift"], i.name,
            lazy.window.togroup(i.name), desc="На стол " + i.name),
    ])

layouts = [
    layout.MonadTall(
        border_focus=colors["yellow"],
        border_normal=colors["bg2"],
        border_width=2,
        margin=6,
        single_border=True,
    ),
    layout.Max(),
]

widget_defaults = dict(font="monospace", fontsize=8, padding=2)

screens = [
    Screen(
        top=bar.Bar(
            [
                # Логотип Python (глиф Nerd Font; если квадрат — замени на "py")
                widget.TextBox(
                    text="",
                    fontsize=10,
                    foreground=colors["bg"],
                    padding=4,
                ),
                widget.GroupBox(
                    fontsize=8,
                    padding=1,
                    spacing=2,
                    active=colors["bg"],
                    inactive=colors["bg"],
                    this_current_screen_border=colors["bg"],
                    this_screen_border=colors["bg"],
                    other_current_screen_border=colors["bg"],
                    other_screen_border=colors["bg"],
                    urgent_border=colors["red"],
                    urgent_alert_method="border",
                    block_highlight_text_color=colors["yellow"],
                    highlight_method="block",
                ),
                widget.WindowName(
                    foreground=colors["bg"],
                    fontsize=7,
                    padding=3,
                ),
                widget.Clock(
                    format=" %H:%M",
                    foreground=colors["bg"],
                ),
            ],
            14,
            background=colors["yellow"],
        ),
    ),
]

# Мышь
mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(),
         start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(),
         start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []
follow_mouse_focus = True
bring_front_click = False
cursor_warp = False
auto_fullscreen = True
focus_on_window_activation = "smart"
"""


def step_qtile(r: Runner) -> None:
    cfg = pathlib.Path("~/.config/qtile/config.py").expanduser()
    r.edit(cfg, lambda _: QTILE_CONFIG, "Qtile (полный конфиг, бар-лента 14px)")
    r.say("мод+ctrl+r — перезапуск Qtile; мод+b прячет бар")


# ================================================================ обои
def step_wallpaper(r: Runner, src: pathlib.Path) -> None:
    if r.dry_run:
        r.plan("обои " + str(src) + " -> ~/.local/share/wallpapers/ и применение")
        r.done("обои")
        return
    if not src.exists():
        r.skip("файл обоев не найден: " + str(src))
        return
    dst_dir = pathlib.Path("~/.local/share/wallpapers").expanduser()
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / ("monokai_pro_wall" + src.suffix)
    shutil.copy2(src, dst)
    feh = shutil.which("feh")
    nitrogen = shutil.which("nitrogen")
    if feh:
        run(["feh", "--bg-scale", str(dst)])
        r.done("обои через feh -> " + str(dst))
    elif nitrogen:
        run(["nitrogen", "--set-zoom", "--save", str(dst)])
        r.done("обои через nitrogen -> " + str(dst))
    else:
        r.say("файл скопирован в " + str(dst) + ", но feh/nitrogen не найдены")


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("команда " + " ".join(cmd) + ": " + proc.stderr.strip())


# ================================================================ main
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Установка темы Monokai Pro и Python-IDE для Arch Linux")
    parser.add_argument("--dry-run", action="store_true",
                        help="показать план, ничего не меняя")
    parser.add_argument("--only", nargs="*", choices=STEPS,
                        help="выполнить только перечисленные шаги")
    parser.add_argument("--wallpaper", type=pathlib.Path, default=None,
                        help="файл обоев (png/jpg)")
    args = parser.parse_args()

    if check_root():
        print("Не запускай скрипт от root — конфиги уйдут не в ту домашнюю папку.")
        return 1

    only = set(args.only) if args.only else set(STEPS)
    r = Runner(dry_run=args.dry_run)

    plan = []
    if "terminal" in only:
        plan.append(("terminal", lambda: step_terminal(r)))
    if "zsh" in only:
        plan.append(("zsh", lambda: step_zsh(r)))
    if "neovim" in only:
        plan.append(("neovim", lambda: step_neovim(r)))
    if "vim" in only:
        plan.append(("vim", lambda: step_vim(r)))
    if "qtile" in only:
        plan.append(("qtile", lambda: step_qtile(r)))
    if "wallpaper" in only:
        src = args.wallpaper or pathlib.Path(sys.argv[0]).parent / "wallpaper.png"
        plan.append(("wallpaper", lambda: step_wallpaper(r, src)))

    print("Monokai Pro setup" + (" (dry-run)" if args.dry_run else ""))
    for name, fn in plan:
        print("\n[" + name + "]")
        try:
            fn()
        except Exception as exc:  # один шаг не роняет остальные
            r.failed.append(name + ": " + str(exc))
            print("  ! ошибка: " + str(exc))

    print("\n=== Итог ===")
    done_names = sorted({s.split()[0] for s in r.acted})
    print("Выполнено: " + (", ".join(done_names) if done_names else "-"))
    print("Пропущено: " + (", ".join(r.skipped) if r.skipped else "-"))
    print("Ошибки:    " + (", ".join(r.failed) if r.failed else "-"))
    return 0 if not r.failed else 1


if __name__ == "__main__":
    sys.exit(main())
