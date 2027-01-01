"""Conservative brand-logo lookup from Simple Icons, with locally cached verified assets.

A name match is NOT proof of vendor ownership. We only use exact normalized
brand titles or explicit package-ID mappings; never fuzzy-search for a picture.
"""
from __future__ import annotations
import hashlib
import json
import re
import urllib.request
from pathlib import Path

from rundows import APP_VERSION

INDEX_URL = "https://raw.githubusercontent.com/simple-icons/simple-icons/develop/data/simple-icons.json"
SVG_BASE = "https://raw.githubusercontent.com/simple-icons/simple-icons/develop/icons/"
MAX_SVG = 110_000
MAX_INDEX = 3_000_000


def normalized(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.casefold())


def safe_key(source: str, package_id: str) -> str:
    return hashlib.sha256((source + "\0" + package_id).encode("utf-8")).hexdigest()[:24]


def index_lookup(index: list, title: str, package_id: str, explicit: dict | None = None):
    """Use only exact titles and explicitly maintained ID mappings.

    No publisher-only matches (Microsoft is not the .NET Runtime logo),
    no substring/fuzzy matches, no GitHub owner avatars masquerading as logos.
    """
    explicit = explicit or {}
    if package_id in explicit:
        return explicit[package_id]
    query = normalized(title)
    if not query or len(query) < 3:
        return None
    matches = [entry for entry in index if normalized(str(entry.get("title", ""))) == query]
    if len(matches) != 1:
        return None
    match = matches[0]
    slug = match.get("slug") or normalized(str(match.get("title", "")))
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9-]{2,100}", slug):
        return None
    return slug, "#" + str(match.get("hex", "39738a"))[:6]


def read_index(cache_dir: Path, opener=None) -> list:
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / "simple-icons-index.json"
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list): return data
        except (OSError, ValueError): pass
    opener = opener or urllib.request.urlopen
    request = urllib.request.Request(INDEX_URL, headers={"User-Agent": f"RunDows/{APP_VERSION}"})
    with opener(request, timeout=12) as response: raw = response.read(MAX_INDEX + 1)
    if len(raw) > MAX_INDEX: raise ValueError("Logo index exceeds size limit")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, list): raise ValueError("Invalid icon index")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return data


def fetch_icon(cache_dir: Path, slug: str, color: str, opener=None) -> Path:
    if not re.fullmatch(r"[a-z0-9-]{2,100}", slug): raise ValueError("Invalid icon slug")
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / (slug + ".svg")
    if dest.exists() and dest.stat().st_size > 40: return dest
    opener = opener or urllib.request.urlopen
    request = urllib.request.Request(SVG_BASE + slug + ".svg", headers={"User-Agent": f"RunDows/{APP_VERSION}"})
    with opener(request, timeout=8) as response: raw = response.read(MAX_SVG + 1)
    if len(raw) > MAX_SVG: raise ValueError("SVG exceeds size limit")
    svg = raw.decode("utf-8").strip()
    lowered = svg.lower()
    if (not svg.startswith("<svg") or "</svg>" not in lowered
            or "<script" in lowered or "<!entity" in lowered
            or "<foreignobject" in lowered or re.search(r"\bon[a-z]+\s*=", lowered)):
        raise ValueError("Invalid SVG")
    # Static official community SVG, with bounded color substitution.
    if re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        svg = svg.replace("<svg ", f'<svg fill="{color}" ', 1)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(svg, encoding="utf-8")
    tmp.replace(dest)
    return dest


def resolve_batch(cache_dir: Path, packages: list, explicit: dict | None = None, opener=None) -> int:
    """Download only unique, strictly matched marks; never block the UI thread."""
    index = read_index(cache_dir, opener)
    count = 0
    for source, package_id, title in packages:
        match = index_lookup(index, title, package_id, explicit)
        if match is None: continue
        slug, color = match
        try:
            fetch_icon(cache_dir, slug, color, opener)
            count += 1
        except (OSError, ValueError, UnicodeError):
            continue
    return count
