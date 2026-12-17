#!/usr/bin/env python3
"""Probe the icon packs that pin a version in their URL, and say whether a newer one exists.

Re-running the fetch scripts catches every source that serves "latest" — Simple Icons, the
GitHub-hosted sets, the project logos — because the bytes simply change. It cannot catch a pack
whose version is baked into the URL: that link keeps working forever, so a stale pack is silent.
Azure sat five releases behind before anyone noticed. This script is for those two.

  python3 check_icon_sources.py            report to stdout
  python3 check_icon_sources.py --stamp    also update "Checked <date>" in the reference file

Exit code is 0 whether or not an update exists; this reports, it does not gate.
"""
import argparse, datetime, os, pathlib, re, sys, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
MULTI = HERE / "fetch_icons_multicloud.sh"
REFERENCE = HERE.parent / "reference" / "icon-sources.md"
UA = {"User-Agent": "icon-drift-check (+https://github.com/techwithshadab/claude-skills)"}
TIMEOUT = 30


def _head_ok(url):
    """True if the URL exists. Falls back to a ranged GET: some CDNs refuse HEAD."""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers=dict(UA))
        if method == "GET":
            req.add_header("Range", "bytes=0-0")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.status in (200, 206)
        except urllib.error.HTTPError as e:
            if e.code in (403, 405) and method == "HEAD":
                continue          # try the ranged GET
            return False
        except Exception:
            return False
    return False


def check_azure(probe_ahead=8):
    """Azure pins Azure_Public_Service_Icons_V<N>.zip. Probe upward from the pinned N."""
    text = MULTI.read_text(encoding="utf-8")
    m = re.search(r"Azure_Public_Service_Icons_V(\d+)\.zip", text)
    if not m:
        return {"name": "Azure", "error": "no pinned version found in fetch_icons_multicloud.sh"}
    current = int(m.group(1))
    tmpl = "https://arch-center.azureedge.net/icons/Azure_Public_Service_Icons_V%d.zip"
    newest = current
    for n in range(current + 1, current + 1 + probe_ahead):
        if _head_ok(tmpl % n):
            newest = n
        # keep probing past a gap: Microsoft has skipped numbers before
    return {"name": "Azure", "current": "V%d" % current, "latest": "V%d" % newest,
            "stale": newest > current, "url": tmpl % newest if newest > current else None,
            "action": "pass the new URL as $1 to fetch_icons_multicloud.sh"}


def check_aws():
    """AWS changes its Asset-Package link per release; scrape the icons page for the current one."""
    try:
        req = urllib.request.Request("https://aws.amazon.com/architecture/icons/", headers=dict(UA))
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception as e:
        return {"name": "AWS", "error": "could not read the icons page: %s" % e}
    # AWS has used two names for this file: Asset-Package_* historically, Icon-package_MMDDYYYY.*
    # since mid-2026. Match both, so a rename does not read as "nothing published".
    links = re.findall(r'https://[^\s"\'<>]*(?:Icon-package|Asset-Package)[^\s"\'<>]*\.zip', html)
    links = [l for l in links if "PPTx" not in l and "toolkit" not in l.lower()]
    if not links:
        return {"name": "AWS", "error": "no icon package link on the page; the layout changed"}
    latest = sorted(set(links))[-1]
    pinned = re.search(r'PACK="\$\{1:-(https://[^}"]+)\}"', (HERE / "fetch_icons.sh").read_text(encoding="utf-8"))
    recorded = pinned.group(1) if pinned else os.environ.get("AWS_PACK_URL", "")
    return {"name": "AWS", "current": recorded or "(none recorded)", "latest": latest,
            "stale": latest != recorded, "url": latest,
            "action": "pass the URL as $1 to fetch_icons.sh"}


def pin_latest(results):
    """Write a newly published pack's URL back into the fetch script.

    Without this the staleness never clears. The workflow already fetches with the newer pack,
    so if the icons it selects happen to be unchanged there is no diff, the pinned default still
    says the old version, and every subsequent run reports stale and opens the same pull request
    again. Pinning turns a standing condition into a one-off change that merging resolves.
    """
    pinned = []
    for r in results:
        if not (r.get("stale") and r.get("url")):
            continue
        if r["name"] == "Azure":
            path, pat = MULTI, r"Azure_Public_Service_Icons_V\d+\.zip"
            new_val = r["url"].rsplit("/", 1)[-1]
        elif r["name"] == "AWS":
            path, pat = HERE / "fetch_icons.sh", re.escape(r["current"])
            new_val = r["url"]
        else:
            continue
        text = path.read_text(encoding="utf-8")
        updated, n = re.subn(pat, new_val, text)
        if n:
            path.write_text(updated, encoding="utf-8")
            pinned.append("%s -> %s" % (r["name"], r["latest"]))
    return pinned


def stamp_reference():
    """Move the 'Checked <date>' line forward, so the reference cannot quietly go stale."""
    if not REFERENCE.exists():
        return False
    text = REFERENCE.read_text(encoding="utf-8")
    today = datetime.date.today().strftime("%d %B %Y").lstrip("0")
    new, n = re.subn(r"(checked on \*\*)[^*]+(\*\*)", r"\g<1>%s\g<2>" % today, text, count=1)
    if n:
        REFERENCE.write_text(new, encoding="utf-8")
    return bool(n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stamp", action="store_true", help="update the Checked date in the reference")
    ap.add_argument("--pin", action="store_true",
                    help="write a newly published pack's URL back into the fetch script")
    args = ap.parse_args()

    results = [check_azure(), check_aws()]
    lines, stale = ["## Version-pinned icon packs", ""], False
    for r in results:
        if r.get("error"):
            lines.append("- **%s** — could not check: %s" % (r["name"], r["error"]))
            continue
        if r["stale"]:
            stale = True
            lines += ["- **%s** is behind. Pinned `%s`, available `%s`." % (r["name"], r["current"], r["latest"]),
                      "  - `%s`" % r["url"], "  - %s" % r["action"]]
        else:
            lines.append("- **%s** is current (`%s`)." % (r["name"], r["current"]))
    lines += ["", "_Everything else is fetched from a latest-serving source, so a content change "
                  "shows up as a diff when the fetch scripts re-run._"]
    report = "\n".join(lines)
    print(report)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(report + "\n")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write("stale=%s\n" % ("true" if stale else "false"))
            for r in results:
                if r.get("stale") and r.get("url"):
                    fh.write("%s_url=%s\n" % (r["name"].lower(), r["url"]))
            # the report, for the PR body
            fh.write("report<<EOF_REPORT\n%s\nEOF_REPORT\n" % report)

    if args.pin:
        for line in pin_latest(results):
            print("\npinned %s" % line)
    if args.stamp and stamp_reference():
        print("\nreference/icon-sources.md: Checked date moved forward")
    return 0


if __name__ == "__main__":
    sys.exit(main())
