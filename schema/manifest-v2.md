# Manifest format version 2

The root is a JSON object. Unknown fields may be ignored; the fields below are required.

`formatVersion` is integer `2`. `status` is `not-yet-published` or `available`. `schemaVersion` is a positive integer and `minimumAppVersion` is a non-empty dotted application version.

Both authorities are identified by `doveSnapshotDate`, `doveSnapshotVersion`, `doveSourceSha256`, `historicDatasetVersion`, `historicDatasetStatus`, `historicApprovedAtUtc`, and `historicSourceSha256`. `combinedDatasetVersion` changes whenever either included authority changes. `historicDatasetStatus` is required for available manifests and currently permits `experimental`.

For `available`, all authority fields are non-empty; dates are ISO-8601; SHA-256 values are 64 lowercase hexadecimal characters. `assetUrl` is public HTTPS and must be under `github.com/HiamsSoftware/TowerGrabber-Dove-Data/releases/download/`. `assetFileName` must equal its URL basename. Positive `assetSizeBytes`, `assetSha256`, `databaseSha256`, and `publishedAtUtc` are required.

For `not-yet-published`, release and authority values are null. This state is not an error and clients retain their installed offline database.

Historic immutability is checked against the previously published manifest: an unchanged `historicDatasetVersion` requires an unchanged `historicSourceSha256`; changed historic bytes require a changed version. A changed version with identical bytes is rejected as an unnecessary/ambiguous revision.
