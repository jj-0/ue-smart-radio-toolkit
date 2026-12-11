# check_changes.py: checks the provenance record in changes/ against the released zips and the upstream originals: every file of the three package zips has a row, every row's file is in its zip, every unchanged upstream file equals its original, and every diff turns its original into the published file
"""
    python check_changes.py --work <folder> [--local <folder>]... [--git <name>=<clone>]... [--offline]

Reads changes/MANIFEST.tsv (one row per file of the three package zips and one row per package of
source/toolkit/Cargo.lock) and changes/SOURCES.tsv (the changed upstream source files that are compiled into a program
and not shipped as files). The three package zips are files of the GitHub Release v1.0; download them into release/
first. The upstream originals are named in deps_changes.json; each is taken from a --local folder (an archive or file
found by name and checked by SHA-256), from a --git clone, or downloaded from its address. The firmware image is
taken as build_patches.py takes it (release/baby_9.0.2_r17160.bin when present, else out of the published zip).
--offline never downloads or fetches: an original that is not at hand fails its check. After
`fetch_all.py --cache <folder>`, `--cache <folder>` alone gives every original.

Checks, one line each:
  ZIP       the file of a row is in its zip with the row's SHA-256                        (every row is accounted for)
  COVER     every file of the three zips and every Cargo.lock package has a row
  UPSTREAM  an `upstream` row's SHA-256 equals its original's
  DIFF      a diff applied to its original gives the published file exactly
  BUILT     a `built` row names a build script or build instructions that exist in this repository
  RECORD    an author's release archive matches the author's own published record of it
Ends with RESULT: <passed> of <checks> pass. Exit code 0 only when all pass.
"""
import difflib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import zipfile

import common

HERE = common.HERE
REPO = common.REPO
CHANGES = os.path.join(REPO, "changes")
ZIPS = ["standaloneradioapps-1.0.14.zip", "wifi-2.2.1.383_hf.zip", "kernel-1.0.7.zip"]
COLUMNS = ["package", "path", "sha256", "kind", "component", "version", "origin", "original", "diff"]
SOURCE_COLUMNS = ["program", "file", "eol", "component", "version", "origin", "original", "diff"]


# ---------------------------------------------------------------- diffs
class PatchError(Exception):
    pass


def lines_of(data):
    """The lines of a file, each with its line end; the last one without, when the file does not end in one."""
    parts = data.split(b"\n")
    out = [p + b"\n" for p in parts[:-1]]
    if parts[-1]:
        out.append(parts[-1])
    return out


def _emit(prefix, line):
    return prefix + line if line.endswith(b"\n") else prefix + line + b"\n\\ No newline at end of file\n"


def make_diff(old, new, old_name, new_name, context=3):
    """A unified diff from old to new (bytes, exact); empty when they are equal."""
    a, b = lines_of(old), lines_of(new)
    out = []
    for group in difflib.SequenceMatcher(None, a, b, autojunk=False).get_grouped_opcodes(context):
        i1, i2, j1, j2 = group[0][1], group[-1][2], group[0][3], group[-1][4]

        def rng(start, length):
            if length == 0:
                return "%d,0" % start
            return "%d" % (start + 1) if length == 1 else "%d,%d" % (start + 1, length)
        out.append(("@@ -%s +%s @@\n" % (rng(i1, i2 - i1), rng(j1, j2 - j1))).encode())
        for tag, x1, x2, y1, y2 in group:
            if tag == "equal":
                out += [_emit(b" ", ln) for ln in a[x1:x2]]
            else:
                out += [_emit(b"-", ln) for ln in a[x1:x2]] + [_emit(b"+", ln) for ln in b[y1:y2]]
    if not out:
        return b""
    return ("--- %s\n+++ %s\n" % (old_name, new_name)).encode("utf-8") + b"".join(out)


