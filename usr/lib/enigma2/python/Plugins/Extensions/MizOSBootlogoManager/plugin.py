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

PLUGIN_VERSION = "1.2.0"
GITHUB_USER = "mizouh1984"
GITHUB_REPO = "MizOS-Bootlogo-Manager"
VERSION_URL = "https://raw.githubusercontent.com/{}/{}/main/version.json".format(GITHUB_USER, GITHUB_REPO)
GITHUB_BOOTLOGOS_API = "https://api.github.com/repos/{}/{}/contents/usr/share/mizos/bootlogos".format(GITHUB_USER, GITHUB_REPO)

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
    default = {
        "mode": "STATIC",
        "active": "01_minimal_obsidian.mvi",
        "custom_repo": "",
        "custom_path": "usr/share/mizos/bootlogos",
    }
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
                if name in ("bootlogo.mvi", "backdrop.mvi", "bootlogo_wait.mvi") or name in seen:
                    continue
                seen.add(name)
                try:
                    size_kb = os.path.getsize(path) / 1024.0
                except Exception:
                    size_kb = 0.0
                items.append((name, path, size_kb))
    return items


def fetch_github_bootlogos(cfg):
    custom_repo = cfg.get("custom_repo", "").strip()
    custom_path = cfg.get("custom_path", "usr/share/mizos/bootlogos").strip("/")
    if custom_repo:
        api_url = "https://api.github.com/repos/{}/contents/{}".format(custom_repo, custom_path)
    else:
        api_url = GITHUB_BOOTLOGOS_API

    req = Request(api_url, headers={"User-Agent": "MizOS-Bootlogo-Manager/{}".format(PLUGIN_VERSION)})
    raw = urlopen(req, timeout=10).read().decode("utf-8")
    data = json.loads(raw)

    items = []
    if isinstance(data, list):
        for obj in data:
            name = obj.get("name", "")
            dl_url = obj.get("download_url", "")
            size_kb = obj.get("size", 0) / 1024.0
            if name.lower().endswith(".mvi") and dl_url:
                items.append((name, dl_url, size_kb))
    items.sort(key=lambda x: x[0])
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
        <widget name="
