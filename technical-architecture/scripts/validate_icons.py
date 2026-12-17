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
        return None if data.startswith(PNG_MAGIC) else "not a PNG (saved an error page?)"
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


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="*", default=["."])
    ap.add_argument("--ground", choices=("light", "dark"), default="dark",
                    help="the figure's background. On 'light', white-only line art fails; on "
                         "'dark' it is correct. The bundled examples are dark.")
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
    if problems:
        print("\n%d of %d icons are unusable; not proposing a change." % (len(problems), len(files)))
        return 1
    print("all icons parse and all are legible on a %s ground" % ground)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