HUNK = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def parse_patch(data):
    """[{old, new, new_date, hunks}] of a patch in unified form; text outside the file sections is ignored."""
    raw = data.split(b"\n")
    files, i = [], 0
    while i < len(raw):
        if raw[i].startswith(b"--- ") and i + 1 < len(raw) and raw[i + 1].startswith(b"+++ "):
            def name(h):
                parts = h[4:].rstrip(b"\r").split(b"\t", 1)
                if len(parts) == 1:          # "name  date" with spaces, as some tools write it
                    m = re.match(rb"^(.*?)\s+(\d{4}-\d\d-\d\d[ T].*)$", parts[0])
                    parts = [m.group(1), m.group(2)] if m else parts
                return parts[0].decode("utf-8"), (parts[1].decode("utf-8", "replace") if len(parts) > 1 else "")
            (old, _od), (new, nd) = name(raw[i]), name(raw[i + 1])
            fp = {"old": old, "new": new, "new_date": nd, "hunks": []}
            files.append(fp)
            i += 2
            while i < len(raw):
                m = HUNK.match(raw[i])
                if not m:
                    break
                os_, ol = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
                nl = int(m.group(4) if m.group(4) is not None else 1)
                i += 1
                body, need_old, need_new = [], ol, nl
                while need_old > 0 or need_new > 0:
                    if i >= len(raw):
                        raise PatchError("%s: a hunk ends early" % new)
                    ln = raw[i]
                    tag, text = (ln[:1], ln[1:]) if ln else (b" ", b"")
                    if tag not in (b" ", b"-", b"+"):
                        raise PatchError("%s: unexpected line in a hunk: %r" % (new, ln[:60]))
                    body.append([tag, text + b"\n"])
                    need_old -= tag != b"+"
                    need_new -= tag != b"-"
                    i += 1
                    if i < len(raw) and raw[i].startswith(b"\\ "):
                        body[-1][1] = body[-1][1][:-1]
                        i += 1
                fp["hunks"].append((os_, ol, [tuple(x) for x in body]))
            continue
        i += 1
    return files


def apply_hunks(old, hunks, name="", offsets=False, fuzz=0):
    """What the hunks make of old. Context and removed lines must match exactly at the stated place; with offsets a hunk
    may stand elsewhere; with fuzz (as GNU patch) up to that many outer context lines may be left unmatched."""
    a = lines_of(old)
    out, pos, delta = [], 0, 0
    for os_, ol, body in hunks:
        stated = (os_ - 1 if ol else os_)
        done = False
        for f in range(fuzz + 1):
            lead = 0
            while lead < len(body) and body[lead][0] == b" ":
                lead += 1
            trail = 0
            while trail < len(body) - lead and body[len(body) - 1 - trail][0] == b" ":
                trail += 1
            cut_l, cut_t = min(f, lead), min(f, trail)
            part = body[cut_l:len(body) - cut_t]
            want = [t for tag, t in part if tag != b"+"]
            start = stated + delta + cut_l
            cands = [start] + ([c for d in range(1, len(a) + 1) for c in (start - d, start + d)] if offsets or f else [])
            for c in cands:
                if pos <= c and c + len(want) <= len(a) and a[c:c + len(want)] == want:
                    delta += c - cut_l - stated
                    out += a[pos:c] + [t for tag, t in part if tag != b"-"]
                    pos = c + len(want)
                    done = True
                    break
            if done:
                break
        if not done:
            raise PatchError("%s: the hunk at line %d does not match" % (name, os_))
    return b"".join(out + a[pos:])


def apply_patch_to_tree(tree, patch, strip, prefix="", fuzz=0):
    """Applies every file section of a patch to {path: bytes}, the way patch -p<strip> picks the file."""
    for fp in parse_patch(patch):
        names = [prefix + "/".join(n.split("/")[strip:]) for n in (fp["old"], fp["new"])]
        target = names[0] if names[0] in tree else names[1]
        new = apply_hunks(tree.get(target, b""), fp["hunks"], target, offsets=bool(fuzz), fuzz=fuzz)
        if not new and fp["new_date"].startswith(("1969-12-31", "1970-01-01")):
            tree.pop(target, None)
        else:
            tree[target] = new


def apply_diff_file(original, diff_bytes, name):
    files = parse_patch(diff_bytes)
    if len(files) != 1:
        raise PatchError("%s: %d file sections, expected 1" % (name, len(files)))
    return apply_hunks(original, files[0]["hunks"], name)


def crlf(data):
    return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


