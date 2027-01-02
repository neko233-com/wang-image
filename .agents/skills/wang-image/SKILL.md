---
name: wang-image
description: "Use bounded Wang-native image codecs, scoped animation cursors and RGBA transforms."
---

<!-- wang-library-agent-skill:v1 -->
# wang-image

Use the exact package API, not a guessed standard-library equivalent.

- Package: `wang-image`, manifest version `0.33.0`, entry `src/Image.wang`.
- Historical catalog source revision: `07719586acd052d1c065fc375c3d4a925bd1fd85` (not the current JPEG checkpoint or a release tag).
- Current qualified metadata baseline: `3230b5fba3cbff02dec7b1a145e11cb46bd2ea85`. Require exact Wang 1.1.0 (`v1.1.0`) from `wang-toolchain.toml`; earlier compiler receipts below are historical.
- Catalog source evidence: `not catalogued (not a runtime proof)` (historical proof may differ from the source revision).
- Declared dependency alias: ByteCodec, exact locked commit `090522f96fb8807257cd5109c7f921a60283caba` on the canonical public repository. Preserve `wang.lock` and the configured shared cache; do not update a mutable branch or substitute a local path for installed evidence.
- Actual [dependency alignment witness](https://github.com/neko233-com/wang-image/actions/runs/53209637719): official Linux x64 Wang 1.1.0, stock `CWANG=0`, one canonical public HTTPS ByteCodec install at the locked commit and frozen offline package-root check (40 modules, 842 functions, 116 structs) plus one new 33-byte PNG IHDR metadata/bad-CRC case in Source/WBC/native (3/3). All failed/skipped/unsupported counts zero; scratch removed. This is not third-party Wang Image installation, compiler-native declaration enforcement, other-platform qualification, or actual image/pixel decoding.
- Read `wang.toml`, `src/Image.wang`, and `README.md` before implementing a consumer; exact signatures and limitations live there. Relative imports are case-sensitive.
- The historical `WangImage = { git = "https://github.com/neko233-com/wang-image", tag = "v0.11.0" }` descriptor selects that old release only, not the current 0.33.0 metadata baseline. For new consumers, select the intended reviewed source or immutable release and verify the exact resolved commit and lock before use. Current baseline does not yet have a separately qualified immutable Image tag/installed third-party consumer. Import with `import WangImage;`. Do not silently update an existing lock.

## Choose the API

`Inspect`, `FormatOf`, `Width`, `Height`

- Check header parse results and dimensions before allocating any image data; use small malformed header cases.

## Boundaries

- `Inspect` is metadata only; `EncodeJpegRgb24` encodes an explicit matte. No generic full decode, rendering, alpha-preserving JPEG or general decompression-bomb defense; the separate exact BMP cohort has bounded pixel/file limits.

## Local validation

- Start with `CWANG=0 wang check . --ownership`; affected groups are `tests/Image.test.wang` and `tests/Jpeg.test.wang`.
- Example from repo root: `wang test tests/Image.test.wang --strict -j 1` and `wang test tests/Image.test.wang --strict --native -j 1`. These are commands, not new verification receipts. Use only the changed test group during development; use explicit synthetic/local service fixtures and remove only owned scratch processes/files.
- If the checked compiler or dependency rejects older syntax, migrate intentionally with tests; never disable ownership to hide a diagnostic. Do not claim TLS, live service, platform or production acceptance beyond actual evidence.

Canonical Pascal entry `src/Image.wang`; older compiler receipts are historical.

Inspect structural header only; PNG IHDR CRC exact, JPEG segment bounds, GIF exact signatures and signed BMP DIB bounds. No pixel decode claim from Inspect. Historical header-only source/native 2/2; current package evidence below.

- `Image.InspectPngHeaderPrefix(data,used)` is the explicit PNG IHDR metadata-only entry for a caller-owned byte buffer. Require `33 <= used <= data.Len()`; inspect only the first 33 bytes (PNG signature, IHDR length/type, 13-byte payload and CRC), with no read beyond the logical extent or full-buffer copy. The unchanged `Inspect` PNG authority validates CRC, dimensions 1..2147483647, legal bit-depth/color-type combinations, compression/filter method zero and interlace 0/1; `HasAlpha` is intrinsic color type 4/6 only, not later transparency chunks. Check `Ok`; a valid header may have no IDAT/IEND or valid image payload at all. Extra capacity or trailing bytes are not inspected, and logical maximum dimensions are not an allocation/decode guarantee. Generic `Inspect`, full image decoders and their behavior are unchanged; no whole-image integrity, pixel, streaming-I/O, memory/CPU timing or throughput claim.
- Actual [scoped PNG prefix witness](https://github.com/neko233-com/wang-image/actions/runs/53243055284): official stock Wang 1.1.0 Linux x64, `CWANG=0`, canonical public HTTPS ByteCodec exact locked commit, frozen offline `wang get .`, successful `wang check . --ownership` (40 modules, 844 functions, 116 structs), and only `PngHeaderPrefixExtentAndAuthority` Source/Native 1/1 each. Tiny inputs up to 39 bytes cover logical used bounds, capacity/tail, invalid header/CRC, legal indexed/alpha formats and maximum logical dimensions. From the ordinary installed project root, use `wang test tests/PngHeaderPrefix.test.wang PngHeaderPrefixExtentAndAuthority --exact --strict -j 1` (add `--native` separately); standalone `wang check <file>` is not an installed-Git project entry. Exact cache and lock unchanged, scratch removed, no WBC, old suite, pixel decode, independent installed Image consumer or other-platform claim.

## Bounded JPEG baseline
- `Image.EncodeJpegRgb24` accepts exact contiguous top-down straight RGBA8, width/height,
  quality 1–100, explicit RGB matte, max output bytes and max 8×8 MCUs. Check Ok before
  consuming Data; rejected data is empty. No file I/O or hidden alpha retention.
- Single 8-bit sequential 4:4:4 scan, standard Annex K quantization and DC/AC Huffman tables;
  no progressive/EXIF/ICC/decode/streaming/throughput claim. Keep the exact ByteCodec lock.
- For affected maintenance, run `tests/Jpeg.test.wang` and actual portable generated
  `tests/JpegFixture.wang` through `scripts/verify-jpeg-fixture.py` on genuinely free
  standard public hosted runner. The latter verifies entropy and FFmpeg decoded RGB; choose explicit `--ffmpeg` and
  `--ffprobe` paths, or `--structural-only-metadata` (report no ffprobe). Actual official
  Apple ARM64 stock0 strict ownership, Source/Native 5 package tests each, five direct
  fixtures byte-identical Source/Native and independently decoded plus ten malformed
  checks. No WBC/other-platform/performance claim; use bounded fixture and avoid routine
  local validation or unverified publication.

- `Image.EncodeWebpLosslessRgba8(rgba,width,height,maxPixels,maxOutputBytes)` produces a real literal-only VP8L lossless WebP, preserving all RGBA bytes including hidden RGB at alpha0. Dimensions1..16384, exact byte count and explicit caps before output; no transform/cache/backrefs/animation/lossy claims. Inspect `src/Webp.wang` and `docs/WebpVerification.md`, use targeted strict, VM/WBC/native controls and optional independent pinned FFmpeg oracle. Never add C/user codec runtime dependency.

- `Image.DecodeBmp` / `EncodeBmpRgb24` / `EncodeBmpRgba32` use top-down RGBA8, exact DIB40 RGB24 matte or V4 explicit RGBA BITFIELDS/sRGB, complete file/stride/mask/extent validation and ≤4,194,304 pixels. Do not infer alpha from RGB32 or claim other BMP layouts. Use `tests/Bmp.test.wang` and old header tests in strict VM/WBC/native; `tests/BmpFixture.wang` output through `scripts/VerifyBmp.py` (optional exact existing `--ffmpeg` path) for independent actual tiny pixels. Runtime never invokes external tools.

- For PNG RGBA8 use `Image.EncodePngRgba8` and `Image.DecodePngRgba8`
  with explicit pixel/byte/work limits. These reuse Wang 1.0.11 stock
  Png/PngCompressed; don't duplicate zlib/filter logic or promise
  palette/gray/RGB/interlace/APNG. Actual Mac CWANG0 strict and 2×3
  PNG tests plus independent 7×5 RGBA oracle; FFmpeg is test-only.

- For TGA use explicit `Image.DecodeTga`, `EncodeTgaRgb24` (matte) or
  `EncodeTgaRgba32` (8 alpha bits), caller pixel/output budgets,
  explicit topDown/rightToLeft/rle. Only truecolor type2/10, complete
  extent and canonical optional footer; no guessed alpha or arbitrary
  metadata. Actual Mac strict and 3×3, four exact FFmpeg/Python fixtures
  test-only. Don't infer arbitrary format from TGA without magic.

- GIF single-image use `Image.DecodeGif(data,maxPixels,maxInputBytes,maxWork)`.
  Full canvas only, global/local palettes, optional transparent palette
  index and interlace; bounded LZW. Animated/multiimage, partial canvas,
  unknown extensions, unsupported disposal and extra bytes explicitly
  refuse. Preserve alpha-zero palette RGB; FFmpeg hidden fill can differ.
  Actual six tests each VM/WBC/native, independent synthetic 7×5 and
  65×65 dictionary/reset references. No animation or external runtime.

- `Image.DecodeJpeg` initial checkpoint was bounded baseline gray/JFIF YCbCr 444/422/420, single scan, strict input/pixel/MCU caps and opaque owned RGBA8. Initially refused non-JFIF color, progressive, restart, EXIF/ICC/Adobe/CMYK and unknown markers; see current extension below. Share JpegMath with encoder; do not duplicate transform constants or invoke external codec at runtime. Actual Mac strict0 + old3/new5 each3, independent analytic pixels and real external JFIF fixture VM/native exact; cross-decoder RGB differences explicitly measured, not general JPEG parity.

- `Image.DecodeWebpLossless` historical no-transform VP8L one-group entropy/LZ/cache checkpoint: exact RIFF/chunk/bit extent, canonical complete Huffman (single effective leaf for RFC-allowed duplicate simple symbols), bounded length/distance/overlap/color-cache, preserve hidden alpha-zero RGB. At that checkpoint transforms/multi-group/VP8 lossy/VP8X/animation refused; see current extension below. No external runtime. Official Mac strict0 and old1/new4 each three modes, independent 68/70 B fixtures and duplicate symbol exact external FFmpeg. No generalized WebP promise.

- `Image.CropRgba8`/`OrientRgba8`/`ResizeRgba8` provide bounded owned tight top-down RGBA8; rotation then destination flips, mode0 nearest, mode1 alpha-correct code-value bilinear, mode2 linear-sRGB Q16. Preserve identity hidden color, filtered alpha0 canonical zero. Explicit byte/pixel budget ≤16MiB/4M; independent `scripts/ImageTransformReference.py` and affected tests actual Mac3×3 strict0. No ICC/arbitrary affine/throughput/other-platform or external runtime.

- Prior one-group VP8L checkpoint additionally admits all four inverse transforms (predictor0–13, signed color, subtract-green, palette delta/bundling and out-of-table transparent black), nested entropy with one reader, reverse unique transform order. One spatial entropy group at that checkpoint; see spatial extension below. No VP8 lossy/VP8X/animation. Official Mac strict295/17 and 27 each VM/WBC/native, independent 18 normative and 3 real cwebp streams FFmpeg exact including hidden RGB. Developer-only reference scripts, no external runtime or full WebP/performance promise.

- Current spatial VP8L groups: bounded 128, exact R×256+G, nonrecursive nested map and shared reader, 5 trees/group, map/table work charged, cache per image, LZ uses token starting pixel group. Old transforms unchanged. Actual Mac strict297/17 and30×3 incl exact two-group/LZ crossing and cap/work; independent FFmpeg exact198/234 B. No VP8 lossy/VP8X/animation, full conformity or performance/other-target.

- `Image.NewGifAnimation` owner-local bounded cursor, old still DecodeGif unchanged. Exact shared LZW raster, partial frames/global-local palette/transparent overlay/disposal2 &3, explicit transparent-black or opaque global background, exact centisecond time/loop metadata only, no auto loops. 4M canvas/16MiB source/100M cumulative work/4096 frames; one canvas and bounded prior rectangle, detached delivered frame. Actual old6/new3 each3 standalone and public package strict306/17 and independent FFmpeg transparent mode alpha/visible RGB exact; hidden RGB/opaque policy distinct. No encoder/player/external runtime.

- Current baseline JPEG adds exact DRI/RST cycle/MCU alignment/DC reset; explicit bounded EXIF IFD0 LE/BE orientation SHORT1 1–8, raw pixels/dims unchanged and other entries never dereferenced. No progressive/multiscan/recovery/ICC/Adobe/CMYK or automatic rotate. Actual Mac strict310/17 and16×3 incl encoder old3/decoder5/new restart4/EXIF4; genuine cjpeg restart444/420 exact Wang VM/native and independently measured FFmpeg RGB differences, alpha255. Maintainer-only scripts, no external runtime or broad JPEG/throughput promise.

- v0.4.0 exact source candidate qualification: official Wang1.0.11 Mac ARM64 CWANG=0 strict310/17, all16 files 69 each Source/WBC/native; exact locked source receipt above, separate immutable tag-installed consumer before release. Prior v0.3.0 immutable. Respect bounded codec subsets and explicit unsupported, developer-only external references, no runtime external program or other-platform/performance claim.

- TIFF classic `DecodeTiff` initial uncompressed single-IFD 8-bit gray/RGB/unassociated RGBA, ordered strips and strict bounds/nonoverlap; orientation metadata only. Do not claim generic TIFF, compressed/associated alpha/BigTIFF/ICC or automatic sniff. Retain independent five synthetic complete RGBA fixtures and exact malformed tests; no external runtime.

- Historical initial SOF2 Ah=Al0 profile shares baseline parser/reader/IDCT and centered chroma; bounded complete band/EOB/restart and no partial preview or arbitrary progressive claim in that initial scope. Retain exact 12+16 regression and independent djpeg/FFmpeg reconstruction differences; no external runtime.

- APNG `NewApngAnimation` strict default-included intrinsic RGBA8, exact chunk CRC/seq/geometry/count, bounded per-frame minimal PNG via sole existing PngCodec, detached canvas/source/affected PREVIOUS backup and explicit code-value SOURCE/OVER/disposal. Delays/loop metadata only; no excluded default/ancillary/ICC/other pixels, encoding or external runtime claim. Preserve independent four exact RGBA scenes and malformed/work checks.

- Current explicit SOF2 `DecodeJpegProgressive` adds bounded ordered Ah/Al successive approximation through full Al0 using the same coefficient/entropy/IDCT authority. Preserve DC signed low bit, AC existing magnitude/new sign/ZRL/EOBRUN/restart, complete coverage and exact independent default/hand cases; no partial preview, general JPEG, arithmetic/12-bit/ICC or external runtime. Current 10+12+16 ×3 actual scope.

- Current TIFF classic `DecodeTiff` also admits compression32773 PackBits on the same bounded profile. Shared per-row preflight/decode parser, literal/repeat/no-op exact row/strip consumption and sole row color conversion; no LZW/Deflate/tiles/other TIFF claim. Retain new9 + prior19 ×3 and independent all3 complete compressed RGBA, no external runtime.

- v0.5.0 exact aggregate: official Wang1.0.11 Mac ARM64 CWANG=0 strict350/19, all23 files132 ×3 (396) no failed/skipped/unsupported, receipt SHA256 `1e450c5a87c1652d05aac9625bd879d4781e4d6a8061761a95eb9f5d3345c17c`. Independent installed tag consumer required for release record. Scope remains explicit and bounded; no external runtime.

- Development `Image.NewWebpAnimation` admits bounded VP8X/ANIM/ANMF only lossless VP8L frame payloads through sole existing decoder; exact extent, actual alpha, bounded source/canvas and detached per-frame output, explicit ANIM background, SOURCE or rounded code-value/linear-sRGB OVER; WebP double-zero canonical vs retained APNG policy. Shared FrameCanvas/sRGB LUT for APNG and transforms, retain actual9+3+13+3 ×3 (84). Maintainer real 334B four-frame and12 independent exact normative snapshots; exact external rounded/hidden/background policy differences recorded separately. No lossy VP8, arbitrary chunks/codec/playback/other platform or external runtime claim; stable v0.5.0 unchanged.

- Development `Image.DecodeTiffDeflate` explicit compression8/Predictor1 on existing classic ordered 8-bit chunky strip profile, sole stock Zlib exact window and sample extent, parent range/work preflight, per-strip validation and no partial output. Old DecodeTiff scope unchanged. Actual13+28 ×3, independent3 complete FFmpeg RGBA; no LZW/Predictor2/32946/tiles/other TIFF or runtime external claim. Stable v0.5.0 unchanged.

- Development TIFF8 `DecodeTiffDeflate` now supports Predictor2 horizontal per-channel modulo256 row-reset on existing 8-bit chunky scope, exact additional sample-work precharge and one shared row scratch/colour authority. Legacy API unchanged; actual5+41 ×3 and independent4 full RGBA, no other predictors/compression/codec or runtime dependency. Stable v0.5.0 unchanged.

- v0.6.0 exact aggregate qualification: official Wang1.0.11 Mac ARM64 CWANG=0 strict369/22 zero; all27 files162 each Source/WBC/native (486), zero failed/skipped/unsupported, receipt SHA256 `b2ab2f7a88eab5182a86560219c8250fdb5fb8f9c6707e019369fb44e7a4d281`. New lossless animated WebP and TIFF compression8 predictor1/2 scopes only; separately installed tag consumer needed for release record, prior v0.5.0 immutable. Keep all prior codec bounds and external tool verification-only.

- Development `Image.NewApngWriter` known full-canvas RGBA8 frame count (1–256), explicit SOURCE/NONE + rational delay, exact preallocated bounded encoded output32MiB and stock PNG/CRC/checked IDAT authority, current encoded PNG only and detached final full Slice. No partial publication on incomplete/cancel; invalid frame retryable, no raw history or zero-copy/file I/O/bitrate claim. Actual new4+APNG13+PNG2 ×3, independent full334B wire/three complete RGBA exact FFmpeg and4228B stored block boundary. No arbitrary APNG encoder/GIF/runtime external/hardware scope. Stable v0.6.0 unchanged.

- Development `Image.NewGifIndexedWriter` explicit opaque indexed GIF89a, global RGB 2–256 power-of-two palette, known full canvas count1–256, caller index/centisecond delay/loop. Sole existing DecodeRaster retained, bounded inverse LZW 4096 codes/8192 epoch hash slots, exact delayed width/clear/EOI and subblocks, private current compression before commit, ≤16MiB output, detached Finish only. Actual new4+old9 ×3, independent117/138/12035B wires, 8192-pixel widths9–12/3 clears and exact external full RGBA; no implicit quantization/alpha/file I/O/throughput/runtime external. Stable v0.6.0 unchanged.

- v0.7.0 exact aggregate qualification: official Wang1.0.11 Mac ARM64 CWANG=0, Git-only PATH/transport disabled, strict401/22 zero; all29 files170 each Source/WBC/native (510), zero failed/skipped/unsupported, receipt SHA256 `10fc520b294387e913ec9c79cb452b97e2059565c561b3892164cf5405e15b68`. New native full-canvas RGBA8 APNG and explicit opaque indexed GIF writer only; no implicit quantization/alpha, arbitrary encoder, throughput or external runtime. Separate exact installed tag consumer required for release; prior v0.6.0 immutable.

- Development `Image.NewWebpAnimationWriter` full SOURCE/no disposal lossless RGBA8, known1–256 frames, explicit 24-bit ms delay/16-bit loop and ANIM BGRA metadata, OR actual frame alpha. Shared sole literal VP8L still encoder/encoded length, checked nested chunk and exact bounded RIFF32MiB/4M pixels/2e9 abstract work before allocation, current encoded still and detached final Slice only. Actual3+old10 ×3, independent686B full wire &202B still frames Pillow/webpmux/FFmpeg exact full RGBA, opaque metadata/max delay control. No arbitrary partial/OVER/lossy/bitrate/zero-copy/playback/file I/O/runtime external. Stable v0.7.0 immutable.

- Development `Image.NewGifTransparentIndexedWriter` exact binary transparency only: one explicit canonical RGB000000 global index, same background index and full-canvas disposal2, same LZW/writer as opaque path. Cursor backgroundMode0 canonical transparent black each prior clear; mode1 explicit opaque distinct. Actual3+prior13 ×3 and independent118B full wire, Pillow full RGBA exact, FFmpeg visible/alpha exact with33 hidden component differences. No implicit quantization/partial alpha/other disposal/OVER or runtime external; old opaque wire and stable v0.7.0 unchanged.

- v0.8.0 exact aggregate qualification: official Wang1.0.11 Mac ARM64 stock0, Git-only PATH/transport disabled, strict417/22 zero,31 files176 each Source/WBC/native (528), zero failed/skipped/unsupported; receipt SHA256 `83443531c345d44cdb936314724e53bb16b16dea18db3886fa3ce2e5140d1acd`. New full-canvas lossless animated WebP and explicit binary-transparent indexed GIF only; no implicit quantization/partial alpha/other profile/throughput or external runtime. Separate exact installed consumer required before stable release, prior v0.7.0 immutable.

## Opt-in GIF palette
Build a bounded global palette with `Image.NewGifPaletteBuilder(entries,threshold,matte,maxSamples,maxWork)`, sample selected RGBA8 frames through Add, then Build once. 2–256 power of two, cumulative ≤4M pixels, fixed RGB5 histogram + weighted median boxes, deterministic stable ties/means. Explicit threshold0 opaque matte; threshold1..255 reserves canonical transparent black index0, alpha<threshold transparent, other pixels matte. Map each frame via `Image.MapGifPalette` same explicit policy, exact nearest RGB squared distance/lower-index ties, caller work cap, detached indices and retained composited RGB error counts. Pass palette+indices to existing indexed writer; no hidden automatic quantization, alpha fidelity, dither, arbitrary quality, raw frame retention or external runtime. Actual official1.0.11 strict zero, 20×3 affected; stable0.8 unchanged.

- v0.9.0 exact aggregate: official Wang1.0.11 Mac ARM64 stock0/Git-only PATH and transport disabled, strict435/23 zero;32 files180 each Source/WBC/native (540 actual), no failed/skipped/unsupported; receipt `e94f201c42fa5af0fa74c43286c132907fa1d98822a2d90f8a5019952047e79a`. Explicit opt-in GIF global palette/index mapping, bounded lossy code-value/alpha policy and tiny reference errors only. Prior0.8 immutable and independent tag-installed consumer required.

## Explicit compressed PNG
`Image.EncodePngCompressedRgba8` separately opts into deterministic per-row filter0–4 and single fixed-Huffman greedy verified LZ77 zlib block; ≤4M pixels/output≤32MiB/abstract work2e9. Existing stored output unchanged; noisy inputs may expand, no hidden fallback/metadata/interlace/dynamic trees. Uses stock checksum and decoder; shared owner-local frame PNG construction with APNG. Exact RGBA including hidden alpha0. Actual strict459/24 zero and 27×3 affected, tiny oracle/wire/size/timing only; no throughput or external runtime. Stable0.9 unchanged.

Use one `Image.NewPngCompressor()` per worker for repeated still images. Its
`Encode(rgba, width, height, maxPixels, maxOutputBytes, maxWork)` follows
`Image.EncodePngCompressedRgba8` exactly. Each successful PNG is independent
of later calls. The worker retains a 256 KiB dictionary and the largest
filtered and compressed buffers requested. A smaller limit still applies
on the next call. Avoid concurrent use of the same worker.

For a fixed atlas, use the page update API. It retains at most one pending
and one committed record per scanline. The reader rechecks all IHDR and IEND
bytes using its own CRC table on every frame. For changes here run the
`PngCompressor`, `PngAtlasPatch` and `PngAtlasRead` cases in VM and native modes.

## Explicit compressed APNG
`Image.NewApngCompressedWriter` same full SOURCE/NONE owner, 1–256 frames, explicit duration/loop, variable single IDAT/fdAT via sole explicit fixed PNG compressor and stock checked container/CRC. ≤4M pixels/32MiB output, reserve future min frame/IEND, cumulative accepted work and bounded retry/cancel/exact finish, no all-frame raw retention or hidden fallback. Old stored writer unchanged. Actual30×3, exact tiny independent RGBA and wire1500/425/3376 bytes only; no bitrate/throughput/physical/runtime claim. Stable0.9 immutable.

- v0.10.0 exact aggregate official Wang1.0.11 Mac ARM64 stock0, Git-only PATH and transport disabled, strict465/24 zero;34 files191 each Source/WBC/native (573 actual), no failed/skipped/unsupported, receipt `1bb535756c83f63c83c95b674a308778b80264a8740bf6e150dab28901d6813e`. Explicit fixed compressed PNG/APNG, old stored and prior scopes preserved, exact tiny byte/alpha and timing results only; no hidden fallback/runtime/throughput. Prior0.9 immutable, independent tag-installed gate required.

## Large RGBA8 texture pages
Use `Image.PlanPngLargeCompressedRgba8(w,h,maxPixels,maxOutputBytes,maxWork)`
before allocating a packed texture. Encode tight straight RGBA8 with
`Image.EncodePngLargeCompressedRgba8(pixels,w,h,maxPixels,maxOutputBytes,maxWork)`.
Read with `Image.DecodePngLargeRgba8(png,maxPixels,maxInputBytes,maxWork)`.
To compare with an existing RGBA8 buffer, require an empty error from
`Image.VerifyPngLargeRgba8(png,rgba,w,h,maxPixels,maxInputBytes,maxWork)`.
The independent scanline path validates all channels and the envelope
without retaining another decoded image. Keep the stock decoder for other
layouts. Check `PngAtlasEncode` against stock and `PngLargeRead` for
tampering, repeated rows, fallback and transparent RGB. Atlas compression
can change PNG bytes. Ordinary PNG and APNG must retain their contracts.
Each edge is 1–8192, up to 67,108,864 pixels, 32 MiB encoded and 16 billion
abstract work units. The plan bounds arithmetic. Noisy pages may still hit
`OutputLimit`. Reject a failed page without publishing its partial stream.
An 8192² decoded surface alone occupies 256 MiB. Budget for additional
decoder scratch and retained surfaces. Prefer smaller pages on mobile.
Preserve the lower ordinary PNG and landscape row limits. Run scoped
`tests/PngLarge.test.wang` and `tests/PngRows.test.wang` with
`CWANG=0 wang test FILE --strict -j 1` and again with `--native`.
For an optional native 4096² in-memory check see `tests/PngLargeProbe.wang`.

For a mutable atlas use one owner-local `Image.NewPngAtlasRgba8(w,h,w*h,33554432,16000000000)` per page.
Call `Encode(rgba)` first. Pass a full canvas and one 0/1 byte per scanline
to `Update(rgba,dirtyRows)`. Mark every changed row including extrusion.
Unmarked rows keep committed pixels. The owner validates adjacent clean
rows and also re-encodes each dirty interval's successor. Reject
`StaleBorder` without publishing. `Snapshot()` copies the last verified
PNG. `EncodedBytes()` reports its size. Budget the compressed rows,
per-row metadata, up to 2 MiB each for active and staging checkpoints,
2 MiB of active padding, 8 MiB of retained inactive chunks and detached
outputs. Only the exact IDAT prefix participates in replay, checksums
and publication. Exercise growth, shrinkage and failed retries with
PngAtlasPatch. The staged IDAT indices follow the edit order and exchange
with the committed indices only after assembly. On a moving strip, reuse
the validated compressed length, work cost and Adler prefix strictly before
its first predictor row. Rewind on earlier edits and invalidate the checkpoint
when replacing the baseline. Keep source and native PngLargeRead coverage for
fixed-code lookup, overlapping matches and final short vectors.
At widths of at least 256 pixels also budget 132,248 bytes for the fixed
token table and 65,536 typed dictionary slots per active encoder. Keep
row history independent. Check `WideRowsRemainBitExactAfterLimitedRetry`
in PngAtlasEncode when changing fixed tokens, reservoir widths or dictionary
reset. The reader only loads a word through SIMD inside the admitted input
window. Keep the scalar tail, canonical EOB and distance checks.
Check `tests/PngAtlasPatch.test.wang` in strict
VM and native modes, including repeated rows in disjoint bands.

## Sequential PNG rows
`Image.PlanPngRows` pure virtual up-to-8K landscape arithmetic, `Image.NewPngRowWriter` sequential Header/Append(rowIndex,tight RGBA8)/Finish owned incomplete-until-IEND chunks. Previous row only, shared fixed compressor/filter/CRC/rolling Adler; independent rows and empty stored alignment only, no pixel stored fallback. ≤33,177,600 logical pixels/160MiB logical output/8b abstract work; cap/future min/strict sequence/retry/cancel. No full raw/output accumulation or one-shot file/capture claim; stable1.0.11 Linux held writer requires exact total, Mac/Win unsupported. Caller commits transaction only after complete. Actual34×3 and tiny wire/full RGBA/virtual4K8K only, no large test or throughput/device. Stable0.10 unchanged.

- v0.11.0 exact aggregate official Wang1.0.11 Mac ARM64 stock0, Git-only PATH/transport disabled, strict490/25 zero;35 files195 each Source/WBC/native (585 actual), no skipped/fail/unsupported; receipt `feff7fbd9fb9331d98ae43a94a75f8e543a1d1dfed7ee9db5ff59949158263a4`. Sequential row chunks and virtual landscape4K/8K arithmetic only, no whole output/file/capture/throughput, previous0.10 unchanged; exact independent tag-installed gate required.

## Classic TIFF RGBA8 exporter
`Image.EncodeTiffRgba8` explicit LE/BE and rowsPerStrip, one sorted12-tag classic TIFF IFD, uncompressed tight straight RGBA8 ExtraSamples2, Orientation1. Exact 166(+8*strips if multi)+4*pixels bound, ≤4M px/32MiB/4096 strips, cap before allocation, exact detached result incl hidden alpha0. No compression/BigTIFF/metadata transform/file publication/capture/runtime external. Actual5+46 each three modes strict493/25, independent four wire/complete RGBA incl initial external invocation correction. Stable0.11 immutable.

- v0.12.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict493/25 zero, 36 files200 cases each Source/WBC/native (600 executions), no failure/skip/unsupported, receipt `b8afd5fe182cca049931edf671787fcec548ca4741a3e047a86c14ae6c3b8023`. Prior0.11 immutable; only classic RGBA8 export added, exact synthetic full wire/pixel and cap, no broader performance/runtime claim. Independent tag install required.

## Explicit TIFF Deflate writer
`Image.EncodeTiffDeflateRgba8` explicit compression8 per-strip sole fixed zlib, Predictor1/2 row reset modulo256, shared raw IFD owner; old raw wire unchanged. LE/BE straight RGBA8 orientation1 ≤4M/32MiB/4096 strips and checked work≤2b. Exact odd inter-strip pad outside count, preflight cap/future minimum, one strip scratch and detached complete output, no fallback/metadata/device/file/throughput/runtime external. Actual90×3 then test-only six×3 incl one extra odd-pad, independent five full RGBA wire references. Stable0.12 immutable.

- v0.13.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict496/25 zero, 37 files206 each three modes (618 actual), no failure/skip/unsupported, receipt `b495bdf067eff69c1ca524403ac8817cd56f21907f2cd8c3c564c92b2478dfeb`. Prior0.12 immutable; only explicit fixed Deflate TIFF Predictor1/2 export added, independent five tiny exact wire/full RGBA, no generalized format/device/performance/runtime claim. Independent tag install required.

## Explicit baseline JPEG 4:2:0
`Image.EncodeJpeg420Rgb24` separate 16×16 MCU (Y4/Cb/Cr), clipped same 2×2 chroma half-up after matte, edge replication, sole prior Q14/quant/Huffman/entropy. Old 444 bytes/rejections unchanged. ≤4M px/32MiB, caller maxMCUs/bounded scratch and exact detached output. Actual4+38 ×3, exact independent wire and own decoded bytes for both sampling, tiny size/error tradeoffs and external centered-vs-alternate chroma differences disclosed. No implicit sampling, alpha, quality/performance/runtime or progressive encoder. Stable0.13 immutable.

- v0.14.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict499/25 zero, 38 files210 each three modes (630 actual), no failure/skip/unsupported, receipt `6e04659556a020828fd219594af0572f36da6d1abe30c720809e5f6a77441a98`. Only explicit baseline JPEG420 matte added, old444 exact, independent tiny dual sampling wire/own decode and disclosed external chroma/size/error tradeoffs. Prior0.13 immutable, independent tag install required.

## Explicit baseline JPEG 4:2:2
`Image.EncodeJpeg422Rgb24` 16×8 MCU Y2/Cb/Cr, horizontal clipped chroma half-up, common private sampling pairs (1,1)/(2,1)/(2,2), matte/edge/Q14/Huffman sole existing authority. Old444/420 exact bytes/refusals, ≤4M px/32MiB/caller maxMCU, bounded scratch, detached complete output. Actual4+42 each3 and prior oracle byte-identical, tiny 444/422/420 measured size/error and external chroma differences only, no general quality/ratio/throughput or external runtime. Stable0.14 immutable.

- v0.15.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict502/25 zero, 39 files214 each three modes (642 actual), no failure/skip/unsupported, receipt `8d28a57b0aaa6accaa70cf60e2630a1103877e6c381b9c51a6184a3998ef1fd4`. Only explicit baseline JPEG422 matte added, prior444/420 exact and default oracle byte-identical; three tiny exact wire/own decode and policy-specific size/error only. Prior0.14 immutable; independent tag install required.

- Explicit development `Image.PlanBmpRows` / `NewBmpRowWriter`: known-total top-down V4 sRGB unassociated BGRA32 chunks, input tight straight RGBA8, widths≤7680/heights≤4320 and exact `122+4*w*h≤132710522`. Header once, sequential zero-based rows detached, wrong extent/order retry, Finish empty receipt only after exact complete, Cancel no rollback of returned bytes. No retained raw rows, whole image allocation, sink/capture or actual large-data claim. Old whole-file caps unchanged. Caller transaction boundary; developer-only tiny oracle `scripts/BmpRowsReference.py` uses Pillow/pinned FFmpeg, no runtime dependency.
  Actual three new + old BMP3/Inspect2 each Source/WBC/native, strict517/25 zero. Independent tiny Pillow full RGBA both; FFmpeg mixed exact and known all-transparent single alpha255 vs normative0 explicit. No general parity.

- v0.16.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict517/25 zero, 40 files217 each three modes (651 actual), no failure/skip/unsupported, receipt `2bdd74b4ef3fb46fd2088c2ef473513e05a1de7499c316dec273b087227c6b01`. Only explicit known-total V4 BMP rows added; old whole bytes/caps preserved and virtual4K/8K only. Independent tag install separate. Prior0.15 immutable.

- Development `Image.NewBmpRowReader(header,declaredTotal,maxPixels,maxInputBytes)` strictly matches V4 top-down declared 122-byte header and nonzero exact payload, same existing parser/geometry and symmetric swap. `Read(index,bgra)` exact sequential tight row to detached straight RGBA incl hidden, order/extent retry no advance, Finish empty receipt only after complete, Cancel doesn't revoke. Caller owns framing/transaction; no file provenance or arbitrary fragmentation; old whole decode zero image-size and caps unchanged. Virtual ≤7680×4320 only (actual 122-byte headers); new4+prior8 each Source/WBC/native, strict532/25 zero, independent exact earlier 146/126-byte wire. No large raw allocation/file/provider/capture/performance/runtime external claim.

- v0.17.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict532/25 zero, 41 files221 each three modes (663 actual), no failure/skip/unsupported, receipt `da2ba12438b46a55cd8fe71feca0f93d2f855159c759c1eacab1a5d16f0585f4`. Explicit caller-framed V4 BMP row reader only, prior decoder/writer unchanged and virtual4K/8K header-only. Independent tag install separate. Prior0.16 immutable.

- Development `Image.EncodeTgaGray8` exact one unsigned scalar byte/texel caller buffer to type3 raw/type11 RLE; depth8 attr0 and original orientations/footer, same existing packet/offset/caps. `DecodeTga` adds gray→owned straight opaque RGBA with equal RGB, no implicit luminance/alpha16/palette/other profiles. Existing truecolor2/10 exact behavior retained. Raw44+pixels, RLE conservative44+2*pixels and exact preflight, ≤4M px. Developer tiny wire/full RGBA comparisons only, no runtime external dependency, hardware/large allocation or performance claim.
  Actual gray3+truecolor3 each Source/WBC/native strict534/25 zero; 5 exact tiny wire and FFmpeg complete RGBA, Pillow four non-RTL complete exact, stress258 pixels only. No broader conformance or performance.

- v0.18.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict534/25 zero, 42 files224 each three modes (672 actual), no failure/skip/unsupported, receipt `bf89818e5a1d56d34d25c0789b8cb08982e16c0587a8d3531dfd75a4662ada1e`. Explicit caller gray8 TGA type3/11 raw/RLE only, prior truecolor byte/caps preserved. Tiny external reference only; independent tag install separate. Prior0.17 immutable.

- Development `Image.EncodeTgaIndexed8` explicit tight index8 plus 1..256 caller RGB24 palette, origin0 and all indices validated before allocation. Opaque map BGR24 type1/9 depth8 attr0 same directions/footer and scalar packets per row≤128. `DecodeTga` detached top-down RGBA alpha255 with preflight all stored literal/run indices. Duplicate colors retain original index identity; no implicit quantization/palette alpha/origin variation. Exact raw44+3*entries+pixels, RLE upper44+3*entries+2*pixels and exact output preflight. Prior gray/truecolor wire/caps unchanged. Tiny developer-only comparisons, no runtime external/physical hardware/provider/large allocation or perf claim.
  Actual indexed3+gray3+truecolor3 each Source/WBC/native strict536/25 zero; six tiny exact wires and FFmpeg RGBA, Pillow five non-RTL; max258px stress. No broad conformance/perf.

- v0.19.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict536/25 zero, 43 files227 each three modes (681 actual), no failure/skip/unsupported, receipt `91b6fa4e1d33c0865b2030f4f84d5011a1d68acb6b379279534969df4b41fef0`. Only explicit opaque indexed8 TGA type1/9 caller palette, old gray/truecolor byte/caps preserved. Tiny external reference only; independent tag install separate. Prior0.18 immutable.

- Development `Image.DecodeTiffLzw` exact TIFF6 compression5 MSB-first canonical early-width clear256/EOI257, exact output/end/pad, exhaustion Clear/EOI, no LSB or LZW encoder. Same classic ordered strips gray/RGB/unassociated RGBA8/Predictor1/2 and checked 4M/32MiB/4096, per strip≤500m total≤2b; one ≤16MiB strip scratch + row, no partial. Shared sole GIF dictionary (early/late), original GIF framing/palette/interlace/output/error/work and writer retained. Actual six new+GIF20/TIFF57 each Source/WBC/native strict550/26 zero, four independent complete RGBA incl own libtiff predictor2, tiny only. No general codec/hardware/throughput/runtime external claim.

- v0.20.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict550/26 zero, 44 files233 each Source/WBC/native (699 actual), no failure/skip/unsupported, aggregate `69d37de163e3f727af616c68bd671469cdb2a6c851ff9238eeeaafe5bf89816e`. Only bounded TIFF6 compression5 MSB early-change decode, shared GIF dictionary retains late-width behavior; existing single-IFD chunky gray/RGB/RGBA8 predictor1/2 subset. No TIFF LZW encoder, general TIFF, external runtime/hardware/performance; independent tagged consumer separate. Prior0.19 immutable.

- Development `Image.EncodeWebpCompressedRgba8` explicit fixed-tree greedy still VP8L lossless RGBA8, hash last-position verified full values including hidden, 3..4096 match/32768 distance, exact two-pass extent with bounded table, pixel/output/work caps and no fallback. Shared existing VP8L header/prefix decoder; literal/animation exact old wire. No transform/cache/adaptive/lossy/implicit quantization. Actual new6+old43 each three modes, strict562/27 zero, receipt `e90b07392be00a9ed2ed99cfd9b97ee5eb13c37bb927edafb7609d24474b33b8`; independent tiny four exact hidden-inclusive RGBA Pillow/libwebp+FFmpeg, literal versus compressed size includes expansion. No generic compression/performance/physical or external runtime. v0.20 immutable.

- v0.21.0 exact Wang1.0.11 Mac ARM64 CWANG=0 strict562/27 zero, 45 files239 each Source/WBC/native (717 actual), aggregate `0535dd1c742bf543608aaa38c37b1edb2849ad14924021e7a28fd8a164830c6c`, no failure/skip/unsupported. Only opt-in still fixed-tree greedy VP8L lossless, old still/animation literal bytes retained; tiny compressed/literal includes expansion, no typical quality/performance/hardware. Independent tag-installed separate. Prior0.20 immutable.

- Development `Image.NewWebpCompressedAnimationWriter` explicit full-canvas SOURCE/no-dispose compressed lossless VP8L using sole still codec and shared exact ANMF mux incl odd inner zero pad, actual frame alpha OR and preserved BGRA/delay/loop. Caller cap≤32MiB, reserve future min204/frame and work; retry before progress, finish exact used detached RIFF, no raw frame history. Prior literal still/animation exact bytes/work. Actual new4+old49 each3 strict569/27 zero, receipt `374101a23d3d1ca652d5206d1ec3fd082ed65f6bdf8e630cfeb652cb1a8b5a2c`, tiny mixed874/1190 and retry688, opaque248, Pillow full animation RGBA incl hidden/timing and extracted webpmux+FFmpeg full RGBA. No typical ratio/performance/physical or external runtime. v0.21 immutable.

- v0.22.0 official Wang1.0.11 Mac ARM64 CWANG=0 strict569/27 zero, 46 files243 each three modes (729 actual), aggregate `67f2f381006a810dfe23f08d0bbe5539bc56796082376e2509e09572ca242e54`, no fail/skip/unsupported. Only explicit compressed full-canvas SOURCE/no-dispose VP8L animation, prior literal exact. Tiny874/1190 evidence with complete hidden RGBA/timing; no typical ratio/quality/playback/hardware. Independent exact installed separate; prior0.21 immutable.

- Development `Image.DecodeJpegExifBaseline` explicit Exif-only SOF0 centered422/420, unique Exif APP1, no JFIF, bounded IFD0 position531 absent default1 or unique SHORT1 value1; co-sited/reserved/malformed/duplicate refuse. Same sole baseline tables/entropy/DRI/planes/Compose, raw orientation metadata and dimensions; legacy JFIF/progressive unchanged and ignores531. Other IFD entries never dereferenced; no general Exif/JPEG/auto-transform. Actual6+46 each three modes strict572/27 zero receipt `d7a87ee821a51caedae95b952023fa371f22b4a0070de453472a2fcbd6e0bd48`; five own tiny analytic/genuine DRI fixtures exact same JFIF/Exif output, independent developer actual metrics differ per decoder, no typical quality/physical/perf/external runtime. v0.22 immutable.

- v0.23.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict572/27 zero, 47 files249 each three modes (747 actual), aggregate `2bb462ab2adfbe48684ee3864777f1deb57cfe2994941f0e25a685f18b07c199`, no failure/skip/unsupported. Only explicit Exif-only centered SOF0 422/420, raw orientation unchanged; older JFIF/progressive exact. Tiny same own JFIF/Exif and independent decoder per-fixture metrics, no general parity/quality/camera/performance. Independent exact tagged consumer separate; prior0.22 immutable.

- Development `Image.DecodeTiffRawTiles` compression1/predictor1 and `Image.DecodeTiffDeflateTiles` compression8/predictor1/2 explicit TIFF6 chunky8 gray/RGB/unassociated RGBA full tiles with same IFD/range/row/stock Zlib authority. Tile multiples16, ordered disjoint ranges, no strip mix, full padded extent then visible crop, orientation raw; visible/per tile4M, cumulative padded8M, ≤4096 tiles/32MiB, conservative work preflight, old strips exact. Actual5+63 each3 strict576/27 receipt `a68d5894e589ba76d454fc1c5bf9cc717980412b05097457fcb54f132bd47b34`, four tiny complete visible RGBA exact independent and Pillow/libtiff including hidden, FFmpeg exit0/length correct but all four pixel outputs different, no parity claim. No other codecs/encoder/general TIFF/sparse/pyramid/large/physical/perf/external runtime. Prior0.23 immutable.

- v0.24.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict576/27 zero, 48 files254 each three modes (762 actual), aggregate `b3937edd182f871413c5ffd86c31054053cedfcaae165e5499440c37f62c59eb`, no failures/skips/unsupported. Explicit TIFF6 raw/Deflate full padded tiles and visible crop only, prior strips unchanged, Wang/Pillow/libtiff exact tiny independent outputs, pinned FFmpeg difference explicitly recorded. No broad/large/physical/perf or external runtime. Independent exact tagged consumer separate; prior0.23 immutable.

- Development `Image.DecodeRadianceRgbe` explicit modern planar RLE Radiance HDR, exact #?RADIANCE/#?RGBE + unique FORMAT and comment-only bounded header, -Y +X, width8..16384, ≤4M pixels/32MiB input, all packet lengths/planes/EOF validated before detached interleaved RGBE8. Separate `RadianceRgbeToRgbF32Le` exact interleaved RGB IEEE midpoint E0 black else(M+.5)×2^(E−136), finite exact subnormal/normal integer bits, ≤50,331,648B output. No legacy/flat/XYZE/alternate orientation/exposure/colour/gamut/tone map/alpha/GPU. Actual4+5 each3 strict589/28 receipt `2bef2eb8272fabaa07e10f98f6fee87874c15bef80021cf29a345c2826bb7d19`, two tiny155/247B independent RGBE/midpoint exact, developer FFmpeg both exact separate lower-edge not midpoint. No renderer/physical/large/perf/external runtime. Prior0.24 immutable.

- v0.25.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict589/28 zero,49 files258 each three modes (774 actual), aggregate `c60967553840a1e60804a9cb440c00cb4bc668deeb9090ea8a252f16cc2eccdc`, no failure/skip/unsupported. Modern Radiance RGBE explicit and separately selected midpoint RGB Float32 LE, exact two tiny independent fixtures and FFmpeg lower-edge difference, no implicit color/exposure/legacy/general HDR/GPU/renderer/large/physical/perf/external runtime. Independent exact tag-install separate; prior0.24 immutable.

- Development `Image.DecodeQoiRgba8` and `Image.EncodeQoiRgba8` explicit QOI1.0 six opcodes, exact header/end/extent/64-cache/mod256/run≤62, strictly descriptive channel3/4 (3 opaque only) and colorspace0/1, hidden straight RGBA exact. ≤4M/32MiB, decode preflight, deterministic two-pass exact encoder≤22+5px, encoder RUN skips cache put per reference, decoder updates every seen pixel. Strict repeated adjacent index refusal, no broad malformed compatibility. Actual5+5 each3 strict609/29 receipt `f44fd850d3e62a8dc00b475ba71fc0f92e5a6cdf9715901cda84ef57c47b3f40`, tiny57/36 encoder and manual39 full RGBA Pillow13+FFmpeg exact, separate normative25B initial-run cache Wang+FFmpeg exact but Pillow-specific third alpha0; initial oracle red retained. No throughput/large/physical/gamut/external runtime. Prior0.25 immutable.

- v0.26.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict609/29 zero,50 files263 each three modes (789 actual), aggregate `d25ea0ce93ec2533fc1e7f5b319b7289b696c966e35b1bfb74befd09b4796824`, no failure/skip/unsupported. Explicit QOI1.0 lossless straight RGBA incl hidden, strict descriptor/extent, six codes and deterministic two-pass. Tiny corrected encoder/manual exact Pillow/FFmpeg, separate normative RUN-cache Wang/FFmpeg exact and Pillow-specific discrepancy. No broad parity/gamut/physical/large/perf/runtime. Independent tagged install separate, prior0.25 immutable.

- Development `Image.InspectIcoEntry` / `DecodeIcoEntryRgba8` explicit directory index type1,≤64/all disjoint ranges and dimensions byte0=256,≤32MiB/65536 selected px. Selected 32bpp embedded intrinsic RGBA8 PNG via stock sole decoder or exact DIB40 BI_RGB32 bottom-up XOR/AND, shared BMP BGRA swap. Any nonzero stored alpha authoritative with complete AND extent; allzero alpha legacy binary AND and masked nonblack XOR refusal. No indexed/bitfields/cursor/OS/auto-select/transform. Actual5+26 each3 strict617/30 receipt `76007c54d4d33f361b2f23e4ce7e45755c3626d0dd72adbb73b0ad413c78386c`; tiny354B mixed and859B sentinel, Pillow13 PNG/stored alpha exact hidden RGBA, legacy allzero Pillow difference explicit. No broad/physical/large/perf/external runtime. Prior0.26 immutable.

- v0.27.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict617/30 zero,51 files268 each three modes (804 actual), aggregate `9fadf743b9084189ccbf27fc88bc1c9b1927734c5128e30b0b01fee700c289f4`, no failure/skip/unsupported. Explicit selected ICONDIR type1 embedded PNG/DIB32 and legacy mask policy, prior BMP/PNG unchanged; tiny selected hidden RGBA exact Pillow13 PNG/stored-alpha, legacy normative allzero-alpha binary AND exact independent/Wang and Pillow difference. No broad/OS/auto-select/large/physical/perf/runtime. Independent tagged install separate, prior0.26 immutable.

- Development `Image.DecodePsdCompositeRgba8` explicit PSD1 stored merged RGB8 3 planes or Gray8 1 only, alpha255, exact header and outer section ranges (metadata opaque, no freshness/layer claim), raw0 or PackBits1 per-channel row table and full row packet preflight. Shared extracted old TIFF PackBits grammar unchanged, bounded ≤4M/32MiB; no extra/alpha/PSB/CMYK/ZIP/ICC/layer editing/recalc/file/device/perf. Actual8+70 each3 strict622/32 receipt `4fee816dec993fbaf5c8c73bf25e6f72138b7a76f9580d1bec14d52333bdf854`, six tiny full Pillow13 RGBA exact, pinned FFmpeg first5 exact and legal -128 no-op rejected exit69, no broad parity/runtime external. Prior v0.27 immutable.

- v0.28.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict622/32 zero, 52 files276 each Source/WBC/native (828 actual), no failure/skip/unsupported, aggregate `41fe1d6342cd05d9b5ea44fd4272fdcf601a9d2ffddc739ee86df37466cb0442`. Explicit PSD1 stored merged RGB8/Gray8 raw/PackBits and shared TIFF grammar, six tiny Pillow13 RGBA exact and FFmpeg5 exact/no-op refusal, no broad parity/layer rendering/large/physical/perf/external runtime. Exact tagged consumer separate; prior v0.27 immutable.

- Development `Image.NewRgba8CompositeCanvas` bounded detached exact RGBA8 base/solid, signed clipped SOURCE/OVER Stamp (exact intersection/touched), stamp cap and cumulative touched pixels prechecked, all-offscreen success zero touched counts stamp. One shared existing FrameCanvas.PaintPixel/ImageColor, existing zero/color policies unchanged, distinct static-vs-animation mode and old Apply/disposal exact. Snapshot explicit detached ≤16MiB independently capped; no per-stamp full copy/retained overlay. Actual new7+internal1+old78 each3 strict630/32 receipt `08b07c6e489ea48574ef4792547228ab8f95688b6f4243f56613f7bdf9a56bbf`, independent five tiny Fraction/Decimal sequences + all256 exact Q16, no GPU/atlas packing/performance/physical claim. Prior0.28 immutable.
- `canvas.SnapshotRect(x,y,w,h,maxBytes)` is an explicit static-canvas-only (owner-local `Image.NewRgba8CompositeCanvas` result) tight top-down RGBA8 subrectangle snapshot. Require a ready canvas, positive dimensions, nonnegative origin, exact in-bounds extent and positive byte cap ≤16MiB; check the requested byte count and full row/stride/offset extent before allocating, never clip or take a full snapshot first. Check `Ok` before using detached `Data` (failure is empty Data and zero dimensions); hidden RGB at alpha zero is preserved. This cap bounds returned region bytes, not total memory/CPU or elapsed time. It does not paint, alter stamp/pixel counters or change full `Snapshot`, animation `Apply`, disposal or default behavior. The exact [scoped stock Wang 1.1.0 Linux x64 CWANG=0 witness](https://github.com/neko233-com/wang-image/actions/runs/53239142215) used direct relative FrameCanvas/ImageColor closure and only `SnapshotRectBoundsAndOwnership`: two strict ownership checks (3 modules/67 functions/9 structs; 4/68/9) and Source/Native1 each, comparing exact 16-byte region from 24-byte synthetic raster, refusals, detached output and subsequent stamp. Use `wang test tests/CompositeSnapshotRect.test.wang SnapshotRectBoundsAndOwnership --exact --strict -j 1` with `CWANG=0`, separately adding `--native` for native. No WBC, package-root/dependency install, codec, rendering/GPU, throughput, large memory or other-platform claim; no old suite rerun.

- v0.29.0 exact official Wang1.0.11 Mac ARM64 CWANG=0 strict630/32 zero, 54 files284 each Source/WBC/native (852 actual), no failure/skip/unsupported, aggregate `5f099e4d3f07b4a58c38c7f84f0ceb1c90cbb7d38e7b1e90edc085925e4101de`. Explicit reusable static clipped RGBA8 SOURCE/OVER canvas, shared FrameCanvas.PaintPixel+ImageColor, old animation Apply/disposal exact, exact touched/stamp preflight and snapshot detach; tiny Fraction/Decimal including code/linear and hidden policies. No GPU/atlas packing/perf/large/physical/zero-copy. Exact installed separate; prior0.28 immutable.

- Development `Image.DecodeOpenExrChannelBits` explicit single-part v2 flags0 increasing-Y zero-origin same windows, BGR/ABGR common HALF16/FLOAT32 original interleaved LE bits, raw0/ZIPS2/ZIP3 exact offset/extents and shared stock Zlib; equal size stored raw and smaller compressed inverse byte predictor/even-odd. ≤4M/32MiB input/64MiB output and bounded header/chunks/work; opaque optional attr extents only. No float/alpha/gamut conversion, tiles/deep/multipart/general/GPU/perf. Actual7+2 each3 strict638/33 receipt `01098203af702908e4578ec8b4b9acc4fadbba228bd224e4c4a4551ab8e0e9de`, five tiny original bits exact; FFmpeg FLOAT finite2 exact, HALF native gbrpf16le36/306B exact while explicit float conversion differs14/18+105/153, diagnostic `9a7abd1eaf1706d9bee6f7e46f440f0875ccf9a791afaa767d1d071e4ff7f453` no general cause, special raw bits no numeric comparison. Prior0.29 immutable.

- v0.30.0 exact Wang1.0.11 Mac ARM64 CWANG=0 strict638/33 zero,55 files291 each Source/WBC/native (873 actual), aggregate `0dee6696fc8fced79a93a65df8ab6ee4b94514cde8756f9cd000ae428408b995`. Explicit OpenEXR2 single-part raw/ZIPS/ZIP HALF/FLOAT RGB(A) original bits, sole stock Zlib, five tiny exact independent bit wires and native HALF36/306B exact vs explicit developer float conversion discrepancy; no conversion/general/GPU/large/perf/runtime external. Exact installed separate; prior0.29 immutable.

- Development `Image.InspectDds` / `ReadDdsMip` explicit selected zero-based mip, canonical single2D compressed DDS legacy DXT1/3/5 exact original FourCc and unreported alpha, DX10 typed BC1/2/3/4/5/7 exact UNORM/sRGB/SNORM codes and alpha0..4. Full header/flags/top linear size, each 4×4 ceil block extent and floor-halved mip/EOF checked before detached selected blocks; dimensions≤8192, input/output≤64MiB and mip≤14. No BC payload content validation/codec/GPU/arrays/cube/volume/typeless/BC6H/runtime external. Actual17+2 each3 strict647/34 receipt `556af8650ce16b1b59b1491fcff2bc37bc691529bc9847b7122b4560dffcdd0b`, 15 tiny exact container witnesses and51 refusal, Pillow13 four genuine BC previews exact, FFmpeg first3 exact and BC7 DXGI98 refused. No physical/perf/large claim. Prior0.30 immutable.

- v0.31.0 exact Official Wang1.0.11 Apple ARM64 CWANG=0 strict647/34 zero diagnostics; 56 files308 each Source/WBC/native (924 actual, no failure/skip/unsupported), exact94 source/test closure and unchanged toolchain/lock. Aggregate `6aa3a66b844987f22e0ebf67eea32485d4923d6371b08aafcbd8577e784c3509`. Explicit compressed DDS canonical single2D selected mip import, preserved legacy DXT1/3/5 or typed DX10 BC1/2/3/4/5/7 metadata and original blocks; full header/mip/extent preflight before detached selected bytes. Fifteen tiny exact container witnesses,51 negatives, Pillow13 four genuine previews exact, developer FFmpeg first3 exact and BC7 DXGI98 refusal. No BC content validation/decode, conversion, GPU, physical, large or performance claim, no external runtime. Independent exact tagged consumer separate; prior0.30 immutable.

- Development `Image.InspectKtx1` / `ReadKtx1Mip` explicit single2D selected mip LE/BE header, typeSize1 raw RGBA8/SRGB8_ALPHA8 or exact typed BC1/2/3/7, ETC2 RGB/punchthrough/RGBA EAC, ASTC4×4 linear/sRGB block metadata and unchanged original payload; bounded all mip size/EOF preflight/detach, same DDS scalar geometry. Metadata≤64KiB/64 unique ASCII keys, vendor opaque, reserved refused except orientation up/down optional NUL/absent no flip. ≤8192/64MiB/mip14. Independent20 tiny and40 refusal, Linux x64 stock strict656/36 new22+old19 each3 receipt `c58eea42b3b23df4f8553d69ebf2dc59d4a57ebf517dbd216e9a3e76e1c48fc5`. Actual exact current engine writer strict refused four lowercase aliases E_MODULE_ALIAS_CASE `4693d04e15eb69579266a2d70925407f5f8a4bb3b2e58c6bd662a085b5130ad1`; five planned writer cases held, none executed. No writer/codec validation/transcode/KTX2/GPU/large/physical/perf/runtime dependency claim; prior0.31 immutable.

## WangImage v0.32.0 exact source qualification

Official Wang1.0.11 Linux x64 stock musl CWANG=0 strict656/36 zero diagnostics; 57 files330 each Source/WBC/native (990 actual, no failure/skip/unsupported), exact97 source/test closure and unchanged toolchain/lock. Aggregate `68049e7c82cf692aa54cb2a1648f23993caaa167aad31be32358d6b88f7fca9b`, Linux wrapper `bc96a42a6c93e5f99a6767963b65766680f7dbab29182fe0bb0730298b4c8800`. Explicit KTX1 bounded single2D selected compressed or raw RGBA8 mip with exact original bytes and typed metadata, LE/BE headers, optional NUL orientation unchanged/no flip. Twenty tiny independent containers and 40 negative controls; original exact current engine writer strict alias refusal retained, five writer cases held and not executed. No block decode/validation, transcode/KTX2/Basis/GPU/device/large/performance/all-platform claim or external runtime. Independent exact tagged consumer separate; prior v0.31 immutable.

## Bounded direct KTX2 selected mip import (development)

`Image.InspectKtx2(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes)` returns exact selected metadata with empty Data; `Image.ReadKtx2Mip(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes,maxOutputBytes)` additionally returns detached original selected bytes. Explicit zero-based level, one 2D layer/face, no depth or supercompression. Supported typed Vulkan format codes 37/43 (raw RGBA8 UNORM/sRGB), 131–138 (BC1 RGB/RGBA and BC2/3), 145/146 (BC7), 147–152 (ETC2 RGB/punchthrough/RGBA EAC), 157/158 (ASTC4×4), exact UNORM/sRGB pairs. TypeSize1, no implicit orientation/color/alpha conversion. BlockBytes0=raw, otherwise8/16; exact selected Width/Height, level extent and VkFormat.

Strict little-endian KTX2 80B header and 24B index entries with checked bounded unsigned64 offset/size fields (high words zero), complete canonical basic DFD version2 immediately after index. Exact BT709 primaries, linear/sRGB transfer and straight flags, dimensions/bytesPlane/sample descriptors/channel qualifiers/offsets/bounds for each typed format; noncanonical otherwise valid alternatives explicitly outside this profile. Optional KVD immediately after DFD, bounded≤64KiB and64 lexicographically ascending unique printable ASCII keys≤63, exact zero padding, vendor values opaque; reserved KTX/ktx keys refused except exact NUL-terminated KTXorientation `rd`/`ru`, absent empty, no flip. No KTXwriter or other reserved metadata admitted. No SGD or arbitrary gaps; exact smallest-first physical level storage, alignment4/8/16 and zero padding, largest-first level index and exact equal compressed/uncompressed length when supercompression is NONE; complete EOF preflight before selected copy. 1..8192 dimensions, ≤64MiB input/output, mip1..14 and no repeated terminal 1×1; same DDS/KTX1 scalar floor-halves/ceil4×4 authority unchanged. No Basis/supercompression/decode/transcode/engine/GPU/device/glTF completeness or runtime external dependency. References: [Khronos KTX2 spec](https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html), [Khronos DFD utility numeric mapping](https://github.com/KhronosGroup/dfdutils/tree/732cb782b496f0288f27e21ad2fe6cf42da817a1).

Original independent Python struct numeric DFD oracle `scripts/KtxTwoReference.py`, 20 tiny explicit formats (18 opaque block-storage witnesses and two raw incl hidden RGB), exact selected bytes and59 negative controls incl virtual header only. Odd BC1 7×5→3×2→1×1 actual248B with logical offsets216/208/200 and lengths32/8/8. Raw RGBA8 3×2→1×1 288B, offsets264/260 and lengths24/4. Independent numeric oracle, not actual dfdutils binary/third-party decoder or engine writer output. Official Wang1.0.11 stock musl Linux x64 CWANG=0 strict665/37 zero, new22 + old KTX1 22/DDS17/Image2 each Source/WBC/native (189 actual), exact99 source/test closure. Receipt `b017ec62b9aa2a383951504030a5117eb81a6f69b8d6f31ee76008ae3070c7b0`, reference `7097964c1ebda575d40280f8fd6e4559892e20de6a69601d1e9b15185fe2fb52`. Prior v0.32 immutable. No physical/large/performance/general claim.

## WangImage v0.33.0 exact affected qualification (source-release candidate)

Official Wang1.0.11 Linux x64 stock musl CWANG=0 strict665/37 zero diagnostics; 4 affected files63 each Source/WBC/native (189 actual, no failures/skips/unsupported), exact99 source/test closure and unchanged dependency lock/toolchain. Affected receipt `b017ec62b9aa2a383951504030a5117eb81a6f69b8d6f31ee76008ae3070c7b0`. Explicit canonical direct KTX2 typed 2D selected mip only: numeric basic DFD, exact sorted bounded metadata/orientation no flip, whole index/ordered physical mip alignment/extent before selected raw RGBA8 or original opaque 4×4 compressed blocks. Twenty tiny independent numeric fixtures and59 refusal controls; no actual engine writer, external dfdutils binary/block decoder, Basis/supercompression/transcode, GPU/device/physical/large/performance/general coverage claim. Old KTX1/DDS/Image affected regression cases unchanged and passed. Prior v0.32 separate full Linux x64 57 files330 each (990 actual), 96 of its97 source/test files unchanged, one Image facade changed and two new source/test files; nonaffected54 files289 tests exact unchanged inventory only, not rerun or represented as new aggregate. Current inventory58 files352 tests is not an all-pass count. Independent exact tag-installed marker separate; prior immutable v0.32 retained.

Keep at most 2 MiB of padding within each compressed row set's PNG
limit. Preserve the exact chunk extent through comparison, CRC, replay
and rollback. Test `ReusedIdatCapacityChecksOnlyTheVerifiedPrefix` when
changing buffer lifetimes or row reuse.

Use one `Image.NewPngAtlasReader()` per frequently updated page. Supply the
complete PNG to `reader.Decode(data,maxPixels,maxInputBytes,maxWork)` and
check the result before reading row counters. Keep independent pixel and
encoded history budgets. Exercise PngAtlasRead.test.wang for row reuse,
predictor changes, rejection, fallback and recovery.

Use `reader.DecodeInto(png,maxPixels,maxInputBytes,maxWork,destination)`
to reuse an independent staging canvas of exactly 4 × width × height
bytes. Accept only an empty error. Keep live pixels detached until all
checks pass. Budget two sets of compressed rows and up to 16 MiB of spare
pixel rows in addition to verified history. Exercise destination reuse,
caller mutation, strict size checks and failed updates in PngAtlasRead.
On a stride of at least 4,096 bytes, the reader can reserve 2 KiB for
a shorter IDAT of at least 1/128 stride. Charge all padding to the
2 MiB per-set allowance and the caller's remaining input budget. Use
`WideStripGrowthHonorsTightInputLimit` to check shrinking limits.

For transactional updates prepare each page with
`reader.Prepare(png,maxPixels,maxInputBytes,maxWork)`. Require an empty
error and final commit validation before `reader.CopyInto(destination)`.
Any further prepare/decode invalidates the prior result. Verify rejection
and prior live pixels in the same targeted group.

Only use `reader.CopyChangesInto(destination)` on the same untouched
canvas last published by this reader. A successful copy clears pending
rows. Discarding a prepare or failing validation preserves the pending
changes for the next commit. New, externally changed or shared canvases
need a full `CopyInto`. Test skipped commits, rejected inputs and
moving changes across row positions in PngAtlasRead.

Use `reader.PreparePrefix(data,used,maxPixels,maxInputBytes,maxWork)`
for a reusable input buffer up to 32 MiB. Pass the exact verified PNG
length. Only the valid prefix counts toward the input byte budget. Test
stale tail exclusion, extra bytes inside the prefix, fallback and recovery
in PngAtlasRead, plus the shared layout checks in PngLargeRead.

For a tile on a private canvas, call
`Image.DecodePngLargeRgba8Into(data,width,height,destination,offset,stride,maxPixels,maxInputBytes,maxWork)`.
Use nonaliasing buffers, byte offsets and byte row strides. Commit only on
an empty error and repaint the whole tile after a failed attempt. Verify
row predictors, hidden RGB, gutters, integer bounds, fallback, bad Adler
and retry with PngLargeInto.test.wang. The ordinary decoder may still
allocate a complete RGBA image for inputs outside the independent row path.

For a later change to a whole tile, supply an independent height-byte
mask to `Image.UpdatePngLargeRgba8Into(data,width,height,destination,offset,stride,changes,maxPixels,maxInputBytes,maxWork)`.
Every successful call sets one byte per row, including hidden RGB changes.
A late failure invalidates both the rectangle and the mask. Repaint them
before publication. Test both row and fallback inputs with PngLargeInto.

For rapid edits of ordinary fixed-block PNG tiles, reuse one owner-local
`Image.NewPngTileReader()`. Its `UpdateInto` takes the same ordered arguments
as `Image.UpdatePngLargeRgba8Into`. Keep PNG, destination and mask separate.
The scratch path handles one final fixed block, one IDAT, RGBA8, at most
262144 pixels and 1200000 input bytes. Other layouts and tight budgets
use the existing bounded route. Run PngTileReader.test.wang for malformed
blocks, changing dimensions, all five predictors, work limits and aliasing.
For reusable input capacity use `UpdatePrefixInto(data,used,w,h,...)` with
the same remaining arguments. Only the first `used` bytes form the PNG.
Keep the whole backing buffer separate from both outputs. For cold placement
use `DecodePrefixInto(data,used,w,h,destination,offset,stride,maxPixels,maxInputBytes,maxWork)`
without a mask. Both calls support single fixed blocks and the atlas writer's
row streams. With sufficient work budget the latter compact checked IDATs
in one private buffer up to 8 MiB per reader. A failed cold placement may
have written provisional pixels. Discard or fully repaint the staging tile.
Other layouts use the general decoder on the exact extent.

For frequent writes, use `Image.NewPngAtlasRgba8(...)`, then `Encode` once
and `UpdateInto(rgba,dirtyRows,spare)`. Pass independent inactive storage
of at most 32 MiB. A nonempty buffer identical to either input is refused.
On success, use the supplied buffer for empty Data and the new Data
otherwise. Read only the prefix of length `page.EncodedBytes()`. Keep live
storage independent through validation and handoff. Exercise PngAtlasPatch
for exact snapshots, stale edges, aliases, no-op masks, growth and retries.

Use `page.UpdateBorrowed(rgba,dirtyRows,spare)` for an owner-local
publication loop. Read `page.Report.Ok` and consume the other fields
immediately, including any replacement buffer. Do not mutate the report.
The next borrowed update reuses it on both success and failure. Existing
`UpdateInto` results remain independent. Exercise
`BorrowedStatusKeepsDetachedResultsAndVerifiedPrefixes` in PngAtlasPatch
and `MovingWideBandsReuseSparseSlotsAcrossBinBoundaries` in VM and
native modes. Wide rows use the same short-IDAT bins as the reader from
the first encode. Other growing slots in short bands may reserve up to
1,536 bytes. Charge all active padding to the shared 2 MiB limit.

## Explicit flat Radiance RGBE

Use `Image.DecodeRadianceRgbeFlat(data,maxPixels,maxInputBytes)` only for a complete flat uncompressed RGBE raster, width/height1..16384, ≤4,194,304 pixels/32 MiB input, exact width×height×4 and no trailing bytes. Shares prior strict printable LF header and `-Y height +X width`, FORMAT/comment-only attributes; old modern RLE API still requires width≥8. Reject old repeat `1,1,1,n` anywhere and modern row-start `2,2,<128,...` for width≥8 before allocation, no fallback. Detach original bytes incl E=0 hidden mantissas, no implicit exposure/colour/orientation or GPU/device/installed claim. Use existing separate explicit RGB Float32 midpoint bridge only if needed.

Actual scoped Wang1.1.0 Mac ARM64 CWANG=0 strict ownership and new four + old Mixed/PacketBoundary/StrictRefusals each Source/WBC/native (21 passes). No unrelated suite rerun, no general HDR/physical or measured throughput claim. Keep exact lock/version and old release unchanged.
