# -*- coding: utf-8 -*-
from __future__ import absolute_import, print_function

import os
import json
import glob
import time
import shutil
import threading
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
from enigma import eListboxPythonMultiContent, eTimer, gFont, RT_HALIGN_LEFT, RT_VALIGN_CENTER

PLUGIN_VERSION = "1.2.7"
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
    raw = urlopen(req, timeout=12).read().decode("utf-8")
    data = json.loads(raw)

    items = []
    if isinstance(data, list):
        for obj in data:
            name = obj.get("name", "")
            dl_url = obj.get("download_url", "")
            size_kb = obj.get("size", 0) / 1024.0
            if name.lower().endswith(".mvi") and dl_url:
                items.append((name, dl_url, size_kb))
    items.sort(key=lambda x: x[0], reverse=True)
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


class MizOSUpdateDialog(Screen):
    skin = """
    <screen name="MizOSUpdateDialog" position="center,center" size="1100,620" title="MizOS Update" flags="wfNoBorder" backgroundColor="#0F1020">
        <!-- Header -->
        <eLabel position="0,0" size="1100,86" backgroundColor="#1B1D36" zPosition="1" />
        <eLabel text="MizOS Bootlogo Manager  -  Update Available" position="36,18" size="1028,50" font="Regular;34" valign="center" foregroundColor="#FFFFFF" transparent="1" zPosition="2" />
        <eLabel position="0,86" size="1100,3" backgroundColor="#6A1B9A" zPosition="2" />

        <!-- Version Info -->
        <widget name="ver_info" position="40,112" size="1020,48" font="Regular;28" halign="center" valign="center" foregroundColor="#FFE082" transparent="1" zPosition="2" />

        <!-- Changelog Box -->
        <eLabel position="40,176" size="1020,310" backgroundColor="#16182C" zPosition="1" />
        <eLabel text="Changelog:" position="64,190" size="972,38" font="Regular;26" foregroundColor="#90CAF9" transparent="1" zPosition="2" />
        <widget name="changelog" position="64,234" size="972,240" font="Regular;24" halign="left" valign="top" foregroundColor="#FFFFFF" transparent="1" zPosition="2" />

        <!-- Footer -->
        <eLabel position="0,512" size="1100,108" backgroundColor="#14162A" zPosition="1" />
        <eLabel position="40,512" size="1020,2" backgroundColor="#3B4270" zPosition="2" />

        <eLabel position="120,536" size="380,60" backgroundColor="#C62828" zPosition="2" />
        <widget name="key_red" position="120,536" size="380,60" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" zPosition="3" />

        <eLabel position="600,536" size="380,60" backgroundColor="#2E7D32" zPosition="2" />
        <widget name="key_green" position="600,536" size="380,60" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" zPosition="3" />
    </screen>
    """

    def __init__(self, session, current_ver, latest_ver, changelog):
        Screen.__init__(self, session)
        self["ver_info"] = Label("Current: v{}    --->    New: v{}".format(current_ver, latest_ver))
        self["changelog"] = Label(changelog.strip() if changelog else "Performance improvements and bug fixes.")
        self["key_red"] = Label("Cancel")
        self["key_green"] = Label("Update Now")

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"],
            {
                "cancel": self.on_cancel,
                "red": self.on_cancel,
                "ok": self.on_confirm,
                "green": self.on_confirm,
            },
            -1,
        )

    def on_cancel(self):
        self.close(False)

    def on_confirm(self):
        self.close(True)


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
        self.view_mode = "MVI"  # MVI | GITHUB | CUSTOM
        self.entries = []
        self._last_blue_ts = 0.0
        self._gh_loading = False
        self._gh_done = False
        self._gh_items = []
        self._gh_error = None

        self._gh_timer = eTimer()
        try:
            self._gh_timer.callback.append(self._poll_github_result)
        except Exception:
            self._gh_timer_conn = self._gh_timer.timeout.connect(self._poll_github_result)

        self["status"] = Label("")
        self["btn_update"] = Label("INFO : Auto Update")
        self["key_red"] = Label("Close")
        self["key_green"] = Label("Apply")
        self["key_yellow"] = Label("Rotating Mode")
        self["key_blue"] = Label("GitHub Online")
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
        self.onClose.append(self._stop_timer)

    def _stop_timer(self):
        try:
            self._gh_timer.stop()
        except Exception:
            pass

    def update_status(self):
        if self.view_mode == "MVI":
            txt = "v{}  |  Mode: {}  |  Active: {}  |  Local MVI ({})".format(
                PLUGIN_VERSION,
                self.cfg.get("mode", "STATIC"),
                self.cfg.get("active", "-"),
                len(self.entries),
            )
            self["key_red"].setText("Close")
            self["key_green"].setText("Apply")
            self["key_blue"].setText("GitHub Online")
        elif self.view_mode == "GITHUB":
            repo = self.cfg.get("custom_repo", "").strip() or "{}/{}".format(GITHUB_USER, GITHUB_REPO)
            if self._gh_loading:
                txt = "v{}  |  Loading GitHub Online Bootlogos...  |  Repo: {}".format(PLUGIN_VERSION, repo)
            else:
                txt = "v{}  |  GitHub Online ({} files)  |  Repo: {}".format(
                    PLUGIN_VERSION, len(self.entries), repo
                )
            self["key_red"].setText("Back")
            self["key_green"].setText("Download & Apply")
            self["key_blue"].setText("USB/HDD Images")
        else:
            txt = "v{}  |  Custom Images ({})  |  /media/hdd/bootlogos/".format(
                PLUGIN_VERSION, len(self.entries)
            )
            self["key_red"].setText("Back")
            self["key_green"].setText("Convert & Apply")
            self["key_blue"].setText("Rescan")
        self["status"].setText(txt)

    def load_mvi_list(self):
        self._stop_timer()
        self._gh_loading = False
        self.view_mode = "MVI"
        self.entries = get_mvi_files()
        active_name = self.cfg.get("active", "")
        ui_list = []

        for name, path, size_kb in self.entries:
            is_act = (name == active_name)
            label = "{}  ({:.1f} KB){}".format(format_display_name(name), size_kb, "  [ACTIVE]" if is_act else "")
            ui_list.append(make_list_entry(label, is_act))

        if not ui_list:
            ui_list.append(make_list_entry("No local .mvi files found. Press Blue for GitHub Online."))

        self["list"].setList(ui_list)
        self.update_status()

    def load_github_list(self):
        self.view_mode = "GITHUB"
        self.entries = []
        self._gh_loading = True
        self._gh_done = False
        self._gh_items = []
        self._gh_error = None

        self["list"].setList([make_list_entry("Loading bootlogos from GitHub, please wait...")])
        self.update_status()

        cfg_copy = dict(self.cfg)

        def worker():
            try:
                items = fetch_github_bootlogos(cfg_copy)
                self._gh_items = items
            except Exception as e:
                self._gh_error = str(e)
            finally:
                self._gh_done = True

        t = threading.Thread(target=worker)
        t.daemon = True
        t.start()
        self._gh_timer.start(150, False)

    def _poll_github_result(self):
        if not self._gh_done:
            return
        self._stop_timer()
        self._gh_loading = False

        if self.view_mode != "GITHUB":
            return

        ui_list = []
        if self._gh_error is not None:
            self.entries = []
            ui_list.append(make_list_entry("GitHub API Error: {}".format(self._gh_error)))
        else:
            self.entries = self._gh_items
            active_name = self.cfg.get("active", "")
            for name, url, size_kb in self.entries:
                is_act = (name == active_name)
                label = "{}  ({:.1f} KB)  [GitHub]{}".format(
                    format_display_name(name), size_kb, "  [ACTIVE]" if is_act else ""
                )
                ui_list.append(make_list_entry(label, is_act))
            if not ui_list:
                ui_list.append(make_list_entry("No .mvi files found in the GitHub folder."))

        self["list"].setList(ui_list)
        try:
            self["list"].moveToIndex(0)
        except Exception:
            pass
        self.update_status()

    def load_custom_list(self):
        self._stop_timer()
        self._gh_loading = False
        self.view_mode = "CUSTOM"
        self.entries = scan_custom_images()
        ui_list = []

        for name, path, size_kb in self.entries:
            folder = os.path.basename(os.path.dirname(path))
            label = "{}  ({:.1f} KB)  [{}]".format(name, size_kb, folder)
            ui_list.append(make_list_entry(label, False))

        if not ui_list:
            ui_list.append(make_list_entry("No JPG/PNG found. Place images in /media/hdd/bootlogos/ or /media/usb/bootlogos/"))

        self["list"].setList(ui_list)
        self.update_status()

    def on_red(self):
        if self.view_mode in ("GITHUB", "CUSTOM"):
            self.load_mvi_list()
        else:
            self.close()

    def on_green(self):
        if self._gh_loading:
            return
        idx = self["list"].getSelectedIndex()
        if not self.entries or idx < 0 or idx >= len(self.entries):
            return

        name, target, _ = self.entries[idx]
        if self.view_mode == "MVI":
            try:
                shutil.copy2(target, ACTIVE_BOOTLOGO)
                self.cfg["active"] = name
                save_config(self.cfg)
                self.load_mvi_list()
                self.session.open(MessageBox, "Bootlogo applied:\n{}".format(name), MessageBox.TYPE_INFO, timeout=4)
            except Exception as e:
                self.session.open(MessageBox, "Error copying file:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)
        elif self.view_mode == "GITHUB":
            self.download_and_apply_github(name, target)
        else:
            self.convert_and_apply_image(target, name)

    def download_and_apply_github(self, name, url):
        tmp_path = os.path.join("/tmp", name)
        local_dir = "/usr/share/mizos/bootlogos"
        try:
            req = Request(url, headers={"User-Agent": "MizOS-Bootlogo-Manager/{}".format(PLUGIN_VERSION)})
            content = urlopen(req, timeout=20).read()
            with open(tmp_path, "wb") as f:
                f.write(content)
            shutil.copy2(tmp_path, ACTIVE_BOOTLOGO)
            if not os.path.exists(local_dir):
                os.makedirs(local_dir)
            shutil.copy2(tmp_path, os.path.join(local_dir, name))
            self.cfg["active"] = name
            save_config(self.cfg)
            self._gh_items = self.entries
            self._gh_error = None
            self._gh_done = True
            self._poll_github_result()
            self.session.open(MessageBox, "Downloaded and applied:\n{}".format(name), MessageBox.TYPE_INFO, timeout=4)
        except Exception as e:
            self.session.open(MessageBox, "Download failed:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)

    def convert_and_apply_image(self, img_path, img_name):
        out_mvi = "/tmp/custom_bootlogo.mvi"
        cmd = 'ffmpeg -y -i "{}" -s 1920x1080 -f mpeg2video -b:v 8000k "{}"'.format(img_path, out_mvi)
        try:
            res = subprocess.call(cmd, shell=True)
            if res == 0 and os.path.exists(out_mvi):
                shutil.copy2(out_mvi, ACTIVE_BOOTLOGO)
                self.cfg["active"] = img_name
                save_config(self.cfg)
                self.session.open(MessageBox, "Image converted and applied:\n{}".format(img_name), MessageBox.TYPE_INFO, timeout=4)
            else:
                self.session.open(MessageBox, "Conversion failed. Make sure ffmpeg is installed.", MessageBox.TYPE_ERROR, timeout=5)
        except Exception as e:
            self.session.open(MessageBox, "Error: {}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)

    def on_yellow(self):
        cur = self.cfg.get("mode", "STATIC")
        new_mode = "ROTATING" if cur == "STATIC" else "STATIC"
        self.cfg["mode"] = new_mode
        save_config(self.cfg)
        self.update_status()
        self.session.open(MessageBox, "Mode changed to: {}".format(new_mode), MessageBox.TYPE_INFO, timeout=3)

    def on_blue(self):
        now = time.time()
        if self._gh_loading or (now - self._last_blue_ts) < 0.8:
            return
        self._last_blue_ts = now

        if self.view_mode == "MVI":
            self.load_github_list()
        elif self.view_mode == "GITHUB":
            self.load_custom_list()
        else:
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
                self.session.openWithCallback(
                    self.do_update,
                    MizOSUpdateDialog,
                    PLUGIN_VERSION,
                    latest,
                    notes,
                )
            else:
                self.session.open(
                    MessageBox,
                    "You are on the latest version (v{}).".format(PLUGIN_VERSION),
                    MessageBox.TYPE_INFO,
                    timeout=4,
                )
        except Exception as e:
            self.session.open(MessageBox, "Update check failed:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)

    def do_update(self, confirmed):
        if not confirmed:
            return
        tmp_ipk = "/tmp/mizos-bootlogo-update.ipk"
        try:
            req = Request(self.update_url, headers={"User-Agent": "Mozilla/5.0"})
            with open(tmp_ipk, "wb") as f:
                f.write(urlopen(req, timeout=20).read())
            subprocess.call("opkg install --force-overwrite {}".format(tmp_ipk), shell=True)
            self.session.open(MessageBox, "Update installed! Please restart Enigma2 GUI.", MessageBox.TYPE_INFO, timeout=5)
        except Exception as e:
            self.session.open(MessageBox, "Update failed:\n{}".format(str(e)), MessageBox.TYPE_ERROR, timeout=5)


def main(session, **kwargs):
    session.open(MizOSBootlogoManager)


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            name="MizOS Bootlogo Manager",
            description="Full-HD Bootlogo Manager by mizouh1984",
            where=PluginDescriptor.WHERE_PLUGINMENU,
            icon="plugin.png",
            fnc=main,
        )
    ]