# Tower Grabber Dove Data

Public distribution metadata and fail-closed publishing tools for Tower Grabber's complete reference database.

The phone reads [`manifest.json`](manifest.json) anonymously, then downloads the public GitHub Release asset named there. Each asset is a ZIP containing exactly one complete `tower_reference.sqlite`; it is never a patch and never contains personal or performance data.

The repository currently says `not-yet-published`. That is intentional until both source authorities and the combined database assembly have been approved and validated. See [DATA_AUTHORITY.md](documentation/DATA_AUTHORITY.md) and [PUBLISHING.md](documentation/PUBLISHING.md).

Run the offline checks with:

```sh
python3 -m unittest discover -s tests -v
python3 tool/verify_manifest.py manifest.json
```
