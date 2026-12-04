#!/usr/bin/env python3
"""The pack gallery's checker and catalog builder (standard library only).

  gallery.py check                      every pack in packs/ follows the rules
  gallery.py check-pr <changed> <login> <association> <base-dir>
                                        a submission changes one pack only, its own
  gallery.py catalog > catalog.json     what the launcher reads (CI keeps it on the catalog branch)

A pack is pictures and settings only: PNG, JSON, text and fonts, nothing that runs.
"""
import hashlib, json, os, re, struct, subprocess, sys, unicodedata

# run from the gallery's own folder (the check runs the main branch's copy of this script
# over the submission's files)
ROOT = os.getcwd()
PACKS = os.path.join(ROOT, "packs")
KINDS = {"UI": "ui.json", "Nameplates": "nameplates.json", "Con Circle": "con-circle.json",
         "Target Line": "target-line.json", "Combat Text": "combat-text.json", "AoE Circle": "aoe-circle.json"}
KEPT = {".png", ".json", ".txt", ".md", ".csv", ".ttf", ".otf"}
MOST_FILES = 300
MOST_FILE = 4 * 1024 * 1024
MOST_PACK = 16 * 1024 * 1024
MOST_PREVIEW = 1024 * 1024
MOST_NAME = 48
MAINTAINERS = {"OWNER", "MEMBER", "COLLABORATOR"}


OWNER = "SOA-DevRenodor"
# every submitted pack has a thread on the official Discord (the owner's of 2026-12-04)
DISCORD_SERVER = "1251536624467050628"
THREAD = re.compile(r"^https://(www\.|ptb\.|canary\.)?discord\.com/channels/" + DISCORD_SERVER + r"/\d{17,20}(/\d{17,20})?/?$|^https://discordapp\.com/channels/" + DISCORD_SERVER + r"/\d{17,20}(/\d{17,20})?/?$")
HANDLE = re.compile(r"^@?([a-z0-9_.]{2,32}|[^@#:]{2,32}#\d{4})$", re.I)


def bad_name(part):
    """Why a file or folder name may not be used, or None."""
    if not part or len(part) > MOST_NAME * 2:
        return "an empty or overlong name"
    if part in (".", "..") or part.startswith("."):
        return "a hidden name"
    if part.endswith((" ", ".")):
        return "a name ending in a space or dot"
    for c in part:
        if unicodedata.category(c).startswith("C") or c in '/\\:*?"<>|':
            return "a character a folder name cannot have"
    return None


def png_ok(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16] != b"IHDR":
        return False
    w, h = struct.unpack(">II", data[16:24])
    return 0 < w <= 4096 and 0 < h <= 4096


def check_pack(kind, name):
    """The problems with packs/<kind>/<name>, as text."""
    problems = []
    where = f"packs/{kind}/{name}"
    if kind not in KINDS:
        return [f"{kind}: not a kind of pack ({', '.join(KINDS)})"]
    why = bad_name(name)
    if why or len(name) > MOST_NAME:
        return [f"{where}: the pack's name has {why or 'more than %d characters' % MOST_NAME}"]
    folder = os.path.join(PACKS, kind, name)
    files, total = [], 0
    for top, dirs, names in os.walk(folder):
        for d in dirs:
            if bad_name(d):
                problems.append(f"{where}: folder {d!r} has {bad_name(d)}")
        for n in names:
            path = os.path.join(top, n)
            rel = os.path.relpath(path, folder).replace(os.sep, "/")
            if os.path.islink(path):
                problems.append(f"{where}/{rel}: links are not allowed")
                continue
            if bad_name(n):
                problems.append(f"{where}/{rel}: {bad_name(n)}")
                continue
            ext = os.path.splitext(n)[1].lower()
            if ext not in KEPT:
                problems.append(f"{where}/{rel}: only {', '.join(sorted(KEPT))} files are allowed")
                continue
            size = os.path.getsize(path)
            total += size
            if size > MOST_FILE:
                problems.append(f"{where}/{rel}: larger than {MOST_FILE // 1048576} MB")
                continue
            data = open(path, "rb").read()
            if ext == ".png" and not png_ok(data):
                problems.append(f"{where}/{rel}: not a PNG picture (or larger than 4096x4096)")
            elif ext == ".json":
                try:
                    json.loads(data.decode("utf-8"))
                except Exception as e:
                    problems.append(f"{where}/{rel}: not valid JSON ({e})")
            elif ext in (".txt", ".md", ".csv"):
                try:
                    data.decode("utf-8")
                except UnicodeDecodeError:
                    problems.append(f"{where}/{rel}: text must be UTF-8")
            elif ext in (".ttf", ".otf") and data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
                problems.append(f"{where}/{rel}: not a font")
            files.append(rel)
    if len(files) > MOST_FILES:
        problems.append(f"{where}: more than {MOST_FILES} files")
    if total > MOST_PACK:
        problems.append(f"{where}: larger than {MOST_PACK // 1048576} MB in all")
    for need in (KINDS[kind], "pack.json", "preview.png"):
        if need not in files:
            problems.append(f"{where}: needs {need}")
    if "preview.png" in files and os.path.getsize(os.path.join(folder, "preview.png")) > MOST_PREVIEW:
        problems.append(f"{where}/preview.png: larger than 1 MB")
    if "pack.json" in files:
        try:
            info = json.load(open(os.path.join(folder, "pack.json"), encoding="utf-8"))
            for key, kind_of in (("author", str), ("github", str), ("description", str), ("version", int)):
                if not isinstance(info.get(key), kind_of):
                    problems.append(f"{where}/pack.json: needs \"{key}\" ({kind_of.__name__})")
            if isinstance(info.get("description"), str) and len(info["description"]) > 200:
                problems.append(f"{where}/pack.json: description over 200 characters")
            for key in ("author", "github", "description"):
                if isinstance(info.get(key), str) and not info[key].strip():
                    problems.append(f"{where}/pack.json: \"{key}\" is empty")
            # the gallery's own packs may go without; every other one needs both
            own = str(info.get("github", "")).lower() == OWNER.lower()
            if not (own and "discord" not in info) and not (isinstance(info.get("discord"), str) and HANDLE.match(info["discord"].strip())):
                problems.append(f"{where}/pack.json: needs \"discord\", your Discord name")
            if not (own and "thread" not in info) and not (isinstance(info.get("thread"), str) and THREAD.match(info["thread"])):
                problems.append(f"{where}/pack.json: needs \"thread\", the link to its thread on the official Discord "
                                f"(https://discord.com/channels/{DISCORD_SERVER}/...)")
        except Exception:
            pass
    return problems