# ---------------------------------------------------------------- the originals
class Missing(Exception):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Originals:
    def __init__(self, opts):
        self.opts = opts
        self.offline = "--offline" in opts["words"]
        with open(os.path.join(HERE, "deps_changes.json"), encoding="utf-8") as f:
            self.deps = {d["name"]: d for d in json.load(f)}
        self.cache = {}
        self.index = None

    def find(self, filename):
        """Files of that name in the --local folders and the cache (indexed once; the cache as fetch_all.py fills it)."""
        if self.index is None:
            self.index = {}
            for folder in self.opts["local"] + [self.opts["cache"]]:
                for base, dirs, names in os.walk(folder):
                    if folder == self.opts["cache"]:
                        dirs[:] = [d for d in dirs if not d.endswith(".git") and d != "cargo-home"]
                    for n in names:
                        self.index.setdefault(n, []).append(os.path.join(base, n))
        return self.index.get(filename, [])

    def dep(self, name):
        if name not in self.deps:
            raise Missing("no component %s in deps_changes.json" % name)
        return self.deps[name]

    def _file(self, d):
        """A single file (an archive, an image, a source file): in a --local folder, or downloaded."""
        key = ("file", d["name"])
        if key in self.cache:
            return self.cache[key]
        if d.get("archive_file"):           # an image published inside a zip
            import build_patches
            try:
                path = build_patches.firmware_image(d, self.opts, download=not self.offline)
            except common.Failed as e:
                raise Missing("%s: %s" % (d["name"], e))
            self.cache[key] = path
            return path
        path = None
        filename = d.get("file") or (d["url"].rsplit("/", 1)[1] if d.get("url", "").rsplit("/", 1)[-1] else None)
        if path is None and filename:
            for cand in self.find(filename):
                if common.sha256(cand) == d["sha256"]:
                    path = cand
                    break
        if path is None:
            if self.offline or not d.get("download"):
                raise Missing("%s: %s not found with SHA-256 %s" % (d["name"], filename, d["sha256"][:16]))
            path = common.fetch({"name": d["name"], "kind": "archive", "url": d["url"], "sha256": d["sha256"]}, self.opts)
        self.cache[key] = path
        return path

    def _git(self, d):
        repo = self.opts["git"].get(d["name"]) or os.path.join(self.opts["cache"], d["name"] + ".git")
        if not os.path.isdir(repo):
            if self.offline:
                raise Missing("%s: no clone given (--git %s=<clone>)" % (d["name"], d["name"]))
            common.fetch(d, self.opts)
        return repo

    def git_blob(self, d, commit, path):
        repo = self._git(d)
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1") if self.offline else None
        p = subprocess.run(["git", "-C", repo, "cat-file", "blob", "%s:%s" % (commit, path)], capture_output=True,
                           env=env)
        if p.returncode:
            if not self.offline:
                subprocess.run(["git", "-C", repo, "fetch", "--quiet", d["url"], commit], capture_output=True)
                p = subprocess.run(["git", "-C", repo, "cat-file", "blob", "%s:%s" % (commit, path)], capture_output=True)
            if p.returncode:
                raise Missing("%s: no %s at %s" % (d["name"], path, commit[:12]))
        return p.stdout

    def _members(self, d):
        """{path: bytes} of an archive (tar or zip), the top folder taken off when "strip" is set."""
        key = ("members", d["name"])
        if key not in self.cache:
            path = self._file(d)
            out, strip = {}, d.get("strip")
            if path.endswith(".zip") or d.get("format") == "zip":
                with zipfile.ZipFile(path) as z:
                    for i in z.infolist():
                        if not i.is_dir():
                            out[i.filename] = z.read(i)
            else:
                want = set(d.get("members", []))
                with tarfile.open(path) as t:
                    for m in t:
                        name = m.name[len(strip) + 1:] if strip and m.name.startswith(strip + "/") else m.name
                        if m.isfile() and (not want or name in want):
                            out[name] = t.extractfile(m).read()
                            if want and want <= set(out):
                                break
            self.cache[key] = out
        return self.cache[key]

    def _cramfs(self, d):
        key = ("cramfs", d["name"])
        if key not in self.cache:
            import build_patches
            with zipfile.ZipFile(self._file(d)) as z:
                self.cache[key] = (build_patches.Cramfs(z.read("root.cramfs")), {n: z.read(n) for n in z.namelist()
                                                                                 if n != "root.cramfs"})
        return self.cache[key]

    def get(self, component, version, path):
        """The bytes of one original."""
        d = self.dep(component)
        kind = d["kind"]
        if kind == "image":
            fs, members = self._cramfs(d)
            if path.startswith("/"):
                try:
                    return fs.read(path[1:])
                except common.Failed as e:
                    raise Missing("%s: %s" % (component, e))
            if path == "zImage/IKCONFIG":
                image = members["zImage"]
                at = image.find(b"IKCFG_ST")
                if at < 0:
                    raise Missing("no embedded configuration in zImage")
                return zlib_gunzip(image[at + 8:])
            return members[path]
        if kind == "git":
            return self.git_blob(d, version, path)
        if kind in ("archive", "zip"):
            m = self._members(d)
            if path not in m:
                raise Missing("%s: no %s" % (component, path))
            return m[path]
        if kind == "file":
            want = d["files"][path]
            for cand in self.find(path.rsplit("/", 1)[-1]):
                if common.sha256(cand) == want:
                    with open(cand, "rb") as f:
                        return f.read()
            for alt in d.get("same_bytes_in", []):
                try:
                    data = self.get(alt["component"], alt.get("version", ""), alt["path"])
                except Missing:
                    continue
                if sha(data) == want:
                    return data
            raise Missing("%s: %s with SHA-256 %s not at hand" % (component, path, want[:16]))
        if kind == "crates":
            for cand in self.find(path):
                with open(cand, "rb") as f:
                    data = f.read()
                if sha(data) == version:
                    return data
            raise Missing("crate %s with SHA-256 %s not in a --local folder (crates.io: %s<name>/%s)" % (
                path, version[:16], d["url"], path))
        raise Missing("unknown kind %s" % kind)


