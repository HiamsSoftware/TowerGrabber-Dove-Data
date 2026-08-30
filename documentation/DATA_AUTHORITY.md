# Data authority

## Current Dove authority

The Tower Grabber application repository establishes `tools/dove/build_weekly_release.py` as its weekly acquisition mechanism. It downloads the official structured files from `https://dove.cccbr.org.uk`, validates headings and coarse row minima, builds SQLite, and promotes successful snapshots. The retained accepted inputs are `tools/dove/runtime/last_known_good`; `previous_good` is rollback evidence.

The current known-good retained snapshot was fetched at `2026-08-18T08:38:30.414802+00:00`. Publishing must use those retained bytes (or a later snapshot accepted by that same weekly process), not a second scraper.

## Historic authority — approval unresolved

Repository history contains deterministic historic reconstruction tooling and `tools/dove/historical_test/tower_historical_additive_test.sqlite`. Its handoff repeatedly labels it a development/test evaluation package that is not production-ready. It is also loaded as a separate runtime overlay rather than incorporated by the Master reference builder.

Consequently this public repository does not declare that artifact to be an approved production historic revision. A human product/data decision must identify the approved historic source, assign its `historicDatasetVersion` and `historicApprovedAtUtc`, and approve a one-file combined assembly mapping into the current Master schema before publication.

Weekly tooling must treat the approved historic input as read-only. A routine Dove refresh may change current data and the combined version, but cannot reconstruct, overwrite, delete, or silently alter the approved historic content.
