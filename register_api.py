#!/usr/bin/env python3
"""Descension/CoA website API.

Runs on the server PC (KANTO) next to the CoA server, exposed to the
GitHub Pages site through a Cloudflare Tunnel. Stdlib only.

Endpoints:
  POST /register            create account via worldserver RA console
  POST /login               verify SRP6 against auth DB, issue session token
  GET  /status?realm=       realm online?, players online, faction split, totals
  GET  /online?realm=       online characters (name/level/class/race/zone/guild)
  GET  /leaderboard?type=&realm=
                            level | honor | arena | gold | partner (top 10;
                            partner is Faction Free - Digimon only)
  GET  /partner-icon/<entry>.png
                            partner mugshot PNG from partner_icon_dir
  GET  /account/characters  characters on both realms (Bearer token)
  POST /account/password    change password (Bearer token + current password)

Realms: ?realm=descension (default, Goose's Descension) or ?realm=digimon
(Faction Free - Digimon). The registry comes from config "realms" with
built-in defaults; DB host/user/password are reused from the parsed
connection strings and only the characters database name swaps per realm.
Registration/login stay shared: one account works on both realms.

Config: register_config.json beside this file (see README.md).
RA credentials are read from the server's Settings/repack.json at runtime.
Database credentials are read at runtime from the generated
Core/configs/worldserver.conf connection strings (LoginDatabaseInfo /
CharacterDatabaseInfo), falling back to Settings/database.json. Nothing
secret is stored in this folder except the generated session-signing
secret (.session_secret), created on first login.

Database access shells out to the MySQL client bundled with the server
(searched for under ../../mysql/**/mysql.exe, or config "mysql_exe").
The DB password is passed via the MYSQL_PWD environment variable, never
on the command line and never logged. If no client or credentials are
found, DB-backed endpoints degrade to "unavailable" JSON instead of
erroring. /status probes each realm's world port over TCP (8085/8088),
so neither realm's status depends on the RA console.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "register_config.json").read_text(encoding="utf-8"))
SERVER_ROOT = (HERE / ".." / "..").resolve()  # Extras/Register -> server root

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,16}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# AzerothCore account create splits args on spaces, so passwords with
# spaces cannot round-trip through RA. Reject them up front.
PASSWORD_RE = re.compile(r"^\S{6,32}$")

_attempts = {}  # (bucket, ip) -> [timestamps]
_attempts_lock = threading.Lock()
RATE_LIMIT = int(CONFIG.get("rate_limit_per_hour", 5))
LOGIN_RATE_LIMIT = int(CONFIG.get("login_rate_limit_per_hour", 20))
TOKEN_TTL = int(CONFIG.get("token_ttl_seconds", 7 * 24 * 3600))

_cache = {}  # key -> (expires_at, payload)
_cache_lock = threading.Lock()

# ------------------------------------------------------------- realms ----
DEFAULT_REALM_KEY = "descension"
DEFAULT_REALMS = [
    {"key": "descension", "id": 1, "name": "Goose's Descension",
     "port": 8085, "characters_db": "acore_characters"},
    {"key": "digimon", "id": 4, "name": "Faction Free - Digimon",
     "port": 8088, "characters_db": "acore_characters_factionfree"},
]
REALM_KEY_RE = re.compile(r"^[a-z0-9_-]{1,32}$")


def realms():
    """Ordered {key: realm} registry from config, with safe defaults.

    Malformed config entries are skipped; if nothing usable is configured
    the built-in two-realm registry is used, so an old config file keeps
    working unchanged.
    """
    registry = {}
    configured = CONFIG.get("realms")
    if isinstance(configured, list):
        for entry in configured:
            if not isinstance(entry, dict):
                continue
            key = str(entry.get("key", "")).strip().lower()
            if not REALM_KEY_RE.match(key) or key in registry:
                continue
            try:
                port = int(entry.get("port"))
            except (TypeError, ValueError):
                continue
            characters_db = str(entry.get("characters_db", "")).strip()
            if not characters_db:
                continue
            registry[key] = {
                "key": key,
                "id": entry.get("id"),
                "name": str(entry.get("name") or key),
                "port": port,
                "host": str(entry.get("host") or "127.0.0.1"),
                "characters_db": characters_db,
            }
    if not registry:
        registry = {r["key"]: dict(r, host="127.0.0.1")
                    for r in DEFAULT_REALMS}
    return registry


def get_realm(key):
    """Realm dict for key, falling back to the default realm."""
    registry = realms()
    if key in registry:
        return registry[key]
    if DEFAULT_REALM_KEY in registry:
        return registry[DEFAULT_REALM_KEY]
    return next(iter(registry.values()))


def characters_label(realm):
    """db_query label for a realm's characters DB."""
    return f"characters:{realm['key']}"


def realm_online(realm):
    """True if the realm's world port accepts a TCP connection.

    Used for /status instead of the RA greeting so the Faction Free
    realm needs no RA dependency; RA stays for register/password.
    """
    try:
        with socket.create_connection(
                (realm.get("host") or "127.0.0.1", int(realm["port"])),
                timeout=3):
            return True
    except Exception:
        return False


# --------------------------------------------------- partner species ----
def _load_species():
    """entry (str) -> species name from digimon_species.json beside us."""
    try:
        data = json.loads((HERE / "digimon_species.json")
                          .read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items()}


SPECIES = _load_species()


def partner_payload(current_entry, partner_entry, level, exp=None):
    """Public partner dict, or None when the character has no partner.

    Current partner is current_entry, falling back to partner_entry
    when current_entry is 0/null.
    """
    entry = _int(current_entry) or _int(partner_entry)
    if not entry:
        return None
    payload = {"entry": entry,
               "name": SPECIES.get(str(entry), f"Digimon {entry}"),
               "level": _int(level),
               "icon": f"/partner-icon/{entry}.png"}
    if exp is not None:
        payload["exp"] = _int(exp)
    return payload


