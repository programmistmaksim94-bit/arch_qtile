#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
arch-install v3.0 — guided-установщик Arch Linux.
Этапы как в официальном archinstall: настройки → сводка → установка.
UEFI · GPT · grub/systemd-boot · iwd (wifi + ethernet, DHCP) · ядро 7.3+

Запуск из live ISO:  sudo python arch_install.py
ВНИМАНИЕ: выбранный диск будет полностью очищен!
"""

from __future__ import annotations

import getpass
import itertools
import os
import shlex
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field, fields
from pathlib import Path

# ══════════════════════ КОНФИГ ══════════════════════
MNT       = Path("/mnt")
ZONEINFO  = Path("/usr/share/zoneinfo")
BG        = "40"                      # чёрный фон для всех панелей
BASE      = ["base", "base-devel", "sudo", "iwd", "git", "curl",
             "zsh", "reflector"]
AUDIO     = {"pipewire": ["pipewire", "pipewire-pulse", "wireplumber"],
             "нет": []}
PROFILE   = {
    "i3": (["i3-wm", "i3status", "i3lock", "dmenu", "xorg-server",
            "xorg-xinit", "ly", "kitty", "starship"],
           "i3 · ly · kitty · starship"),
    "консоль": ([], "минимальный (только консоль)"),
}
KERNELS   = ["linux", "linux-lts", "linux-zen"]
REPOS     = ("multilib", "testing")
TOTAL_STEPS = 8


@dataclass
class Config:
    keymap: str = "ru"
    locale: str = "ru_RU.UTF-8"
    mirror: str = "Россия"
    disk: str | None = None
    fs: str = "ext4"
    bootloader: str = "grub"
    swap: str | None = "4G"
    hostname: str = "arch"
    root_pw: str | None = None
    user: str | None = None
    user_pw: str | None = None
    user_sudo: bool = True
    profile: str = "i3"
    audio: str = "pipewire"
    kernels: list[str] = field(default_factory=lambda: ["linux"])
    extra: list[str] = field(default_factory=list)
    timezone: str = "Europe/Moscow"
    ntp: bool = True
    repos: list[str] = field(default_factory=list)

    def summary(self) -> str:
        """Сводка для итоговой рамки и меню."""
        return "\n".join([
            f"хост           {self.hostname}",
            f"пользователь   {self.user or '— (только root)'}"
            + (" · zsh · sudo" if self.user else ""),
            f"диск           {self.disk} · {self.fs}"
            + (f" · swap {self.swap}" if self.swap else ""),
            f"загрузчик      {self.bootloader} (UEFI)",
            f"профиль        {PROFILE[self.profile][1]}",
            f"звук           {'нет' if self.audio == 'нет' else self.audio}",
            f"ядра           {', '.join(self.kernels)}",
            f"доп. пакеты    {', '.join(self.extra) or '—'}",
            f"локаль         {self.locale} · раскладка {self.keymap}",
            f"часовой пояс   {self.timezone} · NTP {'вкл' if self.ntp else 'выкл'}",
            f"зеркала        {self.mirror}"
            + (f" · {', '.join(self.repos)}" if self.repos else ""),
            "сеть           iwd · wifi + ethernet, DHCP",
            "DNS            systemd-resolved",
        ])

    def packages(self) -> list[str]:
        out = BASE + self.kernels + ["linux-firmware"]
        out += PROFILE[self.profile][0] + AUDIO[self.audio] + self.extra
        return out


_TTY = sys.stdout.isatty()


# ──────────────────────── раскраска ────────────────────────
def c(code: str, s: str) -> str:
    return f"\033[{code};{BG}m{s}\033[0m" if _TTY else str(s)

def b(s):    return c("1", s)
def d(s):    return c("2;37", s)
def red(s):  return c("1;31", s)
def grn(s):  return c("1;32", s)
def yel(s):  return c("1;33", s)
def cyan(s): return c("1;36", s)
def purp(s): return c("1;35", s)


def die(msg: str):
    sys.exit(red(f"\n✘ {msg}"))


def write(path: Path, text: str, mode: int | None = None):
    """Записать файл (создав каталоги) — единственная точка записи на диске."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if mode is not None:
        path.chmod(mode)


