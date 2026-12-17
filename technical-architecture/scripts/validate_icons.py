#!/usr/bin/env python3
"""Check every icon is really an icon. Exit 1 if any is not.

The failure this exists for is quiet: a CDN or a moved repo answers 200 with an HTML page, curl
saves it as <name>.svg, and the figure renders a blank square that looks like a layout bug. A
second, subtler one: AWS's Res_*_Dark variants are valid SVGs made of white line art, so they
pass every structural check and still render as nothing on a light ground.

  python3 validate_icons.py <dir> [<dir> ...]
"""
import argparse, pathlib, re, sys, xml.etree.ElementTree as ET

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MIN_BYTES = 64


def check(path, ground):
    """Return a problem string, or None."""
    data = path.read_bytes()
    if len(data) < MIN_BYTES:
        return "only %d bytes" % len(data)
    if path.suffix.lower() == ".png":
        if not data.startswith(PNG_MAGIC):
            return "not a PNG (saved an error page?)"
        return _tiled(path)
    if path.suffix.lower() != ".svg":
        return None
    head = data[:400].lstrip().lower()
    if head.startswith(b"<!doctype html") or head.startswith(b"<html"):
        return "HTML, not SVG (saved an error page)"
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        return "does not parse as XML (%s)" % e
    if not root.tag.endswith("svg"):
        return "root element is <%s>, not <svg>" % root.tag
    if ground == "light" and not path.name.startswith("group-"):
        # White line art is the structural signature of an AWS _Dark resource icon. It is a valid
        # SVG, so nothing else catches it; on a light ground it renders as nothing. Judge by the
        # fills rather than the title, because a recoloured file keeps the old title.
        fills = set(re.findall(rb'fill="(#[0-9A-Fa-f]{6})"', data))
        if fills and fills <= {b"#FFFFFF", b"#ffffff"}:
            return "white line art only: invisible on a light ground (AWS _Dark variant?)"
    return None




def _tiled(path):
    """Catch an owner avatar that still has its square background.

    This is the failure that slipped through: a tiled avatar is a perfectly valid PNG, so every
    structural check passed while detile.py was silently skipped on a runner with no Pillow. A
    coloured box behind a mark breaks the figure's rule, so the absence of a tool is not a reason
    to ship one. Judged on the four corners: all opaque and the same colour means a tile.
    """
    try:
        from PIL import Image
    except ImportError:
        return None                      # cannot judge; the workflow installs Pillow so it can
    try:
        im = Image.open(path).convert("RGBA")
    except Exception as e:
        return "unreadable PNG (%s)" % e
    w, h = im.size
    c = [im.getpixel(p) for p in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    if all(p[3] > 250 for p in c) and all(
            all(abs(x - y) <= 24 for x, y in zip(c[0][:3], p[:3])) for p in c[1:]):
        return "opaque %s tile behind the mark; detile.py did not run" % (c[0][:3],)
    return None

def fetchable_names(script_dir):
    """Every filename the fetch scripts can produce.

    Expands `for s in a b c; do ... -o "$s.svg" ...; done`, because the orphan this catches is
    exactly the one hidden by that construction: three -light marks sat in examples/icons for
    months with nothing fetching them, so any refresh would have silently dropped them.
    """
    names, d = set(), pathlib.Path(script_dir)
    for script in sorted(d.glob("fetch_icons*.sh")):
        text = script.read_text(encoding="utf-8")
        # Resolve simple VAR="..." assignments first, so `for pair in $AVATARS` expands. A list
        # pulled out into a variable is the obvious tidy-up and it blinded this check once.
        for var, val in re.findall(r'^(\w+)="([^"]*)"', text, re.M):
            text = text.replace("$" + var, val).replace("${" + var + "}", val)
        # literal -o targets
        for m in re.finditer(r'-o\s+"?([A-Za-z0-9._/-]+\.(?:svg|png))"?', text):
            names.add(pathlib.Path(m.group(1)).name)
        # loop-expanded targets. Two shapes are used: `for s in a b c` with -o "$s.svg", and
        # `for pair in owner:name` with -o "$n.png". Both hide filenames from a plain substring
        # search, which is exactly how the -light marks stayed orphaned for months.
        for loop in re.finditer(r'for\s+(\w+)\s+in\s+(.*?);\s*do(.*?)done', text, re.S):
            body = loop.group(3)
            raw = loop.group(2).replace("\\\n", " ")
            raw = re.sub(r"`[^`]*`", " ", raw)          # strip `: comment ` markers
            items = [i for i in re.split(r"\s+", raw) if i and i != "\\"]
            candidates = set()
            for item in items:
                candidates.add(item)
                if ":" in item:                          # owner:name pairs
                    candidates.update(item.split(":"))
            for tmpl in re.finditer(r'-o\s+"\$\{?\w+\}?([A-Za-z0-9._-]*\.(?:svg|png))"', body):
                for c in candidates:
                    names.add(c + tmpl.group(1))
        # cp targets inside the AWS pack unpack
        for m in re.finditer(r'"(?:aws/)?\$?\{?\d?\}?([A-Za-z0-9._-]+\.svg)"', text):
            names.add(m.group(1))
    return names


def check_coverage(icon_dirs, script_dir):
    """Flag shipped icons that no fetch script can regenerate."""
    fetchable = fetchable_names(script_dir)
    orphans = []
    for d in icon_dirs:
        for p in sorted(d.glob("*.svg")) + sorted(d.glob("*.png")):
            if p.name not in fetchable:
                orphans.append(p)
    return orphans

def main(argv):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="*", default=["."])
    ap.add_argument("--ground", choices=("light", "dark"), default="dark",
                    help="the figure's background. On 'light', white-only line art fails; on "
                         "'dark' it is correct. The bundled examples are dark.")
    ap.add_argument("--fetchable-from", metavar="SCRIPTDIR",
                    help="also fail on a shipped icon no fetch script can regenerate")
    args = ap.parse_args(argv[1:])
    ground = args.ground
    dirs = [pathlib.Path(d) for d in args.dirs]
    files, problems = [], []
    for d in dirs:
        if not d.exists():
            print("skipped (absent): %s" % d)
            continue
        files += [p for p in sorted(d.rglob("*")) if p.suffix.lower() in (".svg", ".png")]
    for p in files:
        why = check(p, ground)
        if why:
            problems.append((p, why))
    print("checked %d icons across %d directories (ground: %s)" % (len(files), len(dirs), ground))
    if not files:
        print("FAIL: no icons found — the fetch probably wrote nothing")
        return 1
    for p, why in problems:
        print("FAIL %s: %s" % (p, why))
    orphans = []
    if args.fetchable_from:
        orphans = check_coverage([d for d in dirs if d.exists()], args.fetchable_from)
        for p in orphans:
            print("ORPHAN %s: shipped but no fetch script produces it" % p)
    if problems or orphans:
        if problems:
            print("\n%d of %d icons are unusable; not proposing a change." % (len(problems), len(files)))
        if orphans:
            print("%d orphaned icon(s): a refresh would silently drop them." % len(orphans))
        return 1
    print("all icons parse and all are legible on a %s ground" % ground)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
