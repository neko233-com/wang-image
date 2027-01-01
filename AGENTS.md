# wang-image agent guidance

- Load [the repository skill](.agents/skills/wang-image/SKILL.md) before changing or consuming this library. It contains exact API routing, known bounds, source pin and targeted validation.
- Follow Wang canonical `const` / `var`, `@Test`, PascalCase names and exact import paths using exact Wang 1.1.0 (`v1.1.0`) declared in `wang-toolchain.toml`; do not use legacy syntax or an older compiler.
- Keep `ByteCodec` pinned to `090522f96fb8807257cd5109c7f921a60283caba` in `wang.lock`; never silently update the mutable main selector. The [scoped Linux x64 stock CWANG=0 witness](https://github.com/neko233-com/wang-image/actions/runs/53209637719) qualified genuine public HTTPS installation of that dependency, frozen offline root strict ownership and one synthetic PNG metadata/bad-CRC case in Source/WBC/native. It did not install Wang Image as a third-party package, enforce the declaration in the compiler, or qualify other targets or real images.
- Prefer affected checks on genuinely free standard public hosted runners; avoid routine user-machine builds/tests. Reuse verified exact dependency caches where available. Keep logs and temporary/generated build data out of commits. Do not assume authority to contact an external service or push unrelated files.
- Update the skill when public APIs, failure semantics, dependencies, or verification commands change.

<!-- wang-cwang-policy:v2 -->
## Native dependency policy

- Default validation and final acceptance for every official Wang library/feature, including optional TLS, H2, H3 and QUIC, require explicit `CWANG=0` with compiler-shipped verified target providers. No user-installed external archive, native library or C toolchain for official features. Prefer only affected VM/WBC or supported stock native tests.
- Never silently set `CWANG=1` or retry using a hosted toolchain after a stock failure. Unset transitional behavior or a link-only artifact is not proof of stock native execution. Report unsupported targets and actual gaps honestly.
- `CWANG=1` is restricted to an explicitly selected user-supplied foreign C ABI, dynamic library or external provider. Current official adapters that still need a separately supplied archive may have explicitly selected `CWANG=1` transitional compatibility receipts only; this is not final/default acceptance. Keep exact pins and do not broaden runtime/platform claims.
<!-- /wang-cwang-policy:v2 -->

- Codec changes must keep exact bounded buffers, reject before output allocation, and distinguish independent maintainer decoder evidence from runtime dependencies.

## Cross-platform text and byte contracts

- Source and generic text input must admit LF and CRLF with the same logical line semantics. Specify whether each format accepts, preserves or rejects mixed EOL, isolated CR, and a missing final newline. Distinguish logical line/column from raw byte offsets in diagnostics and edits.
- Generate ordinary source, documentation and scripts as LF unless a caller or protocol explicitly requires another EOL. Honor explicit Git attributes and compare canonical Git blob identity separately from raw checkout-byte hashes; do not depend on host defaults.
- Never bulk-normalize the repository or modify binary/codec data, checksum/signature input, byte-exact literals or golden wire fixtures because an adjacent text file uses a different EOL. Treat text header terminators and binary payload boundaries as separate contracts.
- When an affected text path changes, use tiny LF/CRLF, mixed/refusal, final-newline and raw-offset/hash controls as appropriate. Reuse unchanged exact evidence; do not rerun unrelated full suites.

## Explicit flat Radiance RGBE

- Use `DecodeRadianceRgbeFlat` for exact uncompressed tight RGBE only; retain original modern RLE API and shared printable-LF header rules. Enforce exact width×height×4 extent and existing caps before copy. Refuse legacy repeat markers anywhere and modern row-start prefix for width≥8 even if encoded width differs. Never fallback or infer a format, transform color or claim GPU/device.
- Exercise new RadianceFlat plus only directly affected modern shared-header cases; verify binary payload detachment including E=0 hidden mantissas. No unrelated full suite, installed or general HDR claim.
