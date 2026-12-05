# StockLens on Base

A research agent for tokenized stocks on Base. It reads live on-chain data, measures
each token against its Chainlink NAV, and publishes dated, sourced briefings that
explain what a gap means — instead of letting a raw number mislead you.

**Live demo:** https://stocklens-base.netlify.app

Built for [Base Stocks Maxxing Season](https://www.base.org/stocksmaxxing)
(Agentic Stock Finance track) and [SLAY HACKS](https://slayy-hacks.devpost.com).

Research only. Not investment advice, not a recommendation to buy or sell.

## The problem

Tokenized stocks trade 24/7, but their NAV feeds run 24/5. On weekends the DEX
price keeps moving while the NAV still carries Friday's close — so a token can look
2% "overpriced" when nothing is actually wrong. Add corporate actions (SanDisk's
8-for-1 split in November 2026 means one SNDKc token now redeems for eight shares)
and a raw price-vs-NAV comparison is easy to misread. Nobody tells the holder why
the gap is there.

## How it works

1. **Read** — `fetch_nav_gaps.py` pulls the full token list from Coinbase's public
   Tokenized Stocks API (478 tokens as of 5 Dec 2026, no key needed) and live DEX
   prices from DexScreener (Aerodrome pairs on Base).
2. **Measure** — for each headline token it computes the NAV gap,
   `gap = (DEX price − NAV) ÷ NAV`, and flags weekend staleness explicitly, because
   NAV feeds run 24/5 while DEX prices run 24/7.
3. **Research** — the largest gap gets a briefing built from dated, sourced facts
   about the underlying stock. Every figure traces to a fetch; nothing is invented.

On 5 Dec 2026 the widest gap was **SNDKc at +2.45%** — and the briefing showed it
was mostly a stale Friday NAV, not a mispricing: the NAV implied $98.75 a share
after the 8-for-1 split, while SanDisk closed Friday at $102.46.

## What it does not do

No trading, no transactions, no wallets, no custody, no price predictions. It
reports what is true and dated, and says when a number is stale.

## Run the fetcher

```bash
python3 fetch_nav_gaps.py --out data/nav-gaps.json
```

Requires Python 3.10+ and internet access. No API keys, no dependencies beyond
the standard library.

## Repo layout

```
index.html                  Static dashboard (no build step, no JS frameworks)
fetch_nav_gaps.py           Data pipeline: token list + DEX prices -> NAV gaps
data/
  nav-gaps-2026-12-05.json  Dated sample output (5 Dec 2026, 05:08 UTC)
  tokens-snapshot-2026-12-05.json
                            Dated sample of the full token list (478 tokens)
briefings/
  2026-12-05-briefing-01-sndkc.md   Briefing 01: SNDKc +2.45% vs NAV
  index.json
```

## Data sources

- Coinbase Tokenized Stocks API — `https://api.coinbase.com/v1/tokenized-stocks`
- DexScreener public API — `https://api.dexscreener.com/latest/dex/tokens/{address}`
- Briefing facts: SEC Form 8-K (SanDisk 8-for-1 split, 19 Nov 2026); Motley Fool,
  4 Dec 2026 (SK Hynix plant cancellation, Goldman $180 target / Buy reiterated,
  Kioxia listing, CEO UBS remarks, Friday close $102.46).

## Status

One published briefing (5 Dec 2026). The daily briefing loop runs next on Monday
7 Dec 2026, when NAV feeds resume. No users or traction claimed — the agent is
read-only and the project is days old.

## License

MIT — see `LICENSE`.