def zlib_gunzip(data):
    import zlib
    return zlib.decompressobj(31).decompress(data)


# ---------------------------------------------------------------- the record
def read_tsv(path, columns):
    rows = []
    with open(path, encoding="utf-8", newline="\n") as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            cells = line.split("\t")
            if cells == columns:
                continue
            if len(cells) != len(columns):
                raise common.Failed("%s line %d: %d cells, expected %d" % (os.path.basename(path), n, len(cells),
                                                                            len(columns)))
            rows.append(dict(zip(columns, cells)))
    return rows


RELEASE_PAGE = "https://github.com/HieronymusFox/ue-smart-radio-toolkit/releases/tag/v1.0"


def zip_contents():
    missing = [z for z in ZIPS if not os.path.isfile(os.path.join(REPO, "release", z))]
    if missing:
        raise common.Failed("release/ lacks %s: download %s from %s into release/" % (
            ", ".join(missing), "it" if len(missing) == 1 else "them", RELEASE_PAGE))
    out = {}
    for z in ZIPS:
        with zipfile.ZipFile(os.path.join(REPO, "release", z)) as f:
            top = z[:-4] + "/"
            for i in f.infolist():
                if not i.is_dir():
                    out[(z[:-4], i.filename[len(top):])] = f.read(i)
    return out


def cargo_lock():
    text = open(os.path.join(REPO, "source", "toolkit", "Cargo.lock"), encoding="utf-8").read()
    out = []
    for block in text.split("[[package]]")[1:]:
        get = lambda k: (re.search(r'^%s = "([^"]*)"' % k, block, re.M) or [None, None])[1]
        out.append((get("name"), get("version"), get("source"), get("checksum")))
    return out


def driver_tree(orig):
    """The driver source the Wi-Fi package ships, rebuilt: the AR6kSDK build 83 archive, the recipe's patches in the
    order of its SRC_URI (with GNU patch's default fuzz, as the firmware's build applied them), then
    ar6000-changes.patch."""
    sdk = orig.dep("atheros-ar6k-sdk-83")
    tree = {"AR6kSDK.build_sw.83/" + k: v for k, v in orig._members(sdk).items()}
    so = orig.dep("squeezeos")
    base = "poky/meta-squeezeos/packages/atheros/"
    bb = orig.git_blob(so, so["commit"], base + "atheros-ar6-module-src_1.1.bb").decode()
    dv = re.search(r'^DV = "([^"]+)"', bb, re.M).group(1)
    for p in [x.replace("${DV}", dv) for x in re.findall(r"file://([^ ;\\]+\.patch);patch=1", bb)]:
        try:
            data = orig.git_blob(so, so["commit"], base + "atheros-ar6-module-src-1.1/" + p)
        except Missing:
            data = orig.git_blob(so, so["commit"], base + "files/" + p)
        apply_patch_to_tree(tree, data, 1, "AR6kSDK.build_sw.83/", fuzz=2)
    with open(os.path.join(REPO, "source", "wifi", "source", "driver", "ar6000-changes.patch"), "rb") as f:
        apply_patch_to_tree(tree, f.read(), 1)
    return {k[len("AR6kSDK.build_sw.83/"):]: v for k, v in tree.items()}


