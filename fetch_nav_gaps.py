#!/usr/bin/env python3
"""StockLens on Base — fetch NAV gaps for the headline Coinbase stock tokens.

Reads (all public, no keys, read-only):
  1. Coinbase Tokenized Stocks API — token list with NAV + multiplier
     https://api.coinbase.com/v1/tokenized-stocks (paged, page_size max 500)
  2. DexScreener public API — live Aerodrome prices on Base
     https://api.dexscreener.com/latest/dex/tokens/{address}

Computes gap = (DEX price - NAV) / NAV per token and writes data/nav-gaps.json.
No transactions, no wallets, no custody — this script only reads.

Usage: python3 fetch_nav_gaps.py [--out data/nav-gaps.json]
"""
import argparse
import datetime
import json
import urllib.request

API_BASE = "https://api.coinbase.com/v1/tokenized-stocks"
DEX_URL = "https://api.dexscreener.com/latest/dex/tokens/{address}"
UA = {"User-Agent": "StockLens-on-Base/1.0 (research agent; contact via GitHub)"}

# The ten headline Coinbase stock tokens (contract addresses on Base).
HEADLINE = {
    "AAPLc": "0xb200000000000000000000C2e324d24d7eEcd1fb",
    "AMZNc": "0xb200000000000000000000d9192b6B456483C2E8",
    "GOOGLc": "0xb2000000000000000000002D0BA3164cc74f58B7",
    "METAc": "0xb2000000000000000000008bC8786B856E61707C",
    "MSFTc": "0xB200000000000000000000Ab99cFa739E253872B",
    "MSTRc": "0xb2000000000000000000004884b426556b92883d",
    "NVDAc": "0xb20000000000000000000078ee7ce2fE4908108C",
    "SNDKc": "0xb200000000000000000000397293Cb8cda9a10c5",
    "SPCXc": "0xb2000000000000000000007b9fcbd005511aCBd5",
    "TSLAc": "0xb2000000000000000000001e800a7f5189430cD0",
}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_tokens():
    """Walk all pages of the token list; returns (tokens, fetched_at)."""
    tokens, page = [], 1
    while True:
        data = get_json(f"{API_BASE}?page={page}&page_size=500")
        batch = data.get("tokens") or data.get("data") or []
        if not batch:
            break
        tokens.extend(batch)
        if len(batch) < 500:
            break
        page += 1
    return tokens, datetime.datetime.now(datetime.timezone.utc).isoformat()


def best_base_pair(address):
    """Best-liquidity Base pair for a token on DexScreener."""
    data = get_json(DEX_URL.format(address=address))
    pairs = [p for p in data.get("pairs", []) if p.get("chainId") == "base"]
    if not pairs:
        return None
    pairs.sort(key=lambda p: (p.get("liquidity") or {}).get("usd", 0), reverse=True)
    return pairs[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/nav-gaps.json")
    args = ap.parse_args()

    fetched_at = datetime.datetime.now(datetime.timezone.utc)
    tokens, _ = fetch_tokens()
    by_address = {t["contract_address"].lower(): t for t in tokens}

    rows = []
    for symbol, address in HEADLINE.items():
        token = by_address.get(address.lower())
        if not token or token.get("nav_price") is None:
            print(f"{symbol}: no live NAV, skipped")
            continue
        pair = best_base_pair(address)
        if not pair:
            print(f"{symbol}: no Base DEX pair, skipped")
            continue
        dex_price = float(pair["priceUsd"])
        nav = float(token["nav_price"])
        rows.append({
            "symbol": symbol,
            "address": address,
            "dex_price_usd": round(dex_price, 2),
            "dex_pair": f"{pair.get('dexId')}/{pair.get('pairAddress')}",
            "dex_pair_url": pair.get("url"),
            "liquidity_usd": round((pair.get("liquidity") or {}).get("usd", 0), 2),
            "volume_24h_usd": round((pair.get("volume") or {}).get("h24", 0), 2),
            "price_change_24h_pct": pair.get("priceChange", {}).get("h24"),
            "nav_price_usd": nav,
            "nav_price_updated_at": token.get("nav_price_updated_at"),
            "multiplier": token.get("multiplier"),
            "nav_gap_pct": round((dex_price - nav) / nav * 100, 3),
        })

    rows.sort(key=lambda r: abs(r["nav_gap_pct"]), reverse=True)
    out = {
        "fetched_at_utc": fetched_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dexscreener_endpoint": DEX_URL,
        "nav_source": API_BASE,
        "nav_staleness_note": (
            "Chainlink NAV feeds run 24/5 and carry Friday's close through the weekend; "
            "gaps vs live weekend DEX prices therefore partly reflect stale NAV, not live mispricing."
        ),
        "rows": rows,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    for r in rows:
        print(f"{r['symbol']:7s} DEX ${r['dex_price_usd']:<9} NAV ${r['nav_price_usd']:<9} gap {r['nav_gap_pct']:+.3f}%")
    print(f"wrote {args.out} ({len(rows)} tokens)")


if __name__ == "__main__":
    main()
