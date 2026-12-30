---
name: wang-image
description: "Probe PNG/JPEG/GIF/BMP container headers and dimensions."
---

<!-- wang-library-agent-skill:v1 -->
# wang-image

Use the exact package API, not a guessed standard-library equivalent.

- Package: `wang-image`, manifest version `0.1.0`, entry `src/Image.wang`.
- Source revision: `07719586acd052d1c065fc375c3d4a925bd1fd85` (reviewed source, not a release tag).
- Catalog source evidence: `not catalogued (not a runtime proof)` (historical proof may differ from the source revision).
- Declared dependency aliases: ByteCodec. Preserve a checked lock and the configured shared cache.
- Read `wang.toml`, `src/Image.wang`, and `README.md` before implementing a consumer; exact signatures and limitations live there. Relative imports are case-sensitive.
- For a new consumer, the named-ref descriptor is `Image = { git = "https://github.com/neko233-com/wang-image", branch = "main" }` under `[dependencies]`. Verify the resolved commit against the source you reviewed and retain its exact lock. Import with `import Image;`. Do not silently update an existing lock.

## Choose the API

`Inspect`, `FormatOf`, `Width`, `Height`

- Check header parse results and dimensions before allocating any image data; use small malformed header cases.

## Boundaries

- Metadata probe only, not full decode, rendering or decompression-bomb defense.

## Local validation

- Start with `wang check .`; run only the affected existing test group(s): `tests/Image.test.wang`.
- Example from repo root: `wang test tests/Image.test.wang --strict -j 1` and `wang test tests/Image.test.wang --strict --native -j 1`. These are commands, not new verification receipts. Use only the changed test group during development; use explicit synthetic/local service fixtures and remove only owned scratch processes/files.
- If the checked compiler or dependency rejects older syntax, migrate intentionally with tests; never disable ownership to hide a diagnostic. Do not claim TLS, live service, platform or production acceptance beyond actual evidence.

Canonical Pascal entry `src/Image.wang`, current strict stock0 compiler 19f2689062bb ownership0 and focused VM/native 1/1 each. Prior source pins/receipts historical.

Inspect structural header only; PNG IHDR CRC exact, JPEG segment bounds, GIF exact signatures and signed BMP DIB bounds. No full image/pixel decode claim. Current affected VM/native2/2 strict primary.
