"""labs-catalog-peek: read a Shopify store's public catalog.
"""labs-catalog-peek: read any Shopify store's public catalog.

Shopify stores expose their published products at /products.json unless the
owner turns it off. This script pages through that feed and writes a CSV or
Markdown table: title, vendor, type, price range, variant count, and the dates
each product was created and published.

It reads public data only. It does not estimate sales; Shopify does not
publish them.

Standard library only. Python 3.9+.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

__version__ = "0.1.0"
UA = f"labs-catalog-peek/{__version__} (+https://github.com/tounkara-group/labs-catalog-peek)"
PAGE_SIZE = 250  # Shopify's maximum for /products.json


def normalize_domain(raw: str) -> str:
    raw = raw.strip()
    if "://" not in raw:
        raw = "https://" + raw
    host = urlparse(raw).netloc.lower()
    if not host:
        raise ValueError(f"not a store address: {raw!r}")
    return host


def fetch_page(domain: str, page: int, timeout: int = 20) -> list[dict]:
    url = f"https://{domain}/products.json?limit={PAGE_SIZE}&page={page}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("products", [])


def fetch_all(domain: str, max_products: int, delay: float) -> list[dict]:
    products: list[dict] = []
    page = 1
    while len(products) < max_products:
        batch = fetch_page(domain, page)
        if not batch:
            break
        products.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
        page += 1
        time.sleep(delay)  # be polite to the store
    return products[:max_products]


def to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def summarize(p: dict, domain: str) -> dict:
    prices = [x for x in (to_float(v.get("price")) for v in p.get("variants", [])) if x is not None]
    compare = [x for x in (to_float(v.get("compare_at_price")) for v in p.get("variants", [])) if x]
    return {
        "title": (p.get("title") or "").strip(),
        "vendor": p.get("vendor") or "",
        "product_type": p.get("product_type") or "",
        "min_price": f"{min(prices):.2f}" if prices else "",
        "max_price": f"{max(prices):.2f}" if prices else "",
        "on_sale": "yes" if compare and prices and max(compare) > min(prices) else "",
        "variants": len(p.get("variants", [])),
        "created_at": (p.get("created_at") or "")[:10],
        "published_at": (p.get("published_at") or "")[:10],
        "url": f"https://{domain}/products/{p.get('handle', '')}",
    }


FIELDS = ["title", "vendor", "product_type", "min_price", "max_price", "on_sale",
          "variants", "created_at", "published_at", "url"]


def write_csv(rows: list[dict], out) -> None:
    w = csv.DictWriter(out, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)


def write_markdown(rows: list[dict], out, domain: str) -> None:
    out.write(f"# {domain}: {len(rows)} public products\n\n")
    cols = ["title", "product_type", "min_price", "max_price", "on_sale", "published_at"]
    out.write("| " + " | ".join(cols) + " |\n")
    out.write("|" + "---|" * len(cols) + "\n")
    for r in rows:
        out.write("| " + " | ".join(str(r[c]).replace("|", "/") for c in cols) + " |\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Read a Shopify store's public catalog (/products.json).")
    ap.add_argument("store", help="store address, e.g. example.myshopify.com or shop.example.com")
    ap.add_argument("--format", choices=["csv", "md"], default="csv")
    ap.add_argument("--sort", choices=["newest", "price", "title"], default="newest",
                    help="newest = most recently published first")
    ap.add_argument("--max", type=int, default=1000, help="stop after this many products (default 1000)")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between pages (default 1.0)")
    ap.add_argument("-o", "--output", help="write to a file instead of stdout")
    ap.add_argument("--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    try:
        domain = normalize_domain(args.store)
        raw = fetch_all(domain, args.max, args.delay)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except urllib.error.HTTPError as e:
        hint = " (the store may have turned off its public feed)" if e.code in (401, 403, 404) else ""
        print(f"error: {domain} answered HTTP {e.code}{hint}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        print(f"error: could not read {domain}: {e}", file=sys.stderr)
        return 1

    rows = [summarize(p, domain) for p in raw]
    if args.sort == "newest":
        rows.sort(key=lambda r: r["published_at"], reverse=True)
    elif args.sort == "price":
        rows.sort(key=lambda r: float(r["min_price"] or 0))
    else:
        rows.sort(key=lambda r: r["title"].lower())

    out = open(args.output, "w", newline="", encoding="utf-8") if args.output else sys.stdout
    try:
        (write_csv if args.format == "csv" else lambda r, o: write_markdown(r, o, domain))(rows, out)
    finally:
        if args.output:
            out.close()
    print(f"{len(rows)} products read from {domain}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