def rate_limited(bucket, ip, limit):
    now = time.time()
    with _attempts_lock:
        hits = [t for t in _attempts.get((bucket, ip), []) if now - t < 3600]
        _attempts[(bucket, ip)] = hits
        return len(hits) >= limit


def record_attempt(bucket, ip):
    with _attempts_lock:
        _attempts.setdefault((bucket, ip), []).append(time.time())


def cached(key, ttl, producer):
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    payload = producer()
    with _cache_lock:
        _cache[key] = (now + ttl, payload)
    return payload


# ---------------------------------------------------------------- RA ----
def _repack():
    repack_path = Path(CONFIG["repack_json"])
    if not repack_path.is_absolute():
        repack_path = HERE / repack_path
    return json.loads(repack_path.read_text(encoding="utf-8"))


def ra_command(cmd, timeout=10):
    """Run one RA console command, return its output text.

    CRLF line endings are required: with bare LF this fork's RA silently
    never completes the login handshake (verified live 2026-12-22).
    """
    repack = _repack()
    host = CONFIG.get("ra_host", "127.0.0.1")
    port = int(repack.get("raPort", 3443))
    with socket.create_connection((host, port), timeout=timeout) as sock:
        def read_until(markers, wait=timeout):
            # Prompts have no trailing newline, so read raw chunks.
            sock.settimeout(wait)
            buf = b""
            try:
                while not any(m in buf for m in markers):
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    buf += chunk
            except (socket.timeout, TimeoutError):
                pass
            return buf.decode("utf-8", "replace")

        read_until([b"Username:"])
        sock.sendall((repack["raUsername"] + "\r\n").encode())
        read_until([b"Password:"])
        sock.sendall((repack["raPassword"] + "\r\n").encode())
        read_until([b"AC>", b">"], wait=5)  # prompt after login
        sock.sendall((cmd + "\r\n").encode())
        return read_until([b"AC>"], wait=5)


def ra_create_account(username, password, email):
    """Returns (ok, message)."""
    cmd = f"account create {username} {password}"
    if email:
        cmd += f" {email}"
    text = ra_command(cmd)
    low = text.lower()
    if "account created" in low:
        return True, "Account created. You can log in to the game now."
    if "already exist" in low:
        return False, "That username is already taken."
    if "invalid" in low or "usage" in low:
        return False, "The server rejected that username or password."
    return False, "The server did not confirm creation. Try again, or ask an admin."


def ra_set_password(username, new_password):
    """account set password <user> <pass> <pass> (AzerothCore syntax)."""
    text = ra_command(f"account set password {username} {new_password} {new_password}")
    low = text.lower()
    if "password" in low and ("changed" in low or "set" in low or "updated" in low):
        return True, "Password changed. Use the new password in game and on this site."
    if "not exist" in low or "invalid" in low or "usage" in low:
        return False, "The server rejected the password change."
    # Some forks reply tersely; treat a clean prompt with no error words as ok
    # only if something came back at all.
    if text.strip() and "error" not in low:
        return True, "Password changed. Use the new password in game and on this site."
    return False, "The server did not confirm the password change."


def ra_online():
    """True if the RA console answers with its greeting."""
    try:
        repack = _repack()
        host = CONFIG.get("ra_host", "127.0.0.1")
        port = int(repack.get("raPort", 3443))
        with socket.create_connection((host, port), timeout=3) as sock:
            sock.settimeout(3)
            data = sock.recv(4096)
            return b"Username:" in data
    except Exception:
        return False


# ---------------------------------------------------------------- DB ----
class DbUnavailable(Exception):
    pass


_db_conf_cache = {"value": None, "checked": 0.0}
_mysql_exe_cache = {"value": None, "checked": False}


def _parse_conn_string(value):
    """AzerothCore: "host;port;user;password;database" (port optional)."""
    parts = [p.strip() for p in str(value).strip().strip('"').split(";")]
    if len(parts) == 5:
        host, port, user, password, db = parts
    elif len(parts) == 4:
        host, user, password, db = parts
        port = "3306"
    else:
        return None
    if not host or not user or not db:
        return None
    try:
        port = int(port)
    except ValueError:
        port = 3306
    return {"host": host, "port": port, "user": user,
            "password": password, "db": db}


def _db_conf_from_worldserver_conf():
    candidates = [
        SERVER_ROOT / "Core" / "configs" / "worldserver.conf",
        SERVER_ROOT / "Core" / "configs" / "authserver.conf",
    ]
    found = {}
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for key, label in (("LoginDatabaseInfo", "auth"),
                           ("CharacterDatabaseInfo", "characters"),
                           ("WorldDatabaseInfo", "world")):
            if label in found:
                continue
            m = re.search(rf"^\s*{key}\s*=\s*\"([^\"]*)\"", text, re.M)
            if m:
                parsed = _parse_conn_string(m.group(1))
                if parsed:
                    found[label] = parsed
    return found


