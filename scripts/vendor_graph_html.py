"""Inline vis-network into a graphify HTML export.

Usage:
    curl -sSL https://unpkg.com/vis-network@9.1.6/standalone/umd/vis-network.min.js -o /tmp/vis.js
    python3 scripts/vendor_graph_html.py graphify-out/graph.html /tmp/vis.js

Re-run this after every `graphify export html`, which regenerates the CDN link.


The export links the library from unpkg with an `integrity` + `crossorigin`
pair. That is fine over http(s) with a live connection, and it fails in exactly
the situation this file is designed for: double-clicking it. A `file://` page has
a null origin, SRI requires CORS, and the browser refuses to run the script — so
`vis` is never defined and every later reference (`network`) cascades.

Inlining costs ~700KB in a file that is already 1.7MB and removes the dependency
entirely: no CDN, no SRI, no network, works offline and from file://.
"""
import re
import sys
from pathlib import Path

html_path = Path(sys.argv[1])
lib_path = Path(sys.argv[2])

html = html_path.read_text(encoding="utf-8")
if "VENDORED vis-network" in html:
    print("already vendored - nothing to do")
    raise SystemExit(0)

pattern = re.compile(
    r'<script src="https://unpkg\.com/vis-network[^"]*"\s*'
    r'integrity="[^"]*"\s*crossorigin="anonymous"></script>',
    re.S,
)
if not pattern.search(html):
    print("ERROR: could not find the vis-network script tag - export format changed?")
    raise SystemExit(1)

lib = lib_path.read_text(encoding="utf-8")
# A literal </script> inside the library text would close the tag early.
lib = lib.replace("</script>", "<\\/script>")
inlined = f"<!-- VENDORED vis-network 9.1.6 -->\n<script>\n{lib}\n</script>"

html_path.write_text(pattern.sub(lambda _: inlined, html, count=1), encoding="utf-8")
print(f"vendored {len(lib):,} chars - {html_path} is now self-contained")
