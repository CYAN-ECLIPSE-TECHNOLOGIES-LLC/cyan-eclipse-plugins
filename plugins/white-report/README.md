# The White Report

The plugin for **The White Report** — the financial conflict-of-interest
engine for the news. Its lead capability is Follow That Money: which
outlets are covering a story, and what financial stake each outlet's
owner holds in the subject, cited to public filings. Around that it
serves the publication's AI×crypto/finance news archive, a current
market snapshot, and its graded prediction scoreboard — every call it
has made, hits and misses, with grades.

## Install

This package is a Muse plugin (`.muse-plugin/plugin.json`,
schemaVersion 1). Unlike a local plugin it bundles no server: it
registers The White Report's hosted MCP server as a remote,
streamable-HTTP MCP server. The server is free and keyless — no
account, no credential, no API key, and nothing runs on your machine.

By hand, the same server runs under any MCP host with a standard
server entry:

```json
{
  "mcpServers": {
    "white-report": {
      "type": "http",
      "url": "https://thewhitereport.com/mcp.php"
    }
  }
}
```

## Tools (16, all read-only)

| Tool | What it does |
|---|---|
| `latest_impact` | Which outlets are covering a story and what stake each outlet's owner holds in the subject — the Follow That Money view |
| `story_money_trail` | For one story cluster, every covering source with the stake behind its coverage, cited to public filings |
| `headline_weight` | How much weight to give each source's headline in a cluster, given the disclosed interest behind it, components exposed |
| `get_latest` | The newest White Report articles (headline, summary, dates, URLs) |
| `search_articles` | Search the article archive by keyword across headline, summary, key facts, entities, and tickers |
| `get_article` | One article in full machine-readable form: facts, sources, the call it makes, and full text |
| `market_snapshot` | Current market snapshot: crypto top 5, the publication's SI stock set, and market metrics, with timestamp |
| `get_ticker` | Deprecated alias of `market_snapshot`; returns the identical result |
| `get_scoreboard` | Every dated public prediction the publication has made, with grade date and grade |
| `calls_list` | Sealed per-call envelopes from the graded-calls ledger (wr.calls.v1) |
| `calls_get` | The full sealed envelope for one call by id, with timestamps and grade |
| `calls_since` | Call envelopes published after a given ISO-8601 UTC timestamp |
| `event_briefs_list` | The scheduled-event coverage calendar and sealed brief index (Fed decisions, earnings, launches) |
| `event_brief_get` | One sealed event brief by id, exactly as published |
| `telemetry_latest` | The latest sealed telemetry envelope for one metric, or the newest per metric |
| `telemetry_series` | Every sealed telemetry envelope for one metric, oldest first |

## Reading the answers

A not-disclosed direction means no public filing data shows a stake —
an absence of disclosure, never proof of no stake. Stakes show
incentive, not motive. Positions in the underlying data are dated,
not live.

## The fences

Read-only is the whole design. Every tool reads published White
Report data; there is no tool that writes, posts, trades, or changes
anything, and the server needs no credential because there is nothing
to protect on the write side — there is no write side.

## Status

The server this plugin points at is live at version 0.3.0 (verified
2026-12-11: `initialize` returns serverInfo `white-report` / `0.3.0`,
and `tools/list` returns the 16 tools above, including
`market_snapshot`). The plugin packaging itself is newly built,
mirrors the Muse for Monocle plugin package in this marketplace, and
has not yet been through an independent bench review; it is not
described as certified.

## License

MIT — see `LICENSE`. The White Report is a Cyan Eclipse Technologies
LLC publication; this plugin is its MCP companion.
