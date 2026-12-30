# Webp official 1.0.11 scoped verification

Actual 2026-12-30 Apple ARM64 official Wang 1.0.11 scoped target package.
Core commit `4491d07a67493b749f6df4d2ac8d5968e13a9c49`;
compiler SHA-256 `da1e03b7ec26f5a51114ba8cb23aaad987791f16a361fcdc2c4cd2a0422f9f9b`;
official scoped target receipt SHA-256
`7515e74d6a7ef41d7eb8e1fe5eaf632147aa6381407702826cabdab5a163d860`.

- Exact package entry and derived public wrapper fixture strict ownership
  diagnostics 0. Derived test-only package changed only its manifest entry to
  the fixture; source, dependencies and lock unchanged.
- Focused affected source VM, WBC and native tests: 1/1 each, no unsupported
  or failed tests. Native builds used CWANG=0, plugins off, no C tools.
  Existing exact Git source slots installed separately; compilation transport
  then disabled; native executable ran on empty tool PATH.
- Synthetic actual wrapper source and native fixture stdout bytes identical
  to independently parsed and FFmpeg-decoded source result. 318-byte literal VP8L; exact independent decoded 35 RGBA pixels, all hidden RGB at alpha=0 preserved.
  Independent decoder SHA-256 `591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e`,
  already installed FFmpeg (maintainer-only; no runtime dependency).
- This is a scoped small functional and malformed/budget test, not throughput,
  large data, all-platform, generalized codec, or memory-leak certification.

Generated actual binary SHA-256: `bd2efeaf83765d266b2c18f7e76849639b6e220a3b41ef1e166f2d5b482cb88f`.
Actual source/native hex stdout SHA-256: `a0d3d29c6914720755fe7e662b27a0fa111ef5c7d4c5f4077dccf80f0af2eaa5`.
Actual decoder/structure receipt SHA-256: `e3147bc4fc415ceae7f4a203f2552feef68785270b5c9fdc0ef6d1afbe0cae0b`.

## Exact source and dependency identities

- `src/Webp.wang`: `5ab8ad7556b83330d2ea28f5247c9338cb2ecd3a1e6d62710df54c14206c3484`
- `src/Image.wang`: `e55e2f9bb5603d51c6f4c884c54c6a50076395b121d7a7c52c2e79c23360976d`
- `tests/Webp.test.wang`: `b1f4d84490fd40853ac6b65173a4780e69c1698ab68481e6da52e301a6ea796c`
- `tests/WebpInteropFixture.wang`: `20ddcd174c4c04b6756bedc4c7375a9df7566b2f933bd44809bc0ea374eb119a`
- `scripts/verify-webp-fixture.py`: `13a1c81b856294eccb1f22c1506b95967154a0ad12e7dd3a3118bb55e0bbe21c`
- `wang.lock`: `94fe4c30a81dac6bc4d8e22e3858f6cc3855a55abf1149d4724d519a9eeb36c3`
- `wang-toolchain.toml`: `393ee1301547e9c5fb952f9daa9531eef91db7ae57c2796e5238b7bf45282af3`

## Exact actual scoped evidence SHA-256

- `webp-public-root-check.out`: `7890bfeb50c53caf2734effb640d61f7bbdc8f9dd23d7771ab0af35cb409abb2`
- `webp-public-fixture-root-check.out`: `641eb78c4d8008a2094ac8fdd34cc4c3e5524202c3f443f524c9074452e7545c`
- `webp-vm.out`: `a120ef570a7b975714c5b3142ded4bf5bfd2c4a0c1388948d28444705112fb35`
- `webp-public-wbc.out`: `fa2c06122e991ebf7caeeb3bb289ab3f9b559003dc080191947f81d5d8717681`
- `webp-public-native.out`: `347a1f42285a0d72495abbe992793af40e366b9aa0d78fb81cfe8a967403cdd5`
- `webp-public-native-build.out`: `d302404f6799f50ec6169a40881ec766fd2c7d56fad5ccf6e3d9d80ebd99d445`
- `webp-public-native.hex`: `a0d3d29c6914720755fe7e662b27a0fa111ef5c7d4c5f4077dccf80f0af2eaa5`
- `webp-vm-oracle.out`: `e3147bc4fc415ceae7f4a203f2552feef68785270b5c9fdc0ef6d1afbe0cae0b`