def print_banner():
    art = ["        _____",
           "       /     \\      ",
           "      |  o o  |     ",
           "       \\  ^  /      ",
           "      /|||||\\",
           "     ~~~~~~~~~"]
    titles = [b("arch-install v3.0"),
              "guided-установка Arch Linux · ядро 7.3",
              "UEFI · GPT · grub/systemd-boot · iwd"]
    for i, ln in enumerate(art):
        tail = f"{titles[i - 1]}" if 1 <= i <= 3 else ""
        print((grn if i not in (1, 2, 3) else cyan)(ln + tail))


# ──────────────────────── команды ────────────────────────
class Spinner:
    def __init__(self, text: str):
        self.text, self.t0 = text, time.monotonic()
        self._stop = threading.Event()
        self._th: threading.Thread | None = None

    def __enter__(self):
        if _TTY:
            self._th = threading.Thread(target=self._spin, daemon=True)
            self._th.start()
        return self

    def _spin(self):
        for fr in itertools.cycle("-\\|/"):
            if self._stop.is_set():
                return
            print(f"\r{cyan(fr)} {self.text}"
                  f"{d(f' · {time.monotonic() - self.t0:.1f} с')}   ",
                  end="", flush=True)
            time.sleep(0.1)

    def __exit__(self, *exc):
        if self._th:
            self._stop.set()
            self._th.join()
            print("\r" + " " * 110 + "\r", end="")
        return False


