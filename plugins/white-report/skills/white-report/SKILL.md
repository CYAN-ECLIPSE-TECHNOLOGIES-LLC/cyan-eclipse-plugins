---
name: white-report
description: Work with The White Report from inside Muse — Follow That Money ownership/stake data behind the headlines, the AI×crypto/finance news archive, the current market snapshot, and the graded prediction scoreboard. Free, keyless, read-only.
---

# The White Report

The White Report is the financial conflict-of-interest engine for the
news. This plugin connects your Muse session to its hosted MCP
server (free, keyless, streamable HTTP, no credential) so you can
check who owns the outlets behind a headline and what stake they
hold in its subject, in plain language.

## What you can ask

- "Who's behind this story?" — start with `latest_impact` for the
  current story clusters and their money splits, then
  `story_money_trail` for one cluster's per-outlet stake rows, cited
  to public filings, and `headline_weight` for per-source headline
  weighting with its components exposed.
- "What's the latest coverage?" — the newest articles (`get_latest`),
  the archive by topic, company, or ticker (`search_articles`), or
  one article in full (`get_article`).
- "Where's the market?" — the current snapshot: crypto top 5, the
  publication's SI stock set, and market metrics, with its timestamp
  (`market_snapshot`; `get_ticker` is its deprecated alias).
- "How good are its calls?" — the full graded scoreboard
  (`get_scoreboard`) and the sealed call envelopes behind it
  (`calls_list`, `calls_get`, `calls_since`), plus sealed event
  briefs (`event_briefs_list`, `event_brief_get`) and sealed
  telemetry (`telemetry_latest`, `telemetry_series`).

## How the data reaches you

The server is hosted at https://thewhitereport.com/mcp.php and
answers live from the publication's own data. Nothing is installed
or run locally, and no key or account is involved.

## What this plugin will never do

The tools are read-only by construction. There is no tool that
writes, posts, trades, or changes anything. A not-disclosed
direction means no public filing data shows a stake — an absence of
disclosure, never proof of no stake — and a stake shows incentive,
not motive. Positions are dated, not live; do not present them as
current holdings.

## Reading the answers

- Report stake rows with their filing citations and dates as the
  server returns them; never fill gaps with guesses.
- Present the scoreboard whole — hits and misses — as published.
