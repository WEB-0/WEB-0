"""Refresh only the Seoul postcard block chosen by the profile owner."""
import html
import re
from pathlib import Path

OPEN = re.compile(r"^<!-- seoul-postcard:([a-z]+) -->\r?$", re.MULTILINE)
CLOSE = re.compile(r"^<!-- /seoul-postcard -->\r?$", re.MULTILINE)


def link(label, url):
    return f'<a href="{html.escape(url, quote=True)}">{html.escape(label)}</a>'


def update_readme(path, themes, login, count, feature, mail, release, demo=False, metric="contributions"):
    path = Path(path)
    if not path.is_file():
        return
    with path.open(encoding="utf-8", newline="") as stream:
        original = stream.read()
    starts, ends = list(OPEN.finditer(original)), list(CLOSE.finditer(original))
    if not starts and not ends:
        return
    if len(starts) != 1 or len(ends) != 1 or starts[0].end() >= ends[0].start():
        raise ValueError("Expected a single paired Seoul postcard block in the README.")
    theme = starts[0][1]
    if theme not in themes:
        raise ValueError(f"Unknown postcard theme in README: {theme}")
    unit = "public merged PRs" if metric == "merged" else "contributions"
    alt = (f"{theme.capitalize()}, Seoul. {login}: {count:,} {unit} in 365 days. "
           "Each lantern is a day. Woven bands show repository language shares.")
    if demo:
        alt = "DEMO. " + alt
    image = f'<img src="./profile/{theme}.png" alt="{html.escape(alt, quote=True)}">'
    links = []
    if not demo:
        if feature:
            image = f'<a href="{html.escape(feature["url"], quote=True)}">{image}</a>'
            links.append(link(feature["nameWithOwner"], feature["url"]))
        if mail:
            label = f'{mail["repository"]["nameWithOwner"]}#{mail["number"]}'
            links.append(link(label, mail["url"]))
        if release:
            links.append(link(release["name"] + " " + release["tagName"], release["url"]))
    body = [image]
    if links:
        body += ["", " · ".join(links)]
    newline = "\r\n" if starts[0][0].endswith("\r") else "\n"
    # Include the complete marker lines in the replacement to preserve CRLF.
    card = newline.join([f"<!-- seoul-postcard:{theme} -->", "", *body, "", "<!-- /seoul-postcard -->"])
    if ends[0][0].endswith("\r"):
        card += "\r"
    result = original[:starts[0].start()] + card + original[ends[0].end():]
    if result != original:
        with path.open("w", encoding="utf-8", newline="") as stream:
            stream.write(result)