def _walk_json(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_json(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_json(v, f"{path}[{i}]")
    else:
        yield path, obj


def _db_conf_from_database_json():
    """Best-effort parse of Settings/database.json (structure unknown)."""
    path = SERVER_ROOT / "Settings" / "database.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    flat = dict(_walk_json(data))

    def pick(*needles):
        for k, v in flat.items():
            lk = k.lower()
            if any(n in lk for n in needles) and isinstance(v, (str, int)):
                return v
        return None

    host = pick("host", "server", "address") or "127.0.0.1"
    port = pick("mysqlport", "dbport", "port") or 3308
    user = pick("user", "username", "login")
    password = pick("password", "passwd", "pwd")
    if not user:
        return {}
    found = {}
    for label, needles in (("auth", ("auth", "login", "account")),
                           ("characters", ("character", "char")),
                           ("world", ("world",))):
        db = None
        for k, v in flat.items():
            lk = k.lower()
            if isinstance(v, str) and any(n in lk for n in needles) \
                    and any(w in lk for w in ("db", "database", "name", "schema")):
                db = v
                break
        if db:
            found[label] = {"host": str(host), "port": int(port),
                            "user": str(user),
                            "password": str(password or ""), "db": db}
    # A single shared credential set with conventional DB names is common.
    if not found:
        for label, db in (("auth", "acore_auth"),
                          ("characters", "acore_characters"),
                          ("world", "acore_world")):
            found[label] = {"host": str(host), "port": int(port),
                            "user": str(user),
                            "password": str(password or ""), "db": db}
    return found


def db_conf():
    now = time.time()
    if _db_conf_cache["value"] is not None and now - _db_conf_cache["checked"] < 300:
        return _db_conf_cache["value"]
    conf = _db_conf_from_worldserver_conf()
    if "auth" not in conf or "characters" not in conf:
        fallback = _db_conf_from_database_json()
        for k, v in fallback.items():
            conf.setdefault(k, v)
    _db_conf_cache.update(value=conf, checked=now)
    return conf


def mysql_exe():
    if _mysql_exe_cache["checked"]:
        return _mysql_exe_cache["value"]
    _mysql_exe_cache["checked"] = True
    configured = CONFIG.get("mysql_exe")
    if configured and Path(configured).exists():
        _mysql_exe_cache["value"] = configured
        return configured
    search_roots = [SERVER_ROOT / "mysql", SERVER_ROOT]
    for root in search_roots:
        if not root.exists():
            continue
        try:
            for hit in root.rglob("mysql.exe"):
                _mysql_exe_cache["value"] = str(hit)
                return str(hit)
        except OSError:
            continue
    found = shutil.which("mysql")
    _mysql_exe_cache["value"] = found
    return found


# Test hook: tests replace this with a fake query function.
QUERY_FN = None


def db_query(label, sql):
    """Run a read-only SELECT, return list of row tuples (strings/None).

    Labels are "auth", "characters", "world", or realm-aware
    "characters:<realm-key>": the latter reuses the parsed characters
    connection (host/port/user/password) with only the database name
    swapped to that realm's characters_db.
    """
    if QUERY_FN is not None:
        return QUERY_FN(label, sql)
    if label.startswith("characters:"):
        base = db_conf().get("characters")
        realm = realms().get(label.split(":", 1)[1])
        conf = None
        if base and realm:
            conf = dict(base, db=realm["characters_db"])
    else:
        conf = db_conf().get(label)
    exe = mysql_exe()
    if not conf or not exe:
        raise DbUnavailable(f"no {label} DB config/client")
    env = dict(os.environ)
    env["MYSQL_PWD"] = conf["password"]
    cmd = [exe, "--batch", "--raw", "--skip-column-names",
           "-h", conf["host"], "-P", str(conf["port"]),
           "-u", conf["user"], conf["db"], "-e", sql]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=8, env=env)
    except Exception as exc:
        raise DbUnavailable(str(exc))
    if proc.returncode != 0:
        # Never include stderr verbatim in responses; log a trimmed hint.
        print(f"DB query failed ({label}): {proc.stderr.strip()[:200]}",
              file=sys.stderr)
        raise DbUnavailable("query failed")
    rows = []
    for line in proc.stdout.splitlines():
        rows.append(tuple(None if c == "NULL" else c
                          for c in line.split("\t")))
    return rows


# ------------------------------------------------------- game data ----
# Race names from Data/dbc_races/ChrRaces.dbc (2026-12-22 update);
# factions confirmed from character-creation screen; unlisted races best-guess.
RACES = {
         1: ("Human", "Alliance"), 2: ("Orc", "Horde"), 3: ("Dwarf", "Alliance"),
         4: ("Night Elf", "Alliance"), 5: ("Undead", "Horde"), 6: ("Tauren", "Horde"),
         7: ("Gnome", "Alliance"), 8: ("Troll", "Horde"), 9: ("Goblin", "Horde"),
         10: ("Blood Elf", "Horde"), 11: ("Draenei", "Alliance"), 12: ("Zandalari Troll", "Horde"),
         13: ("Worgen", "Alliance"), 14: ("High Elf", "Alliance"), 15: ("Tuskarr", "Alliance"),
         16: ("Kul Tiran", "Alliance"), 17: ("Taunka", "Horde"), 18: ("Vrykul", "Alliance"),
         19: ("Vulpera", "Horde"), 20: ("Pandaren", "Alliance"), 21: ("Naga", "Horde"),
         22: ("Broken", "Alliance"), 23: ("Fel Orc", "Horde"), 24: ("Forest Troll", "Horde"),
         25: ("Ice Troll", "Horde"), 26: ("Skeleton", "Horde"), 27: ("Earthen", "Alliance"),
         28: ("Drakkari Troll", "Horde"), 29: ("Pandaren", "Alliance"), 30: ("Murloc", "Alliance"),
         31: ("Murloc", "Horde"), 32: ("Forgotten", "Horde"), 33: ("Forgotten", "Horde"),
         34: ("Fel Orc", "Horde"), 35: ("Naga", "Horde"), 36: ("Broken", "Alliance"),
         37: ("Skeleton", "Horde"), 38: ("Vrykul", "Alliance"), 39: ("Tuskarr", "Alliance"),
         40: ("Forest Troll", "Horde"), 41: ("Taunka", "Horde"), 42: ("Northrend Skeleton", "Horde"),
         43: ("Ice Troll", "Horde"), 44: ("Drakkari Troll", "Horde"), 45: ("Leper Troll", "Horde"),
         46: ("Troglodyte", "Horde"), 47: ("Alpha Worgen", "Alliance"), 48: ("Dark Iron Dwarf", "Alliance"),
         49: ('Mag\'har Orc', "Horde"), 50: ("Furbolg", "Alliance"), 51: ("Undead Gnome", "Horde"),
         52: ("Orc", "Horde"), 53: ("Ogre", "Horde"), 54: ("Dracthyr", "Alliance"),
         55: ("Eredar", "Horde"), 56: ("Harpy", "Horde"), 57: ("Alpha Goblin", "Horde"),
         58: ("Dracthyr", "Horde"), 59: ("Void Elf", "Alliance"), 60: ("Illidari Blood Elf", "Horde"),
         61: ("Illidari Night Elf", "Alliance"), 62: ("Lightforged Draenei", "Alliance"), 63: ("Nightborne", "Horde"),
         65: ("Test Race", "Alliance"), 66: ("Highmountain Tauren", "Horde"), 67: ("Mechagnome", "Alliance"),
         68: ("Earthen", "Alliance"), 69: ("Earthen", "Horde"), 70: ("Haranir", "Alliance"),
         71: ("Haranir", "Horde"), 72: ("Windshaper Skyborne", "Alliance"), 74: ("Vulpera", "Horde"),
         75: ("Centaur", "Alliance"), 77: ("High Order Skyborne", "Alliance"), 78: ("Jinyu", "Alliance"),
         79: ("Arakkoa", "Alliance"), 80: ("Darkfallen", "Horde"), 81: ("Darkfallen", "Horde"),
         82: ("Sethrak", "Alliance"), 83: ("Gnoll", "Horde"), 85: ("Two-Headed Ogre", "Horde"),
         86: ("Sureki", "Alliance"), 87: ("Faceless One", "Alliance"), 88: ("Qiraji", "Alliance"),
         89: ("Dreadlord", "Alliance"), 90: ("Banshee", "Horde"), 91: ("Titan", "Alliance"),
         92: ("Wretched", "Alliance"), 93: ("Fungarian", "Alliance"), 94: ("Snagtooth", "Alliance"),
         96: ("Thin Human", "Alliance"), 97: ("Saberon", "Alliance"), 98: ("Drakonid", "Alliance"),
         99: ("Drakkin", "Alliance"), 100: ("Drakonid", "Alliance"), 101: ("Venthyr", "Alliance"),
         102: ("Centaur", "Alliance"), 103: ("Grummle", "Alliance"), 104: ("Slime Giant", "Alliance"),
         105: ("Gilgoblin", "Horde"), 106: ("Mantid", "Alliance"), 107: ("Kyrian", "Alliance"),
         108: ("Quillboar", "Horde"), 109: ("Ethereal", "Alliance"), 110: ("Sylvari", "Alliance"),
         111: ("Sporeling", "Alliance"), 112: ("Hozen", "Horde"), 114: ("Stormforged", "Alliance"),
         117: ("Satyr", "Alliance"), 118: ('Elune\'s Chosen', "Alliance"), 119: ('Mo\'arg', "Alliance"),
         120: ("Nerubian", "Horde"), 122: ("Lich", "Alliance"), 123: ("Mogu", "Alliance"),
         125: ("Lost One", "Alliance"), 126: ("Tortollan", "Alliance")}


# CoA custom classes 12-32 from ChrClasses.dbc (display names).
CLASSES = {1: "Warrior", 2: "Paladin", 3: "Hunter", 4: "Rogue",
           5: "Priest", 6: "Death Knight", 7: "Shaman", 8: "Mage",
           9: "Warlock", 11: "Druid",
           12: "Barbarian", 13: "Witch Doctor", 14: "Felsworn",
           15: "Witch Hunter", 16: "Stormbringer", 17: "Knight of Xoroth",
           18: "Guardian", 19: "Templar", 20: "Bloodmage", 21: "Ranger",
           22: "Chronomancer", 23: "Necromancer", 24: "Pyromancer",
           25: "Cultist", 26: "Starcaller", 27: "Sun Cleric",
           28: "Tinker", 29: "Venomancer", 30: "Reaper",
           31: "Primalist", 32: "Runemaster"}


ZONES = {
    1: "Dun Morogh", 3: "Badlands", 4: "Blasted Lands", 8: "Swamp of Sorrows",
    10: "Duskwood", 11: "Wetlands", 12: "Elwynn Forest", 14: "Durotar",
    15: "Dustwallow Marsh", 16: "Azshara", 17: "The Barrens",
    28: "Western Plaguelands", 33: "Stranglethorn Vale", 36: "Alterac Mountains",
    38: "Loch Modan", 40: "Westfall", 41: "Deadwind Pass", 44: "Redridge Mountains",
    45: "Arathi Highlands", 46: "Burning Steppes", 47: "The Hinterlands",
    51: "Searing Gorge", 85: "Tirisfal Glades", 130: "Silverpine Forest",
    139: "Eastern Plaguelands", 141: "Teldrassil", 148: "Darkshore",
    151: "Ironforge", 153: "Stormwind City", 163: "Orgrimmar",
    215: "Mulgore", 267: "Hillsbrad Foothills", 331: "Ashenvale",
    357: "Feralas", 361: "Felwood", 400: "Thousand Needles",
    405: "Desolace", 406: "Stonetalon Mountains", 440: "Tanaris",
    490: "Un'Goro Crater", 493: "Moonglade", 618: "Winterspring",
    1377: "Silithus", 1497: "Undercity", 1519: "Stormwind City",
    1537: "Ironforge", 1637: "Orgrimmar", 1638: "Thunder Bluff",
    1657: "Darnassus", 2597: "Alterac Valley", 3277: "Warsong Gulch",
    3358: "Arathi Basin", 3430: "Eversong Woods", 3433: "Ghostlands",
    3483: "Hellfire Peninsula", 3487: "Silvermoon City",
    3518: "Nagrand", 3519: "Terokkar Forest", 3520: "Shadowmoon Valley",
    3521: "Zangarmarsh", 3522: "Blade's Edge Mountains",
    3523: "Netherstorm", 3524: "Azuremyst Isle", 3525: "Bloodmyst Isle",
    3557: "The Exodar", 3703: "Shattrath City",
    3537: "Borean Tundra", 65: "Dragonblight", 66: "Zul'Drak",
    67: "The Storm Peaks", 210: "Icecrown", 394: "Grizzly Hills",
    495: "Howling Fjord", 2817: "Crystalsong Forest", 3711: "Sholazar Basin",
    4197: "Wintergrasp", 4395: "Dalaran", 4742: "Hrothgar's Landing",
    4809: "Halls of Reflection", 4812: "Icecrown Citadel",
    4813: "Pit of Saron", 4820: "Forge of Souls",
}


def race_info(race_id):
    try:
        return RACES.get(int(race_id), (f"Race {race_id}", "Unknown"))
    except (TypeError, ValueError):
        return ("Unknown", "Unknown")


def class_name(class_id):
    try:
        return CLASSES.get(int(class_id), f"Class {class_id}")
    except (TypeError, ValueError):
        return "Unknown"


def zone_name(zone_id):
    try:
        return ZONES.get(int(zone_id), f"Zone {zone_id}")
    except (TypeError, ValueError):
        return "Unknown"


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def character_row(row):
    """(name, race, class, level, zone, guild, gender) -> public dict."""
    name, race, cls, level, zone, guild, gender = (list(row) + [None] * 7)[:7]
    race_name, faction = race_info(race)
    return {"name": name, "level": _int(level), "class": class_name(cls),
            "race": race_name, "faction": faction,
            "gender": "female" if _int(gender) == 1 else "male",
            "zone": zone_name(zone), "guild": guild}


# Partner columns appended to character selects on the Digimon realm:
# s.current_entry, s.partner_entry, s.digimon_level, s.digimon_exp
PARTNER_SELECT = ("s.current_entry, s.partner_entry, "
                  "s.digimon_level, s.digimon_exp")
PARTNER_JOIN = "LEFT JOIN mod_digivice_state s ON s.guid = c.guid "


def attach_partner(entry, row, offset):
    """Set entry["partner"] from partner columns at row[offset:offset+4]."""
    cols = (list(row) + [None] * 4)[offset:offset + 4]
    entry["partner"] = partner_payload(*cols)
    return entry


# ------------------------------------------------------------- SRP6 ----
SRP_N = int("894B645E89E1535BBDAD5B8B290650530801B18EBFBF5E8FAB3C82872A3E9BB7", 16)
SRP_G = 7


def srp_verifier(username, password, salt):
    h1 = hashlib.sha1(f"{username.upper()}:{password.upper()}".encode()).digest()
    h2 = hashlib.sha1(salt + h1).digest()
    verifier = pow(SRP_G, int.from_bytes(h2, "little"), SRP_N)
    return verifier.to_bytes(32, "little")


def verify_password(username, password):
    """Return account dict {id, username} or None. Raises DbUnavailable."""
    rows = db_query("auth",
                    "SELECT id, username, HEX(salt), HEX(verifier) "
                    f"FROM account WHERE username = '{username}' LIMIT 1")
    if not rows:
        return None
    acct_id, acct_name, salt_hex, verifier_hex = rows[0]
    try:
        salt = bytes.fromhex(salt_hex or "")
        expected = bytes.fromhex(verifier_hex or "")
    except ValueError:
        return None
    if len(salt) != 32 or len(expected) != 32:
        return None
    candidate = srp_verifier(acct_name, password, salt)
    if not hmac.compare_digest(candidate, expected):
        return None
    return {"id": _int(acct_id), "username": acct_name}


# ----------------------------------------------------------- tokens ----
def _session_secret():
    configured = CONFIG.get("session_secret")
    if configured:
        return str(configured).encode()
    path = HERE / ".session_secret"
    try:
        existing = path.read_text(encoding="utf-8").strip()
        if len(existing) >= 32:
            return existing.encode()
    except OSError:
        pass
    secret = secrets.token_hex(32)
    path.write_text(secret, encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return secret.encode()


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def make_token(account):
    payload = {"uid": account["id"], "un": account["username"],
               "exp": int(time.time()) + TOKEN_TTL}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64(hmac.new(_session_secret(), body.encode(),
                        hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token):
    try:
        body, sig = token.split(".", 1)
        expected = _b64(hmac.new(_session_secret(), body.encode(),
                                 hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None
        padded = body + "=" * (-len(body) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        if int(payload.get("exp", 0)) < time.time():
            return None
        return {"id": _int(payload.get("uid")), "username": payload.get("un")}
    except Exception:
        return None


# -------------------------------------------------------- endpoints ----
def status_payload(realm_key=DEFAULT_REALM_KEY):
    realm = get_realm(realm_key)
    label = characters_label(realm)
    online = realm_online(realm)
    payload = {"ok": True, "online": online,
               "realm": realm["key"], "realm_name": realm["name"],
               "players_online": None,
               "alliance_online": None, "horde_online": None,
               "accounts": None, "characters": None, "uptime_seconds": None}
    if realm["key"] == "digimon":
        # Partner stats stand in for Faction Balance on this realm.
        payload["partner_tamers"] = None
        payload["top_partner_level"] = None
    try:
        rows = db_query(label,
                        "SELECT race FROM characters WHERE online = 1")
        alliance = horde = 0
        for (race,) in rows:
            _, faction = race_info(race)
            if faction == "Alliance":
                alliance += 1
            elif faction == "Horde":
                horde += 1
        payload.update(players_online=len(rows),
                       alliance_online=alliance, horde_online=horde)
        total = db_query(label, "SELECT COUNT(*) FROM characters")
        if total:
            payload["characters"] = _int(total[0][0])
    except DbUnavailable:
        pass
    if realm["key"] == "digimon":
        try:
            rows = db_query(
                label,
                "SELECT COUNT(*), COALESCE(MAX(digimon_level), 0) "
                "FROM mod_digivice_state "
                "WHERE COALESCE(NULLIF(current_entry, 0), partner_entry) "
                "IS NOT NULL "
                "AND COALESCE(NULLIF(current_entry, 0), partner_entry) <> 0")
            if rows:
                payload["partner_tamers"] = _int(rows[0][0])
                payload["top_partner_level"] = _int(rows[0][1])
        except DbUnavailable:
            pass
    try:
        total = db_query("auth", "SELECT COUNT(*) FROM account")
        if total:
            payload["accounts"] = _int(total[0][0])
    except DbUnavailable:
        pass
    if not online:
        payload["players_online"] = None
        payload["alliance_online"] = None
        payload["horde_online"] = None
    return payload


def online_payload(realm_key=DEFAULT_REALM_KEY):
    realm = get_realm(realm_key)
    label = characters_label(realm)
    digimon = realm["key"] == "digimon"
    plain_sql = (
        "SELECT c.name, c.race, c.class, c.level, c.zone, g.name, c.gender "
        "FROM characters c "
        "LEFT JOIN guild_member gm ON gm.guid = c.guid "
        "LEFT JOIN guild g ON g.guildid = gm.guildid "
        "WHERE c.online = 1 ORDER BY c.level DESC, c.name ASC LIMIT 500")
    partner_sql = (
        "SELECT c.name, c.race, c.class, c.level, c.zone, g.name, c.gender, "
        + PARTNER_SELECT + " "
        "FROM characters c "
        + PARTNER_JOIN +
        "LEFT JOIN guild_member gm ON gm.guid = c.guid "
        "LEFT JOIN guild g ON g.guildid = gm.guildid "
        "WHERE c.online = 1 ORDER BY c.level DESC, c.name ASC LIMIT 500")
    try:
        try:
            rows = db_query(label, partner_sql if digimon else plain_sql)
        except DbUnavailable:
            if not digimon:
                raise
            # Partner table missing/unreadable: still show who's online.
            rows = db_query(label, plain_sql)
    except DbUnavailable:
        return {"ok": False, "available": False, "players": [],
                "realm": realm["key"], "realm_name": realm["name"],
                "message": "Online list unavailable right now."}
    players = []
    for row in rows:
        entry = character_row(row[:7])
        if digimon:
            attach_partner(entry, row, 7)
        players.append(entry)
    return {"ok": True, "available": True,
            "realm": realm["key"], "realm_name": realm["name"],
            "players": players}


LEADERBOARDS = {
    "level": ("Level",
              "SELECT c.name, c.race, c.class, c.level, c.zone, g.name, c.gender, c.level "
              "FROM characters c "
              "LEFT JOIN guild_member gm ON gm.guid = c.guid "
              "LEFT JOIN guild g ON g.guildid = gm.guildid "
              "ORDER BY c.level DESC, c.totaltime DESC LIMIT 10"),
    "honor": ("Honor kills",
              "SELECT c.name, c.race, c.class, c.level, c.zone, g.name, c.gender, c.totalKills "
              "FROM characters c "
              "LEFT JOIN guild_member gm ON gm.guid = c.guid "
              "LEFT JOIN guild g ON g.guildid = gm.guildid "
              "ORDER BY c.totalKills DESC LIMIT 10"),
    "arena": ("Arena rating",
              "SELECT c.name, c.race, c.class, c.level, c.zone, g.name, c.gender, "
              "MAX(atm.personalRating) "
              "FROM arena_team_member atm "
              "JOIN characters c ON c.guid = atm.guid "
              "LEFT JOIN guild_member gm ON gm.guid = c.guid "
              "LEFT JOIN guild g ON g.guildid = gm.guildid "
              "GROUP BY c.guid, c.name, c.race, c.class, c.level, c.zone, g.name, c.gender "
              "ORDER BY MAX(atm.personalRating) DESC LIMIT 10"),
    "gold": ("Gold",
             "SELECT c.name, c.race, c.class, c.level, c.zone, g.name, c.gender, "
             "FLOOR(c.money / 10000) "
             "FROM characters c "
             "LEFT JOIN guild_member gm ON gm.guid = c.guid "
             "LEFT JOIN guild g ON g.guildid = gm.guildid "
             "ORDER BY c.money DESC LIMIT 10"),
    # Digimon realm only; leaderboard_sql() builds the live query.
    "partner": ("Partner level", None),
}


def leaderboard_sql(kind, digimon):
    """Top-10 query for a leaderboard type on one realm.

    Digimon-realm rows carry partner columns (current_entry,
    partner_entry, digimon_level, digimon_exp) after the value column.
    """
    partner_cols = f", {PARTNER_SELECT}" if digimon else ""
    partner_join = PARTNER_JOIN if digimon else ""
    guild_joins = ("LEFT JOIN guild_member gm ON gm.guid = c.guid "
                   "LEFT JOIN guild g ON g.guildid = gm.guildid ")
    base_cols = ("c.name, c.race, c.class, c.level, c.zone, g.name, "
                 "c.gender")
    if kind == "partner":
        return (f"SELECT {base_cols}, s.digimon_level, {PARTNER_SELECT} "
                "FROM characters c "
                "JOIN mod_digivice_state s ON s.guid = c.guid "
                + guild_joins +
                "WHERE COALESCE(NULLIF(s.current_entry, 0), "
                "s.partner_entry) IS NOT NULL "
                "AND COALESCE(NULLIF(s.current_entry, 0), "
                "s.partner_entry) <> 0 "
                "ORDER BY s.digimon_level DESC, s.digimon_exp DESC "
                "LIMIT 10")
    if kind == "arena":
        group_partner = (", s.current_entry, s.partner_entry, "
                         "s.digimon_level, s.digimon_exp") if digimon else ""
        return (f"SELECT {base_cols}, MAX(atm.personalRating)"
                f"{partner_cols} "
                "FROM arena_team_member atm "
                "JOIN characters c ON c.guid = atm.guid "
                + partner_join + guild_joins +
                "GROUP BY c.guid, c.name, c.race, c.class, c.level, "
                "c.zone, g.name, c.gender" + group_partner + " "
                "ORDER BY MAX(atm.personalRating) DESC LIMIT 10")
    value_order = {
        "level": ("c.level", "c.level DESC, c.totaltime DESC"),
        "honor": ("c.totalKills", "c.totalKills DESC"),
        "gold": ("FLOOR(c.money / 10000)", "c.money DESC"),
    }
    value, order = value_order[kind]
    return (f"SELECT {base_cols}, {value}{partner_cols} "
            "FROM characters c "
            + partner_join + guild_joins +
            f"ORDER BY {order} LIMIT 10")


def leaderboard_payload(kind, realm_key=DEFAULT_REALM_KEY):
    realm = get_realm(realm_key)
    label = characters_label(realm)
    digimon = realm["key"] == "digimon"
    unit = LEADERBOARDS[kind][0]
    if kind == "partner" and not digimon:
        return {"ok": False, "available": False, "type": kind, "unit": unit,
                "realm": realm["key"], "realm_name": realm["name"],
                "rows": [],
                "message": "Partner leaderboard is only available on "
                           "Faction Free - Digimon."}
    try:
        try:
            rows = db_query(label, leaderboard_sql(kind, digimon))
        except DbUnavailable:
            if not digimon or kind == "partner":
                raise
            # Partner table missing/unreadable: rows without partners.
            rows = db_query(label, leaderboard_sql(kind, False))
    except DbUnavailable:
        return {"ok": False, "available": False, "type": kind, "unit": unit,
                "realm": realm["key"], "realm_name": realm["name"],
                "rows": [], "message": "Leaderboard unavailable right now."}
    out = []
    for row in rows:
        entry = character_row(row[:7])
        entry["value"] = _int(row[7]) if len(row) > 7 else 0
        if digimon:
            attach_partner(entry, row, 8)
        out.append(entry)
    return {"ok": True, "available": True, "type": kind, "unit": unit,
            "realm": realm["key"], "realm_name": realm["name"],
            "rows": out}


def account_characters(account_id):
    """Characters from both realms, grouped by realm (registry order),
    each row tagged realm/realm_name. Digimon rows carry their partner.
    Raises DbUnavailable only when every realm is unreachable."""
    chars = []
    failures = 0
    registry = list(realms().values())
    for realm in registry:
        label = characters_label(realm)
        digimon = realm["key"] == "digimon"
        plain_sql = (
            "SELECT c.name, c.race, c.class, c.level, c.zone, c.money, "
            "c.totaltime, c.online, c.gender, c.logout_time "
            "FROM characters c "
            f"WHERE c.account = {int(account_id)} "
            "ORDER BY c.level DESC, c.name ASC")
        partner_sql = (
            "SELECT c.name, c.race, c.class, c.level, c.zone, c.money, "
            "c.totaltime, c.online, c.gender, c.logout_time, "
            + PARTNER_SELECT + " "
            "FROM characters c "
            + PARTNER_JOIN +
            f"WHERE c.account = {int(account_id)} "
            "ORDER BY c.level DESC, c.name ASC")
        try:
            try:
                rows = db_query(label, partner_sql if digimon else plain_sql)
            except DbUnavailable:
                if not digimon:
                    raise
                rows = db_query(label, plain_sql)
        except DbUnavailable:
            failures += 1
            continue
        for row in rows:
            (name, race, cls, level, zone, money, totaltime, online,
             gender, logout) = (list(row) + [None] * 10)[:10]
            race_name, faction = race_info(race)
            entry = {
                "name": name, "level": _int(level), "class": class_name(cls),
                "race": race_name, "faction": faction,
                "gender": "female" if _int(gender) == 1 else "male",
                "zone": zone_name(zone),
                "gold": _int(money) // 10000,
                "played_seconds": _int(totaltime),
                "online": bool(_int(online)),
                "logout_time": _int(logout) or None,
                "realm": realm["key"], "realm_name": realm["name"],
            }
            if digimon:
                attach_partner(entry, row, 10)
            chars.append(entry)
    if failures and failures == len(registry):
        raise DbUnavailable("no realm characters DB available")
    return chars


PARTNER_ICON_RE = re.compile(r"^/partner-icon/(\d+)\.png$")


def partner_icon_path(entry):
    """PNG path for a partner entry under config partner_icon_dir.

    Entry is digits-only (route regex) and re-normalized through int(),
    so no path traversal is possible. Relative dirs resolve beside
    this file.
    """
    icon_dir = Path(str(CONFIG.get("partner_icon_dir") or "partner_icons"))
    if not icon_dir.is_absolute():
        icon_dir = HERE / icon_dir
    return icon_dir / f"{int(entry)}.png"


# ------------------------------------------------------------ HTTP ----
class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        origin = self.headers.get("Origin", "")
        allowed = CONFIG.get("allowed_origins", [])
        if origin in allowed:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers",
                             "Content-Type, Authorization")

    def _json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def _ip(self):
        return self.headers.get("CF-Connecting-IP") or self.client_address[0]

    def _account(self):
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return read_token(auth[7:].strip())
        return None

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _realm_key(self, query):
        """?realm= value, default descension; None if unknown."""
        key = (query.get("realm") or [DEFAULT_REALM_KEY])[0].strip().lower()
        return key if key in realms() else None

    def _partner_icon(self, entry):
        path = partner_icon_path(entry)
        try:
            stat = path.stat()
            body = path.read_bytes()
        except OSError:
            # Page falls back to its initial-letter portrait on 404.
            return self._json(404, {"ok": False,
                                    "message": "Partner icon not found."})
        etag = f'"{stat.st_size}-{int(stat.st_mtime)}"'
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self._cors()
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "public, max-age=604800")
            self.end_headers()
            return
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=604800")
        self.send_header("ETag", etag)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        icon_match = PARTNER_ICON_RE.match(path)
        if icon_match:
            return self._partner_icon(icon_match.group(1))
        if path in ("/status", "/online", "/leaderboard"):
            realm_key = self._realm_key(query)
            if realm_key is None:
                return self._json(400, {"ok": False,
                                        "message": "Unknown realm."})
            if path == "/status":
                return self._json(200, cached(
                    f"status:{realm_key}", 30,
                    lambda realm_key=realm_key: status_payload(realm_key)))
            if path == "/online":
                return self._json(200, cached(
                    f"online:{realm_key}", 45,
                    lambda realm_key=realm_key: online_payload(realm_key)))
            kind = (query.get("type") or ["level"])[0]
            if kind not in LEADERBOARDS:
                return self._json(400, {"ok": False,
                                        "message": "Unknown leaderboard type."})
            if kind == "partner" and realm_key != "digimon":
                return self._json(400, {
                    "ok": False,
                    "message": "Partner leaderboard is only available on "
                               "Faction Free - Digimon."})
            return self._json(200, cached(
                f"lb:{realm_key}:{kind}", 60,
                lambda kind=kind, realm_key=realm_key:
                    leaderboard_payload(kind, realm_key)))
        if path == "/account/characters":
            account = self._account()
            if not account:
                return self._json(401, {"ok": False,
                                        "message": "Log in first."})
            try:
                chars = account_characters(account["id"])
            except DbUnavailable:
                return self._json(503, {"ok": False,
                                        "message": "Character list unavailable right now."})
            return self._json(200, {"ok": True, "username": account["username"],
                                    "characters": chars})
        return self._json(404, {"ok": False, "message": "Not found."})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/register":
            return self._register()
        if path == "/login":
            return self._login()
        if path == "/account/password":
            return self._change_password()
        return self._json(404, {"ok": False, "message": "Not found."})

    def _register(self):
        ip = self._ip()
        if rate_limited("register", ip, RATE_LIMIT):
            return self._json(429, {"ok": False, "message": "Too many attempts. Try again later."})
        try:
            data = self._body()
        except Exception:
            return self._json(400, {"ok": False, "message": "Bad request."})

        # Honeypot: real users never fill this hidden field.
        if data.get("website"):
            return self._json(200, {"ok": True, "message": "Account created."})

        invite = CONFIG.get("invite_code", "")
        if invite and data.get("invite") != invite:
            return self._json(403, {"ok": False, "message": "Invalid invite code."})

        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        email = str(data.get("email", "")).strip()
        if not USERNAME_RE.match(username):
            return self._json(400, {"ok": False, "message": "Username must be 3-16 letters, numbers or underscores."})
        if not PASSWORD_RE.match(password):
            return self._json(400, {"ok": False, "message": "Password must be 6-32 characters, no spaces."})
        if email and not EMAIL_RE.match(email):
            return self._json(400, {"ok": False, "message": "That email does not look valid."})

        record_attempt("register", ip)
        try:
            ok, message = ra_create_account(username, password, email)
        except Exception as exc:  # server down, RA unreachable, etc.
            print(f"RA error: {exc}", file=sys.stderr)
            return self._json(503, {"ok": False, "message": "Registration is unavailable right now (server offline?)."})
        return self._json(200 if ok else 400, {"ok": ok, "message": message})

    def _login(self):
        ip = self._ip()
        if rate_limited("login", ip, LOGIN_RATE_LIMIT):
            return self._json(429, {"ok": False, "message": "Too many login attempts. Try again later."})
        try:
            data = self._body()
        except Exception:
            return self._json(400, {"ok": False, "message": "Bad request."})
        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        if not USERNAME_RE.match(username) or not password:
            return self._json(400, {"ok": False,
                                    "message": "Invalid username or password."})
        record_attempt("login", ip)
        try:
            account = verify_password(username, password)
        except DbUnavailable:
            return self._json(503, {"ok": False,
                                    "message": "Login is unavailable right now (server offline?)."})
        if not account:
            return self._json(401, {"ok": False,
                                    "message": "Invalid username or password."})
        return self._json(200, {"ok": True, "username": account["username"],
                                "token": make_token(account)})

    def _change_password(self):
        account = self._account()
        if not account:
            return self._json(401, {"ok": False, "message": "Log in first."})
        ip = self._ip()
        if rate_limited("password", ip, LOGIN_RATE_LIMIT):
            return self._json(429, {"ok": False, "message": "Too many attempts. Try again later."})
        try:
            data = self._body()
        except Exception:
            return self._json(400, {"ok": False, "message": "Bad request."})
        current = str(data.get("current", ""))
        new = str(data.get("new", ""))
        if not PASSWORD_RE.match(new):
            return self._json(400, {"ok": False,
                                    "message": "New password must be 6-32 characters, no spaces."})
        record_attempt("password", ip)
        try:
            verified = verify_password(account["username"], current)
        except DbUnavailable:
            return self._json(503, {"ok": False,
                                    "message": "Password change is unavailable right now."})
        if not verified:
            return self._json(401, {"ok": False,
                                    "message": "Current password is incorrect."})
        try:
            ok, message = ra_set_password(account["username"], new)
        except Exception as exc:
            print(f"RA error: {exc}", file=sys.stderr)
            return self._json(503, {"ok": False,
                                    "message": "Password change is unavailable right now (server offline?)."})
        return self._json(200 if ok else 400, {"ok": ok, "message": message})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.client_address[0], fmt % args))


if __name__ == "__main__":
    port = int(CONFIG.get("listen_port", 8765))
    print(f"Descension API on 127.0.0.1:{port} (expose via tunnel, not directly)")
    print(f"  mysql client: {mysql_exe() or 'NOT FOUND - DB endpoints unavailable'}")
    conf = db_conf()
    print(f"  DB config: {', '.join(sorted(conf)) or 'NOT FOUND'}")
    print("  realms: " + ", ".join(
        f"{r['key']} ({r['name']}, port {r['port']}, {r['characters_db']})"
        for r in realms().values()))
    print(f"  partner species: {len(SPECIES)} names, "
          f"icons in {partner_icon_path(0).parent}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