def airplay_sources(orig, work):
    """raop_server.c, raop_server.h, raop_streamer.c, cross_net.c and mdnsd.c as build_airplay.py makes them."""
    import shutil
    import build_airplay
    gen = os.path.join(work, "changes_airplay")
    if os.path.isdir(gen):
        shutil.rmtree(gen)
    lib = orig.dep("libraop")
    os.makedirs(gen)
    for n in ("raop_server.c", "raop_server.h", "raop_streamer.c"):
        with open(os.path.join(gen, n), "wb") as f:
            f.write(orig.git_blob(lib, lib["commit"], "src/" + n))
    patch = os.path.join(REPO, "source", "apps", "helpers", "airplay", "src", "libraop_uesr.patch")
    p = subprocess.run(["git", "apply", "--ignore-whitespace", patch], cwd=gen, capture_output=True, text=True)
    if p.returncode:
        raise Missing("libraop_uesr.patch does not apply: " + p.stderr[-300:])
    build_airplay.replace_in(os.path.join(gen, "raop_streamer.c"), build_airplay.STREAMER_FIX, "raop_streamer.c")
    build_airplay.replace_in(os.path.join(gen, "raop_server.c"), build_airplay.SERVER_FIX, "raop_server.c")
    for dep, src, fixes in (("crosstools", "src/cross_net.c", build_airplay.CROSSNET_FIX),
                            ("mdnssvc", "mdnsd.c", build_airplay.MDNS_FIX)):
        d = orig.dep(dep)
        path = os.path.join(gen, src.rsplit("/", 1)[-1])
        with open(path, "wb") as f:
            f.write(orig.git_blob(d, d["commit"], src))
        build_airplay.replace_in(path, fixes, src)
    out = {}
    for n in os.listdir(gen):
        with open(os.path.join(gen, n), "rb") as f:
            out["build_airplay.py:" + n] = f.read()
    return out


