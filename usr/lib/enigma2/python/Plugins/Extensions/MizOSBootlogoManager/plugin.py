# -*- coding: utf-8 -*-
from __future__ import absolute_import, print_function

import os
import json
import glob
import shutil
import subprocess

try:
    from urllib.request import urlopen, Request
except ImportError:
    from urllib2 import urlopen, Request

from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.ActionMap import ActionMap
from Components.MenuList import MenuList
from Components.Label import Label
from enigma import eListboxPythonMultiContent, gFont, RT_HALIGN_LEFT, RT_VALIGN_CENTER

PLUGIN_VERSION = "1.1.1"
GITHUB_USER = "mizouh1984"
GITHUB_REPO = "MizOS-Bootlogo-Manager"
VERSION_URL = "https://raw.githubusercontent.com/{}/{}/main/version.json".format(GITHUB_USER, GITHUB_REPO)

MVI_DIRS = [
    "/usr/share/mizos/bootlogos",
    "/usr/lib/enigma2/python/Plugins/Extensions/MizOSBootlogoManager/bootlogos",
    "/usr/share",
]

CUSTOM_SCAN_DIRS = [
    "/media/hdd/bootlogos",
    "/media/usb/bootlogos",
    "/media/mmc/bootlogos",
    "/media/hdd",
    "/media/usb",
    "/media/mmc",
    "/media/hdd/Pictures",
    "/media/usb/Pictures",
]

ACTIVE_BOOTLOGO = "/usr/share/bootlogo.mvi"
CONFIG_FILE = "/etc/enigma2/mizos_bootlogo.json"


def load_config():
    default = {"mode": "STATIC", "active": "01_minimal_obsidian.mvi"}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                default.update(data)
        except Exception:
            pass
    return default


def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


def get_mvi_files():
    items = []
    seen = set()
    for d in MVI_DIRS:
        if os.path.isdir(d):
            for path in sorted(glob.glob(os.path.join(d, "*.mvi"))):
                name = os.path.basename(path)
                if name in ("bootlogo.mvi", "backdrop.mvi", "bootlogo_wait.mvi", "bootlogo_wait.mvi") or name in seen:
                    continue
                seen.add(name)
                try:
                    size_kb = os.path.getsize(path) / 1024.0
                except Exception:
                    size_kb = 0.0
                items.append((name, path, size_kb))
    return items


def format_display_name(filename):
    base = os.path.splitext(filename)[0]
    parts = base.split("_")
    if len(parts) > 1 and parts[0].isdigit():
        base = " ".join(parts[1:])
    else:
        base = base.replace("_", " ").replace("-", " ")
    return base.title()


def scan_custom_images():
    found = []
    seen = set()
    exts = (".jpg", ".jpeg", ".png")

    for root in ("/media/hdd", "/media/usb"):
        target = os.path.join(root, "bootlogos")
        if os.path.ismount(root) and not os.path.exists(target):
            try:
                os.makedirs(target)
            except Exception:
                pass

    for d in CUSTOM_SCAN_DIRS:
        if not os.path.isdir(d):
            continue
        try:
            for entry in sorted(os.listdir(d)):
                if entry.lower().endswith(exts):
                    full = os.path.join(d, entry)
                    if os.path.isfile(full) and full not in seen:
                        seen.add(full)
                        size_kb = os.path.getsize(full) / 1024.0
                        found.append((entry, full, size_kb))
        except Exception:
            continue
    return found


def make_list_entry(text, is_active=False):
    res = [text]
    color = 0x00FFDF80 if is_active else 0x00FFFFFF
    res.append((eListboxPythonMultiContent.TYPE_TEXT, 24, 0, 1480, 62, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER, text, color))
    return res


class BootlogoList(MenuList):
    def __init__(self, items):
        MenuList.__init__(self, items, enableWrapAround=True, content=eListboxPythonMultiContent)
        self.l.setFont(0, gFont("Regular", 32))
        self.l.setItemHeight(62)


