# Data authority

## Current Dove authority

The Tower Grabber application repository establishes `tools/dove/build_weekly_release.py` as its weekly acquisition mechanism. It downloads the official structured files from `https://dove.cccbr.org.uk`, validates headings and coarse row minima, builds SQLite, and promotes successful snapshots. The retained accepted inputs are `tools/dove/runtime/last_known_good`; `previous_good` is rollback evidence.

The current known-good retained snapshot was fetched at `2026-08-18T08:38:30.414802+00:00`. Publishing must use those retained bytes (or a later snapshot accepted by that same weekly process), not a second scraper.

## Historic authority — H001

The exact `tools/dove/historical_test/tower_historical_additive_test.sqlite` content in the Tower Grabber project is the authoritative historic baseline. Its controlled revision is `H001` and its product status is `experimental`. Experimental describes uncertainty and incomplete/reconstructed coverage; it does not weaken the dataset's authority.

The authority checkpoint is recorded in `authority/historic-H001.json`: 587 historic ring incarnations, source database SHA-256 `d899d158ac4f9e4a7a0dea28906aca4fe6f67b962c322dcddecde61f70002ba7`, and deterministic content SHA-256 `77e640666e2fa264170e3c2328e931b87d9211126abec77e0cbfe677237d17f5`.

Weekly tooling must treat the approved historic input as read-only. A routine Dove refresh may change current data and the combined version, but cannot reconstruct, overwrite, delete, or silently alter the approved historic content.

`tool/build_combined.py` opens the historic database read-only, verifies all H001 authority values before writing a separate output database, and fails closed on any mismatch. A deliberate historic revision must receive a new version and approval checkpoint; its status remains experimental unless explicitly changed.
