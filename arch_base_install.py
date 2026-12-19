#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
arch_base_install.py — базовый установщик Arch Linux (v2.6)
Запуск: python arch_base_install.py   (из-под live-ISO Arch, от root)
Лог: /var/log/arch-install.log
"""

import os, sys, subprocess, shutil

C_RESET, C_BLUE, C_YEL, C_GRN, C_RED, C_GRY = ("\033[0m", "\033[1;34m",
    "\033[1;33m", "\033[1;32m", "\033[1;31m", "\033[90m")
LOG = "/var/log/arch-install.log"
LOGF = None

def log(msg):
    if LOGF: LOGF.write(msg + "\n"); LOGF.flush()
    print(msg)

def run(cmd, check=True):
    log("$ " + cmd)
    r = subprocess.run(cmd, shell=True, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.stdout: log(r.stdout)
    if check and r.returncode != 0:
        log(C_RED + "[!!] команда не удалась: " + cmd + C_RESET); sys.exit(1)
    return r

def ok(msg):   log("  " + C_GRN + "[ OK ]" + C_RESET + " " + msg)
def info(msg): log("  " + C_YEL + "[ .. ]" + C_RESET + " " + msg)

def ask(question, default=None):
    tail = " [" + default + "]" if default is not None else ""
    v = input(C_YEL + question + tail + ": " + C_RESET).strip()
    return v or default

PY_LOGO = r"""
            __
   ______  / /_  ____ _
  / ____/ / __ \/ __ `/    QTILE ARCH INSTALLER
 / /___  / / / / /_/ /     v2.6
 \____/ /_/ /_/\__,_/
"""
def print_banner():
    print(C_BLUE + PY_LOGO + C_RESET)
    line = "  " + "█" * 20
    print(C_YEL + line + C_RESET)
    print(C_YEL + "  " + "QTILE".center(20) + C_RESET)
    print(C_YEL + line + C_RESET)
    print(C_GRY + "  Базовая установка Arch Linux — лог в " + LOG + C_RESET + "\n")

def step(n, title):
    log("\n" + C_BLUE + "=== Шаг %d/11: %s ===" % (n, title) + C_RESET)

def s1_deps():
    step(1, "Зависимости")
    info("pacman -Sy, reflector, git, base-devel")
    run("pacman -Sy --noconfirm --needed reflector git base-devel")
    ok("зависимости установлены")

def s2_network():
    step(2, "Сеть")
    r = run("ping -c 2 -W 3 archlinux.org", check=False)
    if r.returncode == 0:
        ok("сеть доступна"); return
    info("сети нет — пробую iwd (Wi-Fi)")
    if ask("Подключить Wi-Fi через iwctl?", "n").lower().startswith("y"):
        run("rfkill unblock all", check=False)
        iface = ask("Имя интерфейса (wlan0/wlp2s0)", "wlan0")
        net = ask("Имя сети для " + iface)
        run("iwctl station %s scan" % iface, check=False)
        run("iwctl station %s connect %s" % (iface, net), check=False)
        r = run("ping -c 2 -W 3 archlinux.org", check=False)
        if r.returncode == 0:
            ok("сеть подключена"); return
    log(C_RED + "[!!] без сети продолжать нельзя" + C_RESET); sys.exit(1)

def s3_mirrors():
    step(3, "Быстрые зеркала России (reflector)")
    info("обновление mirrorlist…")
    run("reflector --country Russia --latest 10 --sort rate "
        "--save /etc/pacman.d/mirrorlist --protocol https")
    ok("mirrorlist обновлён")

def s4_disk():
    step(4, "Разметка диска (GPT)")
    run("lsblk -d -n -o NAME,SIZE,MODEL,TRAN", check=False)
    while True:
        dev = ask("Диск для установки (/dev/sda, /dev/nvme0n1)")
        if os.path.exists(dev): break
        info("такого устройства нет, попробуй ещё раз")
    if ask("СТЁРЕТЬ %s целиком? Это необратимо" % dev, "n").lower() != "y":
        sys.exit(1)
    run("wipefs -af " + dev)
    run("parted -s " + dev + " mklabel gpt")
    if "/nvme" in dev:
        p1, p2 = dev + "p1", dev + "p2"
    else:
        p1, p2 = dev + "1", dev + "2"
    run("parted -s %s mkpart ESP fat32 1MiB 513MiB set 1 esp on "
        "mkpart primary ext4 513MiB 100%%" % dev)
    run("mkfs.fat -F32 " + p1)
    run("mkfs.ext4 -F " + p2)
    run("mount " + p2 + " /mnt")
    os.makedirs("/mnt/boot", exist_ok=True)
    run("mount " + p1 + " /mnt/boot")
    ok("диск размечен и смонтирован")
    return p1

def s5_pacstrap():
    step(5, "pacstrap — база и драйверы")
    r = run("lspci -nn | grep -iE 'vga|3d'", check=False)
    g = (r.stdout or "").lower()
    if "10de" in g or "nvidia" in g:
        gpu = ("nvidia nvidia-utils mesa "
               "vulkan-icd-loader lib32-vulkan-icd-loader")
        ok("видеокарта NVIDIA — драйвер nvidia")
    elif "1002" in g or "amd" in g or "ati" in g or "radeon" in g:
        gpu = ("vulkan-radeon vulkan-icd-loader lib32-vulkan-icd-loader "
               "mesa libva-mesa-driver")
        ok("видеокарта AMD — драйвер vulkan-radeon")
    elif "8086" in g or "intel" in g:
        gpu = ("intel-media-driver vulkan-intel vulkan-icd-loader "
               "mesa libva-intel-driver")
        ok("видеокарта Intel — драйвер vulkan-intel")
    else:
        gpu = "vulkan-icd-loader mesa"
        info("видеокарту не определил — ставлю базовый mesa + vulkan-icd-loader")
    cpu = run("grep -m1 vendor_id /proc/cpuinfo", check=False)
    cvendor = (cpu.stdout or "").lower()
    if "intel" in cvendor:
        ucode = "intel-ucode"
    elif "amd" in cvendor:
        ucode = "amd-ucode"
    else:
        ucode = "intel-ucode amd-ucode"
    pkgs = ("base linux linux-firmware base-devel sudo nano vim "
            "networkmanager inetutils dosfstools " + ucode + " "
            + gpu + " grub efibootmgr os-prober zram-generator")
    run("pacstrap -K /mnt " + pkgs)
    run("genfstab -U /mnt >> /mnt/etc/fstab")
    ok("база установлена, fstab записан")

def s6_locale():
    step(6, "Локаль, hostname, таймзона и клавиатура")
    run("arch-chroot /mnt /bin/bash -c \"echo 'ru_RU.UTF-8 UTF-8' > "
        "/etc/locale.gen && echo 'en_US.UTF-8 UTF-8' >> /etc/locale.gen "
        "&& locale-gen && echo 'LANG=ru_RU.UTF-8' > /etc/locale.conf && "
        "echo 'KEYMAP=ru' > /etc/vconsole.conf\"")
    hn = ask("Имя компьютера (hostname)", "arch")
    run("arch-chroot /mnt /bin/bash -c \"echo '%s' > /etc/hostname\"" % hn)
    tz = ask("Таймзона", "Europe/Moscow")
    run("arch-chroot /mnt ln -sf /usr/share/zoneinfo/%s /etc/localtime" % tz)
    run("arch-chroot /mnt /bin/bash -c \"echo '%s' > /etc/timezone\"" % tz)
    os.makedirs("/mnt/etc/X11/xorg.conf.d", exist_ok=True)
    with open("/mnt/etc/X11/xorg.conf.d/00-keyboard.conf", "w") as f:
        f.write(
            "Section \"InputClass\"\n"
            "    Identifier \"system-keyboard\"\n"
            "    MatchIsKeyboard \"on\"\n"
            "    Option \"XkbLayout\" \"us,ru\"\n"
            "    Option \"XkbOptions\" \"grp:alt_shift_toggle\"\n"
            "EndSection\n")
    ok("локаль и переключение Alt+Shift настроены")

def s7_utils():
    step(7, "17 утилит + xfce4-terminal + JetBrains Mono")
    utils = ("git vim nano htop neofetch wget curl unzip zip p7zip "
             "rsync man-db man-pages bash-completion openssh tmux "
             "python python-pip")
    run("arch-chroot /mnt /bin/bash -c \"pacman -Sy --noconfirm --needed "
        "xfce4-terminal ttf-jetbrains-mono " + utils + "\"")
    ok("утилиты и терминал установлены")

def s8_grub(esp):
    step(8, "GRUB (UEFI + Legacy)")
    if os.path.isdir("/sys/firmware/efi/efivars"):
        run("arch-chroot /mnt grub-install --target=x86_64-efi "
            "--efi-directory=/boot --bootloader-id=ARCH")
        ok("GRUB: UEFI")
    else:
        base = esp
        while base and base[-1] in "0123456789p":
            base = base[:-1]
        run("arch-chroot /mnt grub-install --target=i386-pc " + base)
        ok("GRUB: Legacy BIOS")
    run("arch-chroot /mnt grub-mkconfig -o /boot/grub/grub.cfg")

def s9_yay():
    step(9, "yay из AUR + пользователь и пароли")
    run("arch-chroot /mnt /bin/bash -c \"useradd -m -G wheel -s /bin/bash "
        "build && echo 'build ALL=(ALL) NOPASSWD: ALL' > "
        "/etc/sudoers.d/build && su - build -c 'git clone "
        "https://aur.archlinux.org/yay.git && cd yay && "
        "makepkg -si --noconfirm' && userdel -r build && "
        "rm -f /etc/sudoers.d/build\"")
    ok("yay собран")
    while True:
        user = ask("Имя пользователя (латиница и цифры)")
        if user and user.isalnum():
            break
        info("имя из латинских букв и цифр")
    run("arch-chroot /mnt /bin/bash -c \"useradd -m -G wheel -s /bin/bash %s\"" % user)
    pw = ask("Пароль для %s" % user)
    run("arch-chroot /mnt /bin/bash -c \"echo '%s:%s' | chpasswd\"" % (user, pw))
    rpw = ask("Пароль для root")
    run("arch-chroot /mnt /bin/bash -c \"echo 'root:%s' | chpasswd\"" % rpw)
    with open("/mnt/etc/sudoers.d/wheel", "w") as f:
        f.write("%wheel ALL=(ALL:ALL) ALL\n")
    os.chmod("/mnt/etc/sudoers.d/wheel", 0o440)
    ok("пользователь %s создан, пароли заданы, sudo для wheel включён" % user)

def s10_zram():
    step(10, "zram-подкачка")
    os.makedirs("/mnt/etc/systemd", exist_ok=True)
    with open("/mnt/etc/systemd/zram-generator.conf", "w") as f:
        f.write("[zram0]\nzram-size = ram / 2\n")
    run("arch-chroot /mnt systemctl enable NetworkManager systemd-resolved",
        check=False)
    ok("zram настроен (половина RAM)")

def s11_done():
    step(11, "Готово")
    run("umount -R /mnt", check=False)
    log(C_GRN + "\n  Установка завершена. Лог: " + LOG + C_RESET)
    log(C_YEL + "  Перезагрузись в систему и запусти setup_qtile.py" + C_RESET)

def main():
    if os.geteuid() != 0:
        print(C_RED + "запусти от root (sudo python arch_base_install.py)" + C_RESET)
        sys.exit(1)
    print_banner()
    global LOGF
    LOGF = open(LOG, "a", encoding="utf-8")
    try:
        s1_deps(); s2_network(); s3_mirrors()
        esp = s4_disk(); s5_pacstrap(); s6_locale()
        s7_utils(); s8_grub(esp); s9_yay(); s10_zram(); s11_done()
    finally:
        LOGF.close()

if __name__ == "__main__":
    main()