class MizOSBootlogoManager(Screen):
    skin = """
    <screen name="MizOSBootlogoManager" position="center,center" size="1600,900" title="MizOS Bootlogo Manager" flags="wfNoBorder" backgroundColor="#0F1020">
        <eLabel position="0,0" size="1600,100" backgroundColor="#1B1D36" zPosition="1" />
        <eLabel position="40,22" size="58,56" backgroundColor="#2E325C" zPosition="2" />
        <eLabel text="M2" position="40,22" size="58,56" font="Regular;28" halign="center" valign="center" foregroundColor="#FFFFFF" backgroundColor="#2E325C" transparent="1" zPosition="3" />
        <eLabel text="MizOS Bootlogo Manager" position="118,22" size="900,56" font="Regular;40" valign="center" foregroundColor="#FFFFFF" transparent="1" zPosition="3" />

        <eLabel position="1240,24" size="320,52" backgroundColor="#6A1B9A" zPosition="2" />
        <widget name="btn_update" position="1240,24" size="320,52" font="Regular;24" halign="center" valign="center" foregroundColor="#FFFFFF" backgroundColor="#6A1B9A" transparent="1" zPosition="3" />

        <eLabel position="0,100" size="1600,58" backgroundColor="#16182C" zPosition="1" />
        <widget name="status" position="40,106" size="1520,46" font="Regular;26" valign="center" foregroundColor="#D6DBFF" transparent="1" zPosition="2" />
        <eLabel position="40,158" size="1520,2" backgroundColor="#3B4270" zPosition="2" />

        <widget name="list" position="40,180" size="1520,560" backgroundColor="#121426" foregroundColor="#FFFFFF" backgroundColorSelected="#2A3163" foregroundColorSelected="#FFE082" scrollbarMode="showOnDemand" transparent="0" zPosition="2" />

        <eLabel position="0,770" size="1600,130" backgroundColor="#14162A" zPosition="1" />
        <eLabel position="40,770" size="1520,2" backgroundColor="#3B4270" zPosition="2" />

        <eLabel position="40,802" size="355,68" backgroundColor="#C62828" zPosition="2" />
        <widget name="key_red" position="40,802" size="355,68" font="Regular;28" halign="center" valign="center" foregroundColor="#FFFFFF" backgroundColor="#C62828" transparent="1" zPosition="3" />

        <eLabel position="428,802" size="355,68" backgroundColor="#2E7D32" zPosition="2" />
        <widget name="key_green" position="428,802" size="355,68" font="Regular;28" halign="center" valign="center" foregroundColor="#FFFFFF" backgroundColor="#2E7D32" transparent="1" zPosition="3" />

        <eLabel position="816,802" size="355,68" backgroundColor="#F9A825" zPosition="2" />
        <widget name="key_yellow" position="816,802" size="355,68" font="Regular;28" halign="center" valign="center" foregroundColor="#000000" backgroundColor="#F9A825" transparent="1" zPosition="3" />

        <eLabel position="1205,802" size="355,68" backgroundColor="#1565C0" zPosition="2" />
        <widget name="key_blue" position="1205,802" size="355,68" font="Regular;28" halign="center" valign="center" foregroundColor="#FFFFFF" backgroundColor="#1565C0" transparent="1" zPosition="3" />
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self.cfg = load_config()
        self.view_mode = "MVI"
        self.entries = []

        self["status"] = Label("")
        self["btn_update"] = Label("INFO : Auto Update")
        self["key_red"] = Label("إغلاق / Close")
        self["key_green"] = Label("تطبيق / Apply")
        self["key_yellow"] = Label("وضع التبديل / Rotating")
        self["key_blue"] = Label("صور USB/HDD")
        self["list"] = BootlogoList([])

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "EPGSelectActions", "MenuActions"],
            {
                "cancel": self.on_red,
                "red": self.on_red,
                "green": self.on_green,
                "ok": self.on_green,
                "yellow": self.on_yellow,
                "blue": self.on_blue,
                "info": self.check_update,
                "menu": self.check_update,
            },
            -1,
        )

        self.onLayoutFinish.append(self.load_mvi_list)

    def update_status(self):
        if self.view_mode == "MVI":
            txt = "v{}  |  Mode: {}  |  Active: {}  |  GitHub: {}/{}".format(
                PLUGIN_VERSION, self.cfg.get("mode", "STATIC"), self.cfg.get("active", "-"), GITHUB_USER, GITHUB_REPO
            )
            self["key_red"].setText("إغلاق / Close")
            self["key_blue"].setText("صور USB/HDD")
        else:
            txt = "v{}  |  Custom Images (USB/HDD/MMC)  |  Place JPG/PNG in /media/hdd/bootlogos/".format(PLUGIN_VERSION)
            self["key_red"].setText("رجوع / Back")
            self["key_blue"].setText("إعادة الفحص / Rescan")
        self["status"].setText(txt)

    def load_mvi_list(self):
        self.view_mode = "MVI"
        self.entries = get_mvi_files()
        active_name = self.cfg.get("active", "")
        ui_list = []

        for name, path, size_kb in self.entries:
            is_act = (name == active_name)
            label = "{}  ({:.1f} KB){}".format(format_display_name(name), size_kb, "  [ACTIVE]" if is_act else "")
            ui_list.append(make_list_entry(label, is_act))

        if not ui_list:
            ui_list.append(make_list_entry("No built-in .mvi files found in /usr/share/mizos/bootlogos/"))

        self["list"].setList(ui_list)
        self.update_status()

    def load_custom_list(self):
        self.view_mode = "CUSTOM"
        self.entries = scan_custom_images()
        ui_list = []

        for name, path, size_kb in self.entries:
            folder = os.path.basename(os.path.dirname(path))
            label = "{}  ({:.1f} KB)  [{}]".format(name, size_kb, folder)
            ui_list.append(make_list_entry(label, False))

        if not ui_list:
            ui_list.append(make_list_entry("لا توجد صور JPG/PNG. ضع الصور في /media/hdd/bootlogos/ أو /media/usb/bootlogos/"))

        self["list"].setList(ui_list)
        self.update_status()

    def on_red(self):
        if self.view_mode == "CUSTOM":
            self.load_mvi_list()
        else:
            self.close()

    def on_green(self):
        idx = self["list"].getSelectedIndex()
        if not self.entries or idx < 0 or idx >= len(self.entries):
            return

        name, path, _ = self.entries[idx]
        if self.view_mode == "MVI":
            try:
                shutil.copy2(path, ACTIVE_BOOTLOGO)
                self.cfg["active"] = name
                save_config(self.cfg)
                self.load_mvi_list()
                self.session.open(MessageBox, "تم تطبيق البوت لوجو بنجاح:\n{}".format(name), MessageBox.TYPE_INFO, timeout=4)
            except Exception as e:
                self.session.open(MessageBox, "خطأ أثناء النسخ:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)
        else:
            self.convert_and_apply_image(path, name)

    def convert_and_apply_image(self, img_path, img_name):
        out_mvi = "/tmp/custom_bootlogo.mvi"
        cmd = 'ffmpeg -y -i "{}" -s 1920x1080 -f mpeg2video -b:v 8000k "{}"'.format(img_path, out_mvi)
        try:
            res = subprocess.call(cmd, shell=True)
            if res == 0 and os.path.exists(out_mvi):
                shutil.copy2(out_mvi, ACTIVE_BOOTLOGO)
                self.cfg["active"] = img_name
                save_config(self.cfg)
                self.session.open(MessageBox, "تم تحويل الصورة وتطبيقها كبوت لوجو:\n{}".format(img_name), MessageBox.TYPE_INFO, timeout=4)
            else:
                self.session.open(MessageBox, "فشل التحويل. تأكد من تثبيت ffmpeg على الرسيفر.", MessageBox.TYPE_ERROR, timeout=5)
        except Exception as e:
            self.session.open(MessageBox, "خطأ: {}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)

    def on_yellow(self):
        cur = self.cfg.get("mode", "STATIC")
        new_mode = "ROTATING" if cur == "STATIC" else "STATIC"
        self.cfg["mode"] = new_mode
        save_config(self.cfg)
        self.update_status()
        self.session.open(MessageBox, "تم تغيير الوضع إلى: {}".format(new_mode), MessageBox.TYPE_INFO, timeout=3)

    def on_blue(self):
        self.load_custom_list()

    def check_update(self):
        try:
            req = Request(VERSION_URL, headers={"User-Agent": "Mozilla/5.0"})
            data = urlopen(req, timeout=8).read().decode("utf-8")
            info = json.loads(data)
            latest = info.get("version", PLUGIN_VERSION)
            ipk_url = info.get("download_url", "")
            notes = info.get("changelog", "")

            if latest != PLUGIN_VERSION and ipk_url:
                self.update_url = ipk_url
                msg = "يتوفر تحديث جديد: v{}\nالإصدار الحالي: v{}\n\nالتغييرات:\n{}\n\nهل تريد التحديث الآن؟".format(
                    latest, PLUGIN_VERSION, notes
                )
                self.session.openWithCallback(self.do_update, MessageBox, msg, MessageBox.TYPE_YESNO)
            else:
                self.session.open(MessageBox, "أنت تستخدم أحدث إصدار (v{}).".format(PLUGIN_VERSION), MessageBox.TYPE_INFO, timeout=4)
        except Exception as e:
            self.session.open(MessageBox, "تعذر التحقق من التحديث:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)

    def do_update(self, confirmed):
        if not confirmed:
            return
        tmp_ipk = "/tmp/mizos-bootlogo-update.ipk"
        try:
            req = Request(self.update_url, headers={"User-Agent": "Mozilla/5.0"})
            with open(tmp_ipk, "wb") as f:
                f.write(urlopen(req, timeout=20).read())
            subprocess.call("opkg install --force-overwrite {}".format(tmp_ipk), shell=True)
            self.session.open(MessageBox, "تم التحديث بنجاح! يرجى إعادة تشغيل واجهة Enigma2.", MessageBox.TYPE_INFO, timeout=5)
        except Exception as e:
            self.session.open(MessageBox, "فشل تثبيت التحديث:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)


def main(session, **kwargs):
    session.open(MizOSBootlogoManager)


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            name="MizOS Bootlogo Manager",
            description="Full-HD Bootlogo Manager by mizouh1984",
            where=PluginDescriptor.WHERE_PLUGINMENU,
            fnc=main,
        )
    ]
