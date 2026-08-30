# Publishing

Prerequisites: the retained accepted current snapshot, the read-only H001 historic authority, the frozen Master schema SQL, the current `manifest.json`, GitHub CLI authentication with release/write access, and a clean public-repository worktree.

Build the complete database first:

```sh
python3 tool/build_combined.py \
  --current-json /TowerGrabber/flutter_app/assets/dove_reference.json \
  --current-manifest /TowerGrabber/tools/dove/runtime/last_known_good/manifest.json \
  --historic-db /TowerGrabber/tools/dove/historical_test/tower_historical_additive_test.sqlite \
  --historic-authority authority/historic-H001.json \
  --schema-sql /TowerGrabber/docs/data_architecture/schema_v1/tower_reference_v1.sql \
  --output /approved/staging/tower_reference.sqlite \
  --fingerprint-output /approved/staging/historic-output-digest.txt
```

The publisher validates the database and historic-output digest, enforces historic immutability against the published manifest, builds a deterministic ZIP, creates and uploads the GitHub Release, verifies the unauthenticated asset URL, and only then writes and pushes `manifest.json`.

Neither builder nor publisher mutates either authority. The weekly step changes only the current input and output database; it must keep using H001 and must obtain the same historic fingerprint. Publisher staging occurs in a new temporary directory. If release creation or public verification fails, the existing manifest is untouched.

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
