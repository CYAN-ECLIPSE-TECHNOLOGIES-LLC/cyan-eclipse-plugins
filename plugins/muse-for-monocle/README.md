# Muse for Monocle

The Muse companion for **Cyan Eclipse Monocle**. Monocle is a browser
that works only inside permissions you grant it — scoped, expiring
mandates — and seals everything it does, and everything it refuses to
do, into a hash-chained Receipt Journal. This plugin brings that journal
into your Muse session: verify the chain, inspect the mandates and wall
events it evidences, and read the receipts — all read-only.

## Install

This package is a Muse plugin (`.muse-plugin/plugin.json`,
schemaVersion 1). It bundles the Monocle journal server
(`server/server.py`, Python 3.10+, standard library only — no
dependencies, no credentials, no network code) and registers it as a
local stdio MCP server. The manifest's server command is written
relative to the plugin root (`./server/server.py`); an installer
resolves it against the installed package location.

By hand, the same server runs under any MCP host with a standard
server entry:

```json
{
  "mcpServers": {
    "monocle": {
      "command": "python3",
      "args": ["<path-to-this-package>/server/server.py"]
    }
  }
}
```

## Tools (9, all read-only)

| Tool | What it does |
|---|---|
| `policy_show` | Provider in force, bridge folder, journal source + head + count, standing labels |
| `journal_info` | Receipt count, head seal, first/last timestamps, counts per event class |
| `journal_list` | Receipts verbatim as stored, filtered by origin / event class / mandate / sequence |
| `receipt_get` | One receipt by sequence number, with its chain position |
| `chain_verify` | Full recomputation of every seal and link; optional expected-head check |
| `chain_verify_anchored` | Verify against a head seal you recorded earlier — catches a replaced chain |
| `mandate_list` | Mandates the journal evidences, with derived state |
| `mandate_status` | One mandate's state and the receipts that evidence it |
| `wall_events` | Wall freeze / complete / resume events and wall refusals, in order |

## Where journals come from

The server reads Monocle journal export files (`*.jsonl`, the product's
own export format) placed in a bridge folder — set
`ECLIPSE_MONOCLE_PROVIDER=files` and optionally
`ECLIPSE_MONOCLE_BRIDGE_DIR`. With no exports present it serves a
built-in sample journal so you can see exactly what the tools return.
An export is a snapshot: every answer names the file read, its head
seal, and its receipt count. Nothing claims live app state, and mandate
and wall state are derived from the journal's lifecycle receipts and
labelled as such.

## The fences

Read-only is the whole design. There is no tool — at any setting — that
grants or revokes a mandate, resumes or completes a wall, navigates,
fetches, summarises, fills a form, releases vault contents, or writes
to the journal. Those names are refused at the protocol layer. Granting
a mandate stays in Monocle's own chrome, with the person who owns the
session. Stored page addresses are origin + path only (Monocle never
records query strings or fragments), and the server contains no code
path that reconstructs them.

## Status

The journal server this plugin packages passed an independent bench
review of its verification claims (seal parity, chain and anchored
batteries, redaction, derivation honesty, denylist) with conditions, at
protocol/local scope. The plugin packaging itself is newly built and
has not yet been through that review; it is not described as certified.
No live-journal connection exists: the server works over export files,
and says so.

## License

MIT — see `LICENSE`. Monocle itself is a separate Cyan Eclipse
Technologies product; this plugin is its journal companion.
