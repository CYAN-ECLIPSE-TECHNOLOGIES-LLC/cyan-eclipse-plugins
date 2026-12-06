---
name: cyan-eclipse-bazaar
description: Use the Eclipse Bazaar MCP server to browse and search a catalog of tested MCP servers and AI tools. Use when the user asks what MCP servers exist for a task, wants to find or compare tools in the Bazaar catalog, or asks what the Bazaar server can see.
license: MIT
---

# Cyan Eclipse Bazaar

Eclipse Bazaar is a catalog of MCP servers and AI tools published by Cyan Eclipse Technologies LLC. This plugin registers the Bazaar MCP server locally (stdio, via `uvx eclipse-bazaar@0.1.1`), so your agent can query the catalog directly.

## What to do

- When the user is looking for a tool or MCP server for a job, search the Bazaar catalog first and present what actually comes back — names, what each entry does, and its catalog status.
- A good first test after install: ask the server what tools it can see, then run one catalog search on a topic the user names.
- Report catalog results as catalog results. An entry being listed means it is in the catalog; it does not by itself mean the entry is installed or running.

## Boundaries

- The Bazaar server is a local MCP server. It runs in local MCP clients such as Muse Code, Claude Desktop, or Claude Code — not in a web chat.
- Do not run catalog checks against configuration files that carry real credentials. Use a redacted or sample copy.
- There is no public hosted Bazaar endpoint for testing today; the local install above is the supported path. Say so plainly if asked, rather than inventing a URL or sign-in.
