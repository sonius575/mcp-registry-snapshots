#!/usr/bin/env python3
"""
Export every server in the official MCP Registry to CSV.

Writes one row per address:
  - one row for each remote endpoint URL a server advertises (address_kind = remote)
  - one row for each installable package, for servers you run locally (address_kind = package)
  - one row with blank address fields if a server lists neither (address_kind = none)

The registry writes domains backwards (ac.colleague/meeting-polls). The CSV puts them
the right way round (colleague.ac/meeting-polls). Names stay unique, so rows for the
same server can be grouped by name.

Uses only the Python standard library. Python 3.8 or later.

Usage:
  python3 export_mcp_registry.py                      # latest versions -> mcp_servers_<UTC date and time>.csv
  python3 export_mcp_registry.py -o servers.csv       # use this exact filename, no date added
  python3 export_mcp_registry.py --all-versions       # every published version, not just the latest
  python3 export_mcp_registry.py --remote-only        # only rows that have a remote URL
  python3 export_mcp_registry.py --include-deleted    # include servers marked deleted
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

DEFAULT_BASE = "https://registry.modelcontextprotocol.io"
API_PATH = "/v0.1/servers"
PAGE_SIZE = 100
USER_AGENT = "mcp-registry-csv-export/1.0"
OFFICIAL_META_KEY = "io.modelcontextprotocol.registry/official"

COLUMNS = [
    "name",               # readable name, e.g. colleague.ac/meeting-polls
    "domain",             # publisher domain on its own, e.g. colleague.ac
    "title",
    "version",
    "status",             # active / deprecated / deleted, from registry metadata
    "is_latest",
    "address_kind",       # remote / package / none
    "transport",          # streamable-http, sse, stdio, ...
    "url",                # remote endpoint URL (remote rows)
    "package_registry",   # npm, pypi, oci, nuget, mcpb, ... (package rows)
    "package_identifier", # package name or image (package rows)
    "package_version",
    "requires_headers",   # header names a remote expects, e.g. Authorization
    "repository_url",
    "website_url",
    "description",
    "published_at",
    "updated_at",
]


def fetch_json(url, retries=5, timeout=60):
    """GET a URL and parse JSON, retrying on rate limits, server errors and network errors."""
    delay = 2.0
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = float(e.headers.get("Retry-After") or delay)
                print(f"  HTTP {e.code}, retrying in {wait:.0f}s ({attempt}/{retries})", file=sys.stderr)
                time.sleep(wait)
                delay *= 2
                continue
            body = e.read().decode("utf-8", "replace")[:300]
            raise SystemExit(f"Request failed: HTTP {e.code} for {url}\n{body}")
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < retries:
                print(f"  Network error ({e}), retrying in {delay:.0f}s ({attempt}/{retries})", file=sys.stderr)
                time.sleep(delay)
                delay *= 2
                continue
            raise SystemExit(f"Request failed after {retries} attempts: {e}")


def iter_entries(base, all_versions, include_deleted, pause):
    """Yield every server entry, following nextCursor until the registry says there are no more."""
    params = {"limit": PAGE_SIZE}
    if not all_versions:
        params["version"] = "latest"
    if include_deleted:
        params["include_deleted"] = "true"

    cursor, page, seen_cursors = None, 0, set()
    while True:
        q = dict(params)
        if cursor:
            q["cursor"] = cursor
        url = f"{base.rstrip('/')}{API_PATH}?{urllib.parse.urlencode(q)}"
        data = fetch_json(url)
        page += 1

        servers = data.get("servers") or []
        print(f"  page {page}: {len(servers)} servers", file=sys.stderr)
        for entry in servers:
            yield entry

        cursor = (data.get("metadata") or {}).get("nextCursor")
        if not cursor:
            return
        if cursor in seen_cursors:  # guard against a cursor loop
            print("  Warning: repeated cursor, stopping.", file=sys.stderr)
            return
        seen_cursors.add(cursor)
        time.sleep(pause)


def split_entry(entry):
    """Handle both response shapes: {"server": {...}, "_meta": {...}} and a flat server object."""
    if isinstance(entry.get("server"), dict):
        server = entry["server"]
        meta = entry.get("_meta") or server.get("_meta") or {}
    else:
        server = entry
        meta = entry.get("_meta") or {}
    official = meta.get(OFFICIAL_META_KEY) or {}
    return server, official


def clean(text):
    return " ".join(str(text).split()) if text else ""


def readable_domain(name):
    """Turn a registry name into its publisher domain: ac.colleague/meeting-polls -> colleague.ac"""
    namespace = name.split("/", 1)[0]
    return ".".join(reversed(namespace.split(".")))


def readable_name(name):
    """Put the domain in a registry name the right way round: ac.colleague/x -> colleague.ac/x"""
    _, slash, server_name = name.partition("/")
    return readable_domain(name) + slash + server_name


def rows_for(entry):
    server, official = split_entry(entry)
    repo = server.get("repository") or {}
    registry_name = server.get("name", "")
    base = {
        "name": readable_name(registry_name),
        "domain": readable_domain(registry_name),
        "title": server.get("title", ""),
        "version": server.get("version", ""),
        "status": official.get("status", ""),
        "is_latest": official.get("isLatest", ""),
        "repository_url": repo.get("url", "") if isinstance(repo, dict) else "",
        "website_url": server.get("websiteUrl", ""),
        "description": clean(server.get("description")),
        "published_at": official.get("publishedAt", ""),
        "updated_at": official.get("updatedAt", ""),
    }

    rows = []
    for remote in server.get("remotes") or []:
        headers = remote.get("headers") or []
        rows.append({
            **base,
            "address_kind": "remote",
            "transport": remote.get("type", ""),
            "url": remote.get("url", ""),
            "requires_headers": "; ".join(h.get("name", "") for h in headers if isinstance(h, dict)),
        })
    for pkg in server.get("packages") or []:
        transport = pkg.get("transport") or {}
        rows.append({
            **base,
            "address_kind": "package",
            "transport": transport.get("type", "") if isinstance(transport, dict) else str(transport),
            "url": transport.get("url", "") if isinstance(transport, dict) else "",
            "package_registry": pkg.get("registryType", ""),
            "package_identifier": pkg.get("identifier", ""),
            "package_version": pkg.get("version", ""),
        })
    if not rows:
        rows.append({**base, "address_kind": "none"})
    return rows


def main():
    ap = argparse.ArgumentParser(description="Export the official MCP Registry to CSV.")
    ap.add_argument("-o", "--output", help="CSV file to write (default: mcp_servers_<UTC date and time>.csv)")
    ap.add_argument("--base-url", default=DEFAULT_BASE, help="Registry base URL (default: official registry)")
    ap.add_argument("--all-versions", action="store_true", help="Include every published version, not just the latest")
    ap.add_argument("--include-deleted", action="store_true", help="Include servers marked deleted")
    ap.add_argument("--remote-only", action="store_true", help="Only write rows that have a remote endpoint URL")
    ap.add_argument("--pause", type=float, default=0.25, help="Seconds to wait between pages (default: 0.25)")
    args = ap.parse_args()

    print(f"Reading {args.base_url}{API_PATH} ...", file=sys.stderr)
    servers = set()
    remote_urls = set()
    written = 0
    # Write to a temporary name first, so an interrupted run never looks like a finished export.
    partial = (args.output or "mcp_servers.csv") + ".partial"
    with open(partial, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for entry in iter_entries(args.base_url, args.all_versions, args.include_deleted, args.pause):
            for row in rows_for(entry):
                if args.remote_only and row["address_kind"] != "remote":
                    continue
                writer.writerow(row)
                written += 1
                servers.add(row["name"])
                if row["address_kind"] == "remote" and row["url"]:
                    remote_urls.add(row["url"])

    # Named when the export finishes. No colons, because Windows does not allow them in filenames.
    output = args.output or datetime.now(timezone.utc).strftime("mcp_servers_%Y-%m-%d_%H-%M-%SZ.csv")
    os.replace(partial, output)

    print(
        f"Done. {len(servers)} servers, {len(remote_urls)} unique remote URLs, "
        f"{written} rows written to {output}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
