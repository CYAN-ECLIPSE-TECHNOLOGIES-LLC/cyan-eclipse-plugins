# Cyan Eclipse Plugins for Muse Code

Plugins from Cyan Eclipse Technologies LLC for Muse Code (and other plugin-compatible coding agents). Provenance. Governance. Proof.

> Scope note: this repository is the firm's plugin marketplace only — it carries the marketplace catalog and the plugin packages listed below, and nothing else. Every other Cyan Eclipse Technologies repository is private; this one is public solely so Muse users can install these plugins.

## Install

Muse Code plugin support is experimental — enable it in your shell first:

```bash
export MUSE_EXPERIMENTAL_PLUGINS=1

# Add this marketplace (one-time)
muse plugins marketplace add cyan-eclipse https://github.com/CYAN-ECLIPSE-TECHNOLOGIES-LLC/cyan-eclipse-plugins

# Install a plugin, then approve it
muse plugins install cyan-eclipse-bazaar@cyan-eclipse
muse plugins approve cyan-eclipse-bazaar

muse plugins install cyan-eclipse-calendar@cyan-eclipse
muse plugins approve cyan-eclipse-calendar

muse plugins install muse-for-monocle@cyan-eclipse
muse plugins approve muse-for-monocle

# Refresh later
muse plugins marketplace update cyan-eclipse
```

Start a fresh Muse Code session if a newly installed plugin does not appear.

## Plugins

| Plugin | What it does |
| --- | --- |
| `cyan-eclipse-bazaar` | Registers the Eclipse Bazaar MCP server (a catalog of tested MCP servers and AI tools) locally via `uvx eclipse-bazaar@0.1.1`, plus a skill for querying the catalog. Requires `uv` on your PATH. |
| `cyan-eclipse-calendar` | Companion for the Cyan Eclipse AI calendar app ("AI Assistant Inside"): explains invite triage by plain-language rules, sealed decision receipts, and the sample-data demo. Skills only — the phone app itself is distributed through Apple TestFlight / App Store, not here. |
| `muse-for-monocle` | The Muse companion for Cyan Eclipse Monocle: verify sealed Receipt Journal chains, inspect derived mandate and wall state, and read journal exports — read-only, from inside your Muse session. Local stdio server (Python 3.10+, standard library only): no account, no credential, no network code. The plugin package is bench-pending and not certified; see the plugin README for its full status. |
| `white-report` | The White Report — AI×crypto/finance news, market snapshot, graded prediction scoreboard, and Follow That Money ownership/stake data, as a free keyless MCP. Registers the hosted White Report MCP server as a remote streamable-HTTP server: no account, no credential, nothing runs locally. |

## Notes

- The same payloads also load in Claude Code and Codex through the catalog files in this repo (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`).
- The Bazaar server runs locally over stdio. There is no public hosted endpoint for it today.

## License

MIT — see [LICENSE](LICENSE).

© Cyan Eclipse Technologies LLC