def all_packs():
    for kind in sorted(os.listdir(PACKS)):
        if not os.path.isdir(os.path.join(PACKS, kind)):
            continue
        for name in sorted(os.listdir(os.path.join(PACKS, kind))):
            if os.path.isdir(os.path.join(PACKS, kind, name)):
                yield kind, name


def check():
    problems = []
    for kind in os.listdir(PACKS):
        if kind not in KINDS:
            problems.append(f"packs/{kind}: not a kind of pack ({', '.join(KINDS)})")
    for kind, name in all_packs():
        problems += check_pack(kind, name)
    return problems


def check_pr(changed_file, login, association, base_dir):
    """One pack a submission, and a pack already in the gallery changed only by its author."""
    changed = [l.strip() for l in open(changed_file, encoding="utf-8") if l.strip()]
    if association in MAINTAINERS:
        return []
    packs = set()
    for path in changed:
        parts = path.split("/")
        if len(parts) < 4 or parts[0] != "packs":
            return [f"{path}: a submission may only change files inside packs/<kind>/<pack name>/"]
        packs.add((parts[1], parts[2]))
    if len(packs) != 1:
        return [f"Only one pack can be submitted at a time; this changes {len(packs)}: "
                + ", ".join(f"{k}/{n}" for k, n in sorted(packs))]
    kind, name = packs.pop()
    try:
        info = json.load(open(os.path.join(PACKS, kind, name, "pack.json"), encoding="utf-8"))
    except Exception:
        info = {}
    if info and str(info.get("github", "")).lower() != login.lower():
        return [f"packs/{kind}/{name}/pack.json: \"github\" must be your own GitHub name, {login}"]
    if info.get("pinned"):
        return [f"packs/{kind}/{name}/pack.json: \"pinned\" is for the gallery's own packs"]
    before = os.path.join(base_dir, "packs", kind, name, "pack.json")
    if os.path.isfile(before):
        try:
            owner = json.load(open(before, encoding="utf-8")).get("github", "")
        except Exception:
            owner = ""
        if owner.lower() != login.lower():
            return [f"packs/{kind}/{name} is {owner or 'someone else'}'s pack: only its author can change it. "
                    "Give yours a name of its own."]
    return []


def updated(folder):
    """When the pack last changed (its last commit's time; now, out of git)."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%ct", "--", folder], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        return int(out) if out else 0
    except Exception:
        return 0


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def catalog():
    packs = []
    for kind, name in all_packs():
        if check_pack(kind, name):
            continue
        folder = os.path.join(PACKS, kind, name)
        info = json.load(open(os.path.join(folder, "pack.json"), encoding="utf-8"))
        files = []
        for top, _, names in os.walk(folder):
            for n in sorted(names):
                rel = os.path.relpath(os.path.join(top, n), folder).replace(os.sep, "/")
                if rel in ("pack.json", "preview.png"):
                    continue
                files.append({"path": rel, "size": os.path.getsize(os.path.join(top, n)),
                              "sha256": sha256(os.path.join(top, n))})
        entry = {"kind": kind, "name": name, "author": info["author"], "github": info["github"],
                 "description": info["description"], "version": info["version"], "updated": updated(folder),
                 "preview": {"path": "preview.png", "sha256": sha256(os.path.join(folder, "preview.png"))},
                 "files": sorted(files, key=lambda f: f["path"])}
        # the gallery's own packs listed first in their kind (the owner's, 2026-12-04: SOAui)
        if isinstance(info.get("thread"), str) and THREAD.match(info["thread"]):
            entry["thread"] = info["thread"]
        if info.get("pinned") is True and info["github"].lower() == OWNER.lower():
            entry["pinned"] = True
        if kind == "Con Circle":
            manifest = json.load(open(os.path.join(folder, KINDS[kind]), encoding="utf-8"))
            entry["ground"] = manifest.get("ground") is True
        packs.append(entry)
    return {"format": 1, "packs": packs}


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "check":
        found = check()
    elif what == "check-pr":
        found = check_pr(*sys.argv[2:6])
        if not found:
            found = check()
    elif what == "catalog":
        json.dump(catalog(), sys.stdout, indent=1, ensure_ascii=False)
        sys.stdout.write("\n")
        sys.exit(0)
    else:
        print(__doc__)
        sys.exit(2)
    for p in found:
        print("::error::" + p if os.environ.get("GITHUB_ACTIONS") else p)
    print(f"{len(found)} problem(s)" if found else "All good.")
    sys.exit(1 if found else 0)
