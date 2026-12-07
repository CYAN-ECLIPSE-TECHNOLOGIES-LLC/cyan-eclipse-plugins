---
name: muse-for-monocle
description: Work with Cyan Eclipse Monocle's sealed Receipt Journal from inside Muse — verify receipt chains, check a journal against a recorded head, and inspect the mandates and wall events a journal evidences. Read-only.
---

# Muse for Monocle

Monocle is a browser that works only inside permissions you grant it —
scoped, expiring mandates — and writes everything it does, and everything
it refuses to do, into a sealed, hash-chained Receipt Journal. This plugin
connects your Muse session to that journal so you can check the record
yourself, in plain language, without opening the app.

## Status

This plugin package is bench-pending and not certified.

## What you can ask

- "Verify this journal export." — full recomputation of every receipt
  seal and chain link (`chain_verify`). If you recorded the journal's
  head seal somewhere you trust, give it too: the check then also proves
  the export was not shortened or replaced (`chain_verify` with an
  expected head, or `chain_verify_anchored` against any earlier seal).
- "What's in this journal?" — counts, time span, and breakdowns by kind
  of event (`journal_info`), or the receipts themselves, filtered by
  site, event type, or mandate (`journal_list`, `receipt_get`).
- "What permissions were in force?" — the mandates the journal
  evidences, with their scope, grants, and whether each one is in force,
  expired, or revoked (`mandate_list`, `mandate_status`). Mandate state
  is derived from the journal's own grant / revoke / expire receipts and
  is labelled as derived, as of the export's last entry.
- "Did anything hit a wall?" — freeze, completion, and resume events,
  plus wall-related refusals, in order (`wall_events`).

## How the data reaches you

The server reads journal export files placed in a bridge folder on your
machine (the `files` provider) or a built-in sample journal (the
`fixture` provider, the default). An export is a snapshot: every answer
names the file it read, that file's head seal, and its receipt count.
Nothing here claims live app state.

## What this plugin will never do

The journal tools are read-only by construction. There is no tool that
grants or revokes a mandate, resumes or completes a wall, navigates,
fetches, fills a form, reads vault contents, or writes to the journal —
those operations are excluded, not merely gated, and requests for them
are refused by name. Granting a mandate stays where Monocle puts it: in
the browser's own chrome, by the person who owns the session.

## Reading the answers

- Receipts are shown exactly as stored. Stored page addresses are origin
  + path only — Monocle never records query strings or fragments, so
  nothing here can show them either.
- A mandate's data classes are reported as "not evidenced in journal"
  when the journal does not carry them. The tools never fill gaps with
  guesses.
- A verified chain with no expected head may still be a truncated
  prefix of a longer journal; results say so when that is possible.