# ---------------------------------------------------------------- checks
def main(opts):
    orig = Originals(opts)
    results = []

    def check(kind, ok, text):
        results.append(ok)
        common.say("%-8s %-4s %s" % (kind, "ok" if ok else "FAIL", text))

    rows = read_tsv(os.path.join(CHANGES, "MANIFEST.tsv"), COLUMNS)
    sources = read_tsv(os.path.join(CHANGES, "SOURCES.tsv"), SOURCE_COLUMNS)
    files = zip_contents()
    lock = cargo_lock()
    with open(os.path.join(HERE, "expected.sha256"), encoding="ascii") as f:
        expected = {ln.split()[0] for ln in f if ln.strip()}
    driver = None

    # RECORD: the author's archives against the author's own record of them
    for name in ("standalone-base-0.7.0-baby", "standalone-radio-0.9.18"):
        d = orig.dep(name)
        try:
            rec = d["record"]
            text = orig.git_blob(orig.dep(rec["git"]), rec["commit"], rec["path"]).decode("utf-8")
            data = open(orig._file(d), "rb").read()
            have = {hashlib.sha256(data).hexdigest(), hashlib.sha1(data).hexdigest()}
            ok = d["url"] in text and any(h in text for h in have) and sha(data) == d["sha256"]
            check("RECORD", ok, "%s: its address and %s are in %s at %s" % (
                d["file_name"], "SHA-256" if d["sha256"] in text else "SHA-1", rec["path"], rec["commit"][:12]))
        except (Missing, KeyError) as e:
            check("RECORD", False, "%s: %s" % (name, e))

    seen_files, seen_crates = set(), set()
    for r in rows:
        pkg, path, kind = r["package"], r["path"], r["kind"]
        label = "%s/%s" % (pkg, path)
        if pkg == "toolkit-crates":
            seen_crates.add(path)
            match = [c for c in lock if "%s-%s.crate" % (c[0], c[1]) == path or "source/toolkit/" + (c[0] or "") == path]
            if kind == "ours":
                check("ZIP", bool(match) and match[0][2] is None, "%s: a workspace member of Cargo.lock" % path)
                continue
            ok = bool(match) and match[0][3] == r["sha256"]
            check("ZIP", ok, "%s: in Cargo.lock with checksum %s" % (path, r["sha256"][:16]))
            try:
                data = orig.get("crates.io", r["sha256"], path)
                check("UPSTREAM", sha(data) == r["sha256"], "%s = %s" % (path, r["origin"]))
            except Missing as e:
                check("UPSTREAM", False, "%s: %s" % (path, e))
            continue
        seen_files.add((pkg, path))
        data = files.get((pkg, path))
        check("ZIP", data is not None and sha(data) == r["sha256"], "%s %s" % (label, r["sha256"][:16]))
        if data is None:
            continue
        try:
            if kind == "upstream":
                o = orig.get(r["component"], r["version"], r["original"])
                check("UPSTREAM", sha(o) == sha(data), "%s = %s %s" % (label, r["component"], r["original"]))
            elif kind == "upstream-changed":
                if r["diff"].endswith("ar6000-changes.patch"):
                    if driver is None:
                        driver = driver_tree(orig)
                    rel = path.split("source/driver/", 1)[1]
                    check("DIFF", driver.get(rel) == data, "%s = %s %s + recipe patches + %s" % (
                        label, r["component"], r["original"], r["diff"]))
                elif r["diff"].startswith("replaced whole"):
                    o = orig.get(r["component"], r["version"], r["original"])
                    check("DIFF", sha(o) in r["diff"] and sha(o) != sha(data),
                          "%s replaces %s %s (%s)" % (label, r["component"], r["original"], r["diff"][:40]))
                else:
                    o = orig.get(r["component"], r["version"], r["original"])
                    with open(os.path.join(REPO, *r["diff"].split("/")), "rb") as f:
                        got = apply_diff_file(o, f.read(), r["diff"])
                    check("DIFF", got == data, "%s = %s %s + %s" % (label, r["component"], r["original"], r["diff"]))
            elif kind == "built":
                script = r["diff"].split(" ", 1)[0]
                ok = os.path.isfile(os.path.join(REPO, *script.split("/")))
                note = "the released hash in expected.sha256" if r["sha256"] in expected else "build instructions"
                check("BUILT", ok, "%s by %s (%s)" % (label, script, note))
            elif kind not in ("ours", "generated"):
                check("ZIP", False, "%s: unknown kind %s" % (label, kind))
        except (Missing, PatchError, KeyError, OSError) as e:
            check("DIFF" if kind != "upstream" else "UPSTREAM", False, "%s: %s" % (label, e))

    for key in sorted(files):
        if key not in seen_files:
            check("COVER", False, "%s/%s has no row in MANIFEST.tsv" % key)
    for name, version, source, _c in lock:
        want = "%s-%s.crate" % (name, version) if source else "source/toolkit/" + name
        if want not in seen_crates:
            check("COVER", False, "Cargo.lock package %s %s has no row" % (name, version))
    check("COVER", True, "%d zip files and %d Cargo.lock packages, %d rows" % (len(files), len(lock), len(rows)))

    # SOURCES: changed upstream files compiled into a program
    generated = None
    for s in sources:
        label = "%s <- %s" % (s["file"], s["program"])
        try:
            if s["file"].startswith("build_airplay.py:"):
                if generated is None:
                    generated = airplay_sources(orig, opts["work"])
                ours = generated[s["file"]]
            else:
                with open(os.path.join(REPO, *s["file"].split("/")), "rb") as f:
                    ours = f.read()
            if s["diff"].startswith("binary patch"):
                o = orig.get(s["component"], s["version"], s["original"])
                import build_patches
                want = build_patches.STOCK.get(s["original"].lstrip("/"))
                check("DIFF", sha(o) == want, "%s: stock %s %s (%s)" % (s["program"], s["component"], s["original"], s["diff"]))
                continue
            if s["diff"] == "-":
                o = orig.get(s["component"], s["version"], s["original"])
                check("UPSTREAM", o == ours, "%s = %s %s" % (label, s["component"], s["original"]))
                continue
            if s["diff"] == "new":
                check("ZIP", True, "%s: new file, no original" % label)
                continue
            o = orig.get(s["component"], s["version"], s["original"])
            if s["eol"] == "crlf":
                o = crlf(o)
            with open(os.path.join(REPO, *s["diff"].split("/")), "rb") as f:
                got = apply_diff_file(o, f.read(), s["diff"])
            check("DIFF", got == ours, "%s = %s %s + %s" % (label, s["component"], s["original"], s["diff"]))
        except (Missing, PatchError, KeyError, OSError) as e:
            check("DIFF", False, "%s: %s" % (label, e))

    common.say("RESULT: %d of %d pass" % (sum(results), len(results)))
    return all(results)


if __name__ == "__main__":
    sys.exit(common.main_wrapper(main))
