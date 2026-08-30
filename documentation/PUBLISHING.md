# Publishing

Prerequisites: an already-built complete current-schema `tower_reference.sqlite`, an approved historic-source file, a historic-output digest specification, the current `manifest.json`, GitHub CLI authentication with release/write access, and a clean public-repository worktree.

The publisher validates the database and historic-output digest, enforces historic immutability against the published manifest, builds a deterministic ZIP, creates and uploads the GitHub Release, verifies the unauthenticated asset URL, and only then writes and pushes `manifest.json`.

It never builds or mutates either authority. Staging occurs in a new temporary directory. If release creation or public verification fails, the existing manifest is untouched.

Example after explicit authority approval:

```sh
python3 tool/publish_release.py \
  --database /approved/staging/tower_reference.sqlite \
  --historic-source /approved/history/source.sqlite \
  --historic-digest-file /approved/staging/historic-output-digest.txt \
  --dove-snapshot-date 2026-08-18 \
  --dove-version 20260818T083830Z \
  --dove-source /approved/current/source-manifest.json \
  --historic-version H1 \
  --historic-approved-at 2026-08-30T12:00:00Z \
  --combined-version 20260818T083830Z-H1 \
  --minimum-app-version 3.4.2 \
  --execute
```

Without `--execute`, the command validates and stages locally but performs no network or Git operation.
