"""Bundle the docs site into one plain-text file for LLM and answer engines.

`docs/llms.txt` is the short index (hand-maintained). `docs/llms-full.txt` is every
docs page flattened to Markdown, so a model that fetches a single URL gets the whole
documentation without parsing HTML or chasing five links.

    python tools/build_llms.py
"""

from __future__ import annotations

import pathlib
import re
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BASE = "https://chenqs.github.io/pc28-api/"
PAGES = ("index.html", "api.html", "algorithm.html", "statistics.html", "dataset.html")

HEADER = """# PC28 Data — full documentation

> Canadian PC28 (加拿大28) draw data: a dataset of 144,000+ draws derived from BCLC
> Keno, a free JSON API with 12 keyless endpoints (pc2f.cc), and a dependency-free
> Python reference implementation of the derivation algorithm.
>
> Source: {base} · Repository: https://github.com/ChenQs/pc28-api · License: MIT
""".format(base=BASE)


class Flatten(HTMLParser):
    """HTML from <main> to Markdown-ish plain text. Good enough to read, not a renderer."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.pre = 0
        self.skip = 0
        self.heading = 0

    def handle_starttag(self, tag: str, attrs: object) -> None:
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "pre":
            self.pre += 1
            self.out.append("\n\n```\n")
        elif tag in ("h1", "h2", "h3", "h4"):
            self.heading = int(tag[1])
            self.out.append("\n\n" + "#" * self.heading + " ")
        elif tag == "p":
            self.out.append("\n\n")
        elif tag == "li":
            self.out.append("\n- ")
        elif tag == "br":
            self.out.append("\n")
        elif tag == "tr":
            self.out.append("\n|")
        elif tag in ("td", "th"):
            self.out.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag == "pre":
            self.pre = max(0, self.pre - 1)
            self.out.append("\n```\n")
        elif tag in ("h1", "h2", "h3", "h4"):
            self.heading = 0
            self.out.append("\n")
        elif tag == "p":
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" |")
        elif tag == "tr":
            self.out.append("\n")

    def handle_data(self, data: str) -> None:
        if self.skip:
            return
        if self.pre:
            self.out.append(data)
        elif self.heading:
            self.out.append(re.sub(r"\s+", " ", data).strip())
        else:
            text = re.sub(r"\s+", " ", data)
            if text.strip():
                self.out.append(text)


def flatten(page: pathlib.Path) -> str:
    html = page.read_text(encoding="utf-8")
    m = re.search(r"<main>(.*?)</main>", html, re.S)
    body = m.group(1) if m else html
    # 页脚（数据来源链接）在 <main> 里，但每页都一样，llms-full 里只留一次。
    body = re.sub(r"<footer>.*?</footer>", "", body, flags=re.S)

    parser = Flatten()
    parser.feed(body)
    parser.close()
    text = "".join(parser.out)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{2,}\|", "\n|", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def main() -> int:
    parts = [HEADER]
    for name in PAGES:
        parts.append("\n\n---\n\n" + flatten(DOCS / name))
    parts.append(
        "\n\n---\n\n"
        "## Where the data lives\n\n"
        "- Live query interface: https://pc2f.cc/\n"
        "- Endpoint index (JSON): https://pc2f.cc/api\n"
        "- OpenAPI 3.1 spec: https://github.com/ChenQs/pc28-api/blob/main/openapi.yaml\n"
        "- Client library: https://github.com/ChenQs/pc28-api\n"
        "- Short index for LLMs: " + BASE + "llms.txt\n"
    )
    out = DOCS / "llms-full.txt"
    out.write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
