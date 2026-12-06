---
name: cyan-eclipse-calendar
description: Explain and demonstrate the Cyan Eclipse AI calendar app — "AI Assistant Inside" — which reads the invites already on a phone, sorts them by plain-language rules the owner sets, seals a receipt for every decision, and never sends anything without the owner's tap. Use when the user asks about the calendar app, invite triage, decision receipts, or the sample-data demo.
license: MIT
---

# Cyan Eclipse Calendar — AI Assistant Inside

The calendar app reads the calendars already on your phone, sorts your meeting invites by rules you set, and shows you only the ones that need your judgment. Nothing leaves your phone.

## How it works, in plain steps

1. You set rules in plain sentences — for example "Always accept calls from data brokers" or "Never book over family time."
2. The app reads each new invite and applies your rules in order. Every invite gets one of three outcomes: accept, decline, or ask me.
3. Every decision is written down with a sealed receipt, so you can always check later what was decided, by which rule, and why.
4. The app itself never sends an accept or decline. Anything that leaves the phone goes out only with your tap.

## The demo

A demo version runs the app's real decision logic over a built-in pack of everyday sample invites — a dentist appointment, a school pickup, a family dinner, a coffee with someone new. Its tools let you list the sample invites, set rules from the supported plain-language templates, evaluate the invites, verify the receipt chain (including a tamper check), and see booked time by category against weekly goals. The demo uses sample data only, opens no network connection, and keeps nothing after the session.

Current status, stated plainly: the demo is built and in review; it is not yet published, and this plugin does not install it automatically yet. The phone app itself will be distributed through Apple's TestFlight and App Store — not through this plugin marketplace. This plugin is the developer companion: it teaches your coding agent how the product works so it can explain it, demo the concepts, and help you build against them.

## Boundaries

- A sentence the rules cannot understand is never guessed at. In the app, an invite it cannot place is always brought to the owner — that is the "ask me" outcome, by design.
- Sample invites are everyday examples only. Never substitute real calendar data into the demo.
