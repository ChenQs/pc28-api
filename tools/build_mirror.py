"""Build a self-canonical copy of the docs site for an alternate host.

The primary copy is published on GitHub Pages. Mirroring it byte-for-byte on a
second domain would make one of the two a duplicate of the other, and a
canonical tag pointing at the first would keep the second out of the index. This
rewrites the canonical URL and sitemap so each host stands on its own.

    python tools/build_mirror.py https://pc28-data.surge.sh dist-surge
"""

import pathlib
import re
import shutil
import sys

PRIMARY = "https://chenqs.github.io/pc28-api"


def build(base_url, out_dir):
    base_url = base_url.rstrip("/")
    src = pathlib.Path(__file__).resolve().parent.parent / "docs"
    out = pathlib.Path(out_dir)

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(src, out, ignore=shutil.ignore_patterns(".surge", "CNAME"))

    for page in sorted(out.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        text = text.replace(PRIMARY, base_url)
        page.write_text(text, encoding="utf-8")

    sitemap = out / "sitemap.xml"
    if sitemap.exists():
        text = sitemap.read_text(encoding="utf-8").replace(PRIMARY, base_url)
        sitemap.write_text(text, encoding="utf-8")

    robots = out / "robots.txt"
    if robots.exists():
        text = robots.read_text(encoding="utf-8").replace(PRIMARY, base_url)
        robots.write_text(text, encoding="utf-8")

    # Surge writes this on publish; leaving it in the tree pollutes the repo.
    stale = out / "CNAME"
    if stale.exists():
        stale.unlink()

    return out


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    base_url, out_dir = sys.argv[1], sys.argv[2]
    out = build(base_url, out_dir)
    pages = len(list(out.glob("*.html")))
    print(f"built {out} for {base_url}: {pages} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