def run(cmd, *, check=True, stdin=None, chroot=False):
    cmd = [str(x) for x in cmd]
    if chroot:
        cmd = ["arch-chroot", str(MNT)] + cmd
    shown = " ".join(shlex.quote(x) for x in cmd)
    t0 = time.monotonic()
    if _TTY:
        with Spinner(d(f"$ {shown}")):
            proc = subprocess.run(cmd, input=stdin, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    else:
        proc = subprocess.run(cmd, input=stdin, text=True)
    dt = time.monotonic() - t0

    if proc.returncode == 0:
        print(grn("✔ ") + shown + (d(f" · {dt:.1f} с") if _TTY else ""))
        return proc

    if _TTY:
        for ln in (proc.stderr or "").strip().splitlines()[-5:]:
            print("  " + red("│ " + ln))
    if check:
        die(f"команда завершилась с кодом {proc.returncode}: {shown}")
    print(yel(f"⚠ {shown} — ошибка {proc.returncode}, продолжаем"))
    return proc


def chroot(cmd, **kw):
    return run(cmd, chroot=True, **kw)


class step:
    n = 0

    def __init__(self, title: str):
        step.n += 1
        self.title, self.t0 = title, time.monotonic()

    def __enter__(self):
        line = f"[{step.n}/{TOTAL_STEPS}] {self.title}"
        print(f"\n{cyan('╭─')} {b(line)} {cyan('─' * (60 - len(line)))}")

    def __exit__(self, exc_type, *rest):
        if exc_type:
            print(f"{cyan('╰─')} {red('прервано ошибкой')}")
            return False
        print(f"{cyan('╰─')} {d(f'готово за {time.monotonic() - self.t0:.1f} с')}")
        return False


def approve(what: str, *, skippable: bool = False) -> bool:
    print(yel(f"\n⚠ запрошено разрешение: {what}"))
    while (ans := input(b("  разрешить? [д/н]: ")).strip().lower()) not in (
            "д", "да", "y", "н", "нет", "n"):
        pass
    if ans in ("д", "да", "y"):
        print(grn("  ✔ разрешение получено"))
        return True
    if skippable:
        print(yel("  ⚠ этап пропущен по вашему решению"))
        return False
    die("этап отклонён — продолжение невозможно")


# ──────────────────────── система ────────────────────────
def check_env():
    if os.geteuid() != 0:
        die("запускайте от root из live ISO")
    if not Path("/sys/firmware/efi").exists():
        die("система загружена не в UEFI-режиме")
    if not Path("/etc/pacman.conf").exists():
        die("запускать нужно из live-окружения Arch")
    print(grn("✔ окружение проверено: root · UEFI · live ISO"))


def microcode() -> list[str]:
    cpu = Path("/proc/cpuinfo").read_text().lower()
    return ["intel-ucode"] if "intel" in cpu else \
           ["amd-ucode"] if "amd" in cpu else []


def part(disk: str, n: int) -> str:
    name = disk.rstrip("/").split("/")[-1]
    return f"{disk}p{n}" if name[-1].isdigit() else f"{disk}{n}"


def root_part(cfg: Config) -> str:
    return part(cfg.disk, 3 if cfg.swap else 2)


# ──────────────────────── меню ────────────────────────
def ask(prompt: str, default: str = "") -> str:
    return (s := input(prompt).strip()) or default


def pick(title: str, options: list[str], default: int = 0) -> str:
    print(f"  {title}:")
    for i, o in enumerate(options, 1):
        print(f"    {i}) {o}")
    ch = input(f"  выбор [1-{len(options)}, Enter — по умолчанию]: ").strip()
    return options[int(ch) - 1] if ch.isdigit() and 1 <= int(ch) <= len(options) \
        else options[default]


def ask_password(label: str) -> str:
    while True:
        pw = getpass.getpass(f"{label}: ")
        if len(pw) < 4:
            print(red("  ✘ пароль слишком короткий"))
            continue
        if pw == getpass.getpass("повторите: "):
            return pw
        print(red("  ✘ пароли не совпадают"))


def choose_disk() -> str:
    out = subprocess.run(["lsblk", "-dn", "-o", "NAME,SIZE,MODEL,TYPE"],
                         capture_output=True, text=True).stdout
    disks = [l.strip() for l in out.splitlines() if l.strip().split()[-1] == "disk"]
    if not disks:
        die("диски не найдены")
    print("\nДоступные диски:")
    for i, dsk in enumerate(disks, 1):
        print(f"  {i}) " + cyan(dsk))
    while True:
        ch = input(f"Выберите диск [1-{len(disks)}]: ").strip()
        if ch.isdigit() and 1 <= int(ch) <= len(disks):
            return "/dev/" + disks[int(ch) - 1].split()[0]


def plan(cfg: Config) -> list[str]:
    rows = [f"{part(cfg.disk, 1):13} EFI     512 MiB    fat32   → /boot"]
    if cfg.swap:
        rows.append(f"{part(cfg.disk, 2):13} SWAP   {cfg.swap:>7}    swap")
    rows.append(f"{root_part(cfg):13} ROOT    остальное  {cfg.fs:<6}→ /")
    return rows


def plan_box(cfg: Config) -> str:
    w = max(map(len, plan(cfg))) + 5
    body = [purp("╭─ план разметки " + "─" * (w - 18) + "╮")]
    body += [purp("│  " + r.ljust(w - 4) + "  │") for r in plan(cfg)]
    body.append(purp("╰" + "─" * w + "╯"))
    return "\n".join(body)


# ──────────────────────── сеттеры меню ────────────────────────
def s_locale(k: Config):
    k.keymap = ask("раскладка клавиатуры [ru]: ", "ru")
    k.locale = ask("локаль [ru_RU.UTF-8]: ", "ru_RU.UTF-8")

def s_mirror(k: Config):
    k.mirror = ask("страна зеркал [Россия]: ", "Россия")

def s_disk(k: Config):
    k.disk = choose_disk()
    k.fs = pick("файловая система корня", ["ext4", "btrfs"])

def s_bootloader(k: Config):
    k.bootloader = pick("загрузчик", ["grub", "systemd-boot"])

def s_swap(k: Config):
    s = ask("размер swap [4G] (нет — без swap): ")
    k.swap = None if s.lower() in ("нет", "no", "n") else (s or "4G")

def s_hostname(k: Config):
    k.hostname = ask(f"имя хоста [{k.hostname}]: ", k.hostname)

def s_root_pw(k: Config):
    k.root_pw = ask_password("пароль root")

def s_user(k: Config):
    name = input("имя пользователя (Enter — без пользователя): ").strip()
    if not name:
        k.user = None
        return
    if not name.islower() or not name.isidentifier():
        die("недопустимое имя (латиница, строчные, начинается с буквы)")
    k.user, k.user_pw = name, ask_password("пароль пользователя")
    yn = input("сделать суперпользователем (sudo)? [д/н]: ").strip().lower()
    k.user_sudo = yn not in ("н", "нет", "n")

def s_profile(k: Config):
    k.profile = pick("профиль", list(PROFILE))

def s_audio(k: Config):
    k.audio = pick("звуковой сервер", list(AUDIO))

def s_kernels(k: Config):
    print(f"  доступно: {', '.join(KERNELS)} (через пробел)")
    s = ask("ядра [linux]: ", "linux")
    k.kernels = [x for x in s.split() if x in KERNELS] or ["linux"]

def s_extra(k: Config):
    k.extra = input("доп. пакеты через пробел (Enter — нет): ").split()

def s_timezone(k: Config):
    tz = ask(f"часовой пояс [{k.timezone}]: ", k.timezone)
    if not (ZONEINFO / tz).exists():
        die(f"часовой пояс {tz} не найден")
    k.timezone = tz

def s_ntp(k: Config):
    yn = input("включить синхронизацию времени (NTP)? [д/н]: ").strip().lower()
    k.ntp = yn not in ("н", "нет", "n")

def s_repos(k: Config):
    r = input("доп. репозитории: multilib, testing (Enter — нет): ").lower()
    k.repos = [x for x in r.split() if x in REPOS]


MENU: list[tuple[str, str, object]] = [
    ("locale",     "Локализация и раскладка",  s_locale),
    ("mirror",     "Зеркала",                  s_mirror),
    ("disk",       "Диск и разметка",          s_disk),
    ("bootloader", "Загрузчик",                s_bootloader),
    ("swap",       "Swap",                     s_swap),
    ("hostname",   "Имя хоста",                s_hostname),
    ("root_pw",    "Пароль root",              s_root_pw),
    ("user",       "Пользователь",             s_user),
    ("profile",    "Профиль",                  s_profile),
    ("audio",      "Звуковой сервер",          s_audio),
    ("kernels",    "Ядра",                     s_kernels),
    ("extra",      "Доп. пакеты",              s_extra),
    ("timezone",   "Часовой пояс",             s_timezone),
    ("ntp",        "Синхронизация времени",    s_ntp),
    ("repos",      "Доп. репозитории",         s_repos),
]


def menu_value(cfg: Config, key: str) -> tuple[str, object]:
    v = {f.name: getattr(cfg, f.name) for f in fields(Config)}
    ok, no = grn, yel
    if key == "locale":
        return f"{v['locale']} · {v['keymap']}", ok
    if key == "disk":
        return (f"{v['disk']} · {v['fs']}" if v["disk"] else "не выбран"), \
               ok if v["disk"] else no
    if key == "swap":
        return v["swap"] or "нет", ok
    if key == "root_pw":
        return ("задан" if v["root_pw"] else "не задан"), ok if v["root_pw"] else no
    if key == "user":
        if not v["user"]:
            return "— (только root)", d
        return f"{v['user']} · sudo: {'да' if v['user_sudo'] else 'нет'}", ok
    if key == "profile":
        return PROFILE[v["profile"]][1], ok
    if key == "audio":
        return v["audio"], ok
    if key == "kernels":
        return ", ".join(v["kernels"]), ok
    if key == "extra":
        return (", ".join(v["extra"]) or "—"), ok if v["extra"] else d
    if key == "ntp":
        return ("вкл (NTP)" if v["ntp"] else "выкл"), ok
    if key == "repos":
        return (", ".join(v["repos"]) or "—"), ok if v["repos"] else d
    return v[key], ok


def config_menu() -> Config:
    cfg = Config()
    while True:
        rows = [[("  настройки установки", b)], [(" ", str)]]
        for i, (_, title, _) in enumerate(MENU, 1):
            val, col = menu_value(cfg, MENU[i - 1][0])
            rows.append([("  ", str), (f"{i:>2}  ", b),
                         (title.ljust(24), str), (val, col)])
        rows += [
            [(" ", str)],
            [("  ", str), ("—   ", b), ("Сеть (зафиксирована)".ljust(24), str),
             ("iwd · wifi + ethernet, DHCP", cyan)],
            [(" ", str)],
            [("  ", str), ("и   ", b), ("установить".ljust(24), str),
             ("→ начать установку", grn)],
            [("  ", str), ("в   ", b), ("выйти".ljust(24), str), ("→ отменить", d)],
        ]
        w = max(sum(len(t) for t, _ in r) for r in rows) + 4
        print(purp("╭" + "─" * w + "╮"))
        for r in rows:
            pad = w - 2 - sum(len(t) for t, _ in r)
            print(purp("│ ") + "".join(col(t) for t, col in r) + " " * pad + purp(" │"))
        print(purp("╰" + "─" * w + "╯"))

        ch = input(b("\nвыбор: ")).strip().lower()
        if ch in ("в", "q", "quit", "exit"):
            die("отменено пользователем")
        if ch in ("и", "i", "install", ""):
            missing = []
            if not cfg.disk:
                missing.append("диск")
            if not cfg.root_pw:
                missing.append("пароль root")
            if missing:
                print(red(f"  ⚠ не задано: {', '.join(missing)}"))
                continue
            return cfg
        if ch.isdigit() and 1 <= int(ch) <= len(MENU):
            MENU[int(ch) - 1][2](cfg)


# ──────────────────────── этапы установки ────────────────────────
def exec_partition(cfg: Config) -> dict:
    if not approve(f"разметка диска {cfg.disk}: стирание всех данных и создание GPT"):
        die("без разметки установка невозможна")
    lines = ["label: gpt", 'name="EFI", size=512M, type=U']
    if cfg.swap:
        lines.append(f'name="SWAP", size={cfg.swap}, type=S')
    lines.append('name="ROOT", size=0, type=L')

    with step("Разметка диска"):
        run(["wipefs", "-af", cfg.disk])
        run(["sfdisk", cfg.disk], stdin="\n".join(lines) + "\n")

    parts = {"efi": part(cfg.disk, 1)}
    if cfg.swap:
        parts["swap"], parts["root"] = part(cfg.disk, 2), part(cfg.disk, 3)
    else:
        parts["root"] = part(cfg.disk, 2)

    if not approve(f"создание файловых систем на {cfg.disk} "
                   f"(EFI, swap, корень {cfg.fs})"):
        die("без файловых систем установка невозможна")
    with step("Файловые системы"):
        run(["mkfs.fat", "-F32", parts["efi"]])
        if cfg.swap:
            run(["mkswap", parts["swap"]])
        run(["mkfs.btrfs", "-f", parts["root"]] if cfg.fs == "btrfs"
            else ["mkfs.ext4", "-F", parts["root"]])
    return parts


def exec_mount(cfg: Config, parts: dict):
    if not approve(f"монтирование корня в {MNT} и EFI в /mnt/boot"):
        die("без монтирования установка невозможна")
    with step("Монтирование"):
        run(["mount", parts["root"], MNT])
        (MNT / "boot").mkdir(exist_ok=True)
        run(["mount", parts["efi"], MNT / "boot"])
        if cfg.swap:
            run(["swapon", parts["swap"]])


def exec_pacstrap(cfg: Config):
    pkgs = cfg.packages()
    if not approve(f"pacstrap: установка {len(pkgs) + 1} пакетов в {MNT}"):
        die("без pacstrap установка невозможна")
    with step(f"Pacstrap · {len(pkgs)} пакетов"):
        run(["pacstrap", "-K", str(MNT), *pkgs, *microcode()])


def exec_fstab():
    if not approve("запись /etc/fstab (генерация по смонтированным ФС)"):
        die("без fstab система не загрузится")
    with step("fstab"):
        fstab = subprocess.run(["genfstab", "-U", str(MNT)],
                               capture_output=True, text=True).stdout
        if not fstab.strip():
            die("genfstab вернул пустой файл")
        write(MNT / "etc/fstab", fstab)
        print(grn("✔ /etc/fstab записан (включая swap)"))


def exec_configure(cfg: Config):
    if not approve(f"настройка системы: локаль {cfg.locale}, часовой пояс "
                   f"{cfg.timezone}, имя хоста, пароль root, сеть iwd"):
        die("без базовой настройки система будет непригодна")
    with step("Настройка системы"):
        chroot(["ln", "-sf", f"/usr/share/zoneinfo/{cfg.timezone}", "/etc/localtime"])
        chroot(["hwclock", "--systohc"])
        with open(MNT / "etc/locale.gen", "a") as f:
            f.write(f"{cfg.locale} UTF-8\nen_US.UTF-8 UTF-8\n")
        chroot(["locale-gen"])
        write(MNT / "etc/locale.conf", f"LANG={cfg.locale}\n")
        write(MNT / "etc/vconsole.conf", f"KEYMAP={cfg.keymap}\n")
        write(MNT / "etc/hostname", cfg.hostname + "\n")
        write(MNT / "etc/hosts",
              "127.0.0.1  localhost\n::1  localhost\n"
              f"127.0.1.1  {cfg.hostname}.localdomain  {cfg.hostname}\n")
        chroot(["chpasswd"], stdin=f"root:{cfg.root_pw}\n")

        # вся сеть — iwd: wifi + ethernet, DHCP; DNS — systemd-resolved
        write(MNT / "etc/iwd/main.conf",
              "[General]\nEnableNetworkConfiguration=true\n"
              "[Network]\nEnableIPv6=true\n")
        chroot(["systemctl", "enable", "iwd.service", "systemd-resolved.service"])
        chroot(["ln", "-sf", "/run/systemd/resolve/stub-resolv.conf",
                "/etc/resolv.conf"], check=False)

        if cfg.mirror.lower() not in ("worldwide", "нет"):
            chroot(["reflector", "--country", cfg.mirror, "--protocol", "https",
                    "--sort", "rate", "--save", "/etc/pacman.d/mirrorlist"],
                   check=False)
        if "multilib" in cfg.repos:
            chroot(["sed", "-i", "/\\[multilib\\]/,/Include/ s/^#//g",
                    "/etc/pacman.conf"], check=False)
        if cfg.ntp:
            chroot(["systemctl", "enable", "systemd-timesyncd.service"])


def exec_user(cfg: Config) -> str | None:
    if not cfg.user:
        return None
    if not approve(f"создание пользователя {cfg.user}"
                   + (" с sudo" if cfg.user_sudo else " без sudo"),
                   skippable=True):
        return None
    with step("Пользователь и sudo"):
        chroot(["useradd", "-m", "-G", "wheel" if cfg.user_sudo else "users",
                "-s", "/usr/bin/zsh", cfg.user])
        chroot(["chpasswd"], stdin=f"{cfg.user}:{cfg.user_pw}\n")
        if cfg.user_sudo:
            write(MNT / "etc/sudoers.d/10-wheel",
                  "%wheel ALL=(ALL:ALL) ALL\n", mode=0o440)
    return cfg.user


def exec_bootloader(cfg: Config, parts: dict):
    if not approve(f"установка загрузчика {cfg.bootloader} в EFI-раздел"):
        die("без загрузчика система не загрузится")
    with step(f"Загрузчик {cfg.bootloader}"):
        if cfg.bootloader == "grub":
            chroot(["grub-install", "--target=x86_64-efi",
                    "--efi-directory=/boot", "--bootloader-id=ARCH"])
            chroot(["grub-mkconfig", "-o", "/boot/grub/grub.cfg"])
        else:
            chroot(["bootctl", "install", "--esp-path=/boot"])
            puuid = subprocess.run(["blkid", "-s", "PARTUUID", "-o", "value",
                                    parts["root"]], capture_output=True,
                                   text=True).stdout.strip()
            k = cfg.kernels[0]
            entry = ["title   Arch Linux", f"linux   /vmlinuz-{k}"]
            entry += [f"initrd  /{u}.img" for u in microcode()]
            entry += [f"initrd  /initramfs-{k}.img",
                      f"options root=PARTUUID={puuid} rw"]
            write(MNT / "boot/loader/entries/arch.conf", "\n".join(entry) + "\n")
            write(MNT / "boot/loader/loader.conf", "default arch\ntimeout 3\n")
            print(grn(f"✔ запись arch.conf для ядра {k}"))


# ──────────────────────── main ────────────────────────
def main():
    t0 = time.monotonic()
    print_banner()
    check_env()
    run(["timedatectl", "set-ntp", "true"], check=False)
    print(grn("✔ время синхронизировано"))

    cfg = config_menu()
    print()
    print(plan_box(cfg))
    print(red(f"\n⚠ диск {cfg.disk} будет полностью стёрт!"))
    print(yel("⚠ каждый этап будет спрашивать ваше разрешение"))

    parts = exec_partition(cfg)
    exec_mount(cfg, parts)
    exec_pacstrap(cfg)
    exec_fstab()
    exec_configure(cfg)
    user = exec_user(cfg)
    exec_bootloader(cfg, parts)

    if not approve("финал: размонтирование и перезагрузка"):
        print(d("  остаёмся в live-окружении; размонтирую"))
        run(["umount", "-R", str(MNT)])
        return

    run(["umount", "-R", str(MNT)])
    dt = time.monotonic() - t0
    print()
    print(purp("╭─ итог " + "─" * 57 + "╮"))
    for row in cfg.summary().splitlines():
        print(purp("│  " + row.ljust(55) + "│"))
    print(purp("╰" + "─" * 64 + "╯"))
    print()
    print(grn(b(f"✔ установка завершена за {int(dt // 60)}:{int(dt % 60):02d}")))
    print(yel(b("→ перезагрузка: sudo reboot")))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nпрервано.")
    except subprocess.CalledProcessError as e:
        die(f"команда завершилась с кодом {e.returncode}")
