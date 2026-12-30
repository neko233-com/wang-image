# wang-image

English | [简体中文](README-CN.md)

Bounded Wang-native image codecs and RGBA8 transforms. Source scope is explicit for each format; external codecs are maintainer-only verification tools.
Requires exact Wang 1.0.11 (`v1.0.11`), declared in `wang-toolchain.toml`.

## APIs

- `Inspect` PNG/JPEG/GIF/BMP headers with width, height, bitDepth and alpha flag
- JPEG SOF marker scanning
- `FormatOf`/`Width`/`Height` shortcuts

## Test

```bash
CWANG=0 wang check . --ownership
CWANG=0 wang test . --strict -j 1
CWANG=0 wang test . --native --strict -j 1
```

Canonical Pascal entry `src/Image.wang`; previous compiler/source receipts are historical.

Header inspection only: complete PNG IHDR including CRC, legal depth/color/method/nonzero dimensions; bounded JPEG marker segment and SOF component length; GIF87a/GIF89a logical screen; BMP complete supported Windows DIB, signed top-down height, positive width and declared pixel offset. Malformed hex rejects. This metadata-only `Inspect` does not validate JPEG entropy, PNG IDAT, GIF frames, or BMP pixels. Alpha marks intrinsic PNG channels or exact explicit V4 BMP RGBA masks/sRGB; ambiguous RGB32 is not inferred. Use the separate strict BMP pixel decoder below. Tiny current stock0 header tests exercise valid and malformed forms.

## JPEG RGB24 encoder

`Image.EncodeJpegRgb24(rgba, width, height, quality, matteRgb, maxOutputBytes, maxMcus)`
returns a checked `JpegEncoded` (Ok/Error/Data/Width/Height/Quality), containing a complete
baseline sequential JFIF JPEG on success and empty Data on refusal. Input is contiguous
top-down straight RGBA8; explicitly choose a 24-bit RGB matte. JPEG does not retain alpha.
Dimensions 1–65535 and exact input length, quality 1–100 and caller-defined MCU/output
limits are checked before work/allocation. Edge pixels replicate into the final 8×8 block.
One 4:4:4 scan uses fixed Q14 integer DCT and the T.81 Annex K sample quantization and
standard luminance/chrominance Huffman tables; byte stuffing and DC/AC run coding are explicit.
Peak output storage is the smaller of caller cap and a conservative bound plus the actual
returned owned copy, with a reusable writer-owned 192-sample planar workspace, 64 intermediate and
64 coefficient entries. No per-symbol power-table allocation. This is not a streaming writer and
does not write files, decode JPEG, preserve alpha, support progressive JPEG/EXIF/ICC,
or promise throughput/compression ratios.

References: [ITU-T T.81](https://www.itu.int/rec/T-REC-T.81-199209-I/en),
[JFIF T.871](https://www.itu.int/dms_pubrec/itu-t/rec/t/T-REC-T.871-201105-I!!SUM-HTM-E.htm).
The Annex K numeric tables were cross-checked with the independent libjpeg-turbo
[jcparam.c](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/main/src/jcparam.c)
and [jstdhuff.c](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/main/src/jstdhuff.c);
no external implementation code/runtime dependency is shipped.

Actual scoped official Wang 1.0.11 Apple ARM64 CWANG=0 qualification:
strict ownership 4 modules / 90 functions, all 5 package tests passed in Source and
Native (2 header + 3 JPEG tests). Five independent tiny direct JPEG fixture streams
(7×5, 9×9, 1×1, qualities 100/90/1) produced identical Source/Native bytes
(SHA256 `d5483269bf961199a79f485c53b6d2baadfa1ce50d992b97f8a6684077fe5fd5`).
Independent structural Huffman/marker validation and FFmpeg RGB decoding passed all
five, including ten malformed structural refusals; quality-100 mean error ≤0.67
and maximum ≤3 per channel for these fixtures. FFprobe was not run on this host;
metadata was checked by the independent structural parser. No WBC, other-platform,
large-image performance, compression ratio or production-wide claim.
FFmpeg/ffprobe are optional maintainer-only test tools, not runtime dependencies.
Use the explicit existing decoder paths, with either `--ffprobe ABSOLUTE_PATH`
or `--structural-only-metadata`, for `scripts/verify-jpeg-fixture.py`.
The exact locked ByteCodec source was installed via the official resolver and
verified without update; runtime checks used Git-only metadata PATH with all
Git transports disabled (no C toolchain).

## Lossless WebP (literal-only VP8L)

`Image.EncodeWebpLosslessRgba8(rgba,width,height,maxPixels,maxOutputBytes)`
accepts exact top-down straight RGBA8, dimensions 1..16384 each, an explicit
positive pixel/work cap and output cap. Returns `WebpEncoded` (Ok/Error,
Data, Width, Height, HasAlpha). Every RGBA byte, including hidden RGB where
alpha=0, is preserved. It emits real RIFF/WEBP VP8L with complete canonical
literal prefix trees; output size exactly 178 + 4*pixels bytes.
No transforms, color cache, LZ backreferences, animation, lossy WebP or
high-compression/performance claim. Invalid dimensions, length or budget
reject before scanning/allocating a full output, with empty Data.
No file I/O or third-party codec at runtime; independent FFmpeg is only an
optional maintainer test oracle. The source is Wang 1.0.11, CWANG=0.

See [WebP verification](docs/WebpVerification.md).

## BMP RGB24 and explicit V4 RGBA32

`Image.DecodeBmp(data,maxPixels)` returns owned contiguous top-down RGBA8 or
empty Data on refusal. `Image.EncodeBmpRgb24(rgba,width,height,matteRgb,topDown,maxPixels,maxOutputBytes)`
uses explicit integer RGB matte in code-value space and opaque RGB24 DIB40
BI_RGB. `Image.EncodeBmpRgba32(rgba,width,height,topDown,maxPixels,maxOutputBytes)`
emits DIB108 Windows V4 BI_BITFIELDS, exact standard RGBA masks, sRGB,
zero endpoint/gamma metadata. It preserves every straight RGBA byte including
hidden RGB at alpha zero. Both directions support signed BMP height; on-disk
row orientation is explicit and row padding is 4-byte aligned. Width/height
1..16384, caller positive maxPixels ≤4,194,304, complete declared file size,
exact header/pixel offset, compression/masks/metadata and byte budgets checked
before output. No indexed/RLE/ICC/ambiguous BI_RGB32 or arbitrary BMP profile
claim. No external program or tool at runtime.

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 strict ownership 0 for package,
old header, BMP and fixture graphs. Old header2 + BMP3 passed each VM/WBC/native
(15 total executions). VM/native executable fixture output byte-identical
SHA256 `cbf07a16470ab9ed4fe958220f960482f8011861fbb18b1a810977ede29516ee`.
Four asymmetric 7×5 files (RGB24 174 B and V4 RGBA32 262 B, both directions)
matched independent Python standard-library expected bytes and actual FFmpeg
RGBA decoding byte-for-byte, including alpha0/nonzero, matte, orientation and
padding. Independent oracle stdout SHA256
`201e7e808ba0207d4d0688fcdb5cb06781c561cce3b5882362ae84844eccd9a5`.
FFmpeg is optional maintainer-only test verification, not a runtime dependency.
No other-platform or throughput claim.

## PNG RGBA8 (stock codec)

`Image.EncodePngRgba8(rgba,width,height,maxPixels,maxOutputBytes)` reuses
stock Wang Png's stored encoder; `Image.DecodePngRgba8(data,maxPixels,maxInputBytes,maxWork)`
reuses stock PngCompressed's bounded zlib/DEFLATE, PNG chunk/CRC and all five
scanline filters. Both return owned contiguous straight top-down RGBA8
or encoded bytes (Ok/Error/Data/Width/Height). The scope is intrinsic
RGBA8, noninterlaced PNG only; hidden RGB at alpha zero is preserved.
Explicit limits are positive maxPixels ≤4,194,304, input/output byte
caps ≤32 MiB and decode work ≤2,000,000,000. No new duplicate codec,
palette/gray/RGB/interlace/APNG claim or external runtime dependency.

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 strict ownership package,
test and fixture graphs 0 diagnostics; two PNG cases pass each VM/WBC/native.
Independent zlib/CRC/filter reconstruction and optional test-only FFmpeg
decode both 7×5 samples byte-exact: 213-byte stock stored PNG (filter0) and
151-byte independently compressed PNG (filters0..4), same RGBA SHA256
`16346ef272f9b66c14ce1832c5c10145b1a9185cdd6ca0d19d2145f209a3d651`.
VM/native fixture stdout SHA256
`c2e800d45ad3808368476442b5c7a61dcd627f0715eb8ed0a6f51d36f7f0b513`.
No other-platform or throughput claim.

## TGA truecolor raw/RLE

`Image.DecodeTga(data,maxPixels)`, `Image.EncodeTgaRgb24(rgba,width,height,matteRgb,topDown,rightToLeft,rle,maxPixels,maxOutputBytes)`
and `Image.EncodeTgaRgba32(rgba,width,height,topDown,rightToLeft,rle,maxPixels,maxOutputBytes)`
admit type2 raw/type10 RLE, RGB24 with explicit matte or 32-bit with exactly
8 alpha attribute bits. All four top/bottom and left/right disk orientations
convert to contiguous owned top-down straight RGBA8; alpha-zero RGB is
preserved. Deterministic greedy RLE encoder uses row-bounded packets up
to 128 pixels. Decoder preflights complete packet extent before allocation,
refuses arbitrary image ID/palette/origin/interleave/extension/developer
metadata and ambiguous alpha. Legacy exact pixel end or canonical TGA2
footer with zero extension/developer offsets only; cap4,194,304 pixels and
17,825,900 input/output bytes. Explicit API rather than speculative sniff.

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 strict ownership package,
TGA test and fixture graphs 0 diagnostics; three public TGA tests pass
each VM/WBC/native. Four asymmetric 7×5 files (184/154/129/149 bytes)
cover all four orientations, raw/RLE and alpha/matte. Independent Python
standard-library TGA parser and actual test-only FFmpeg decode both
byte-exact RGBA: RGBA32 SHA256
`be97326df828825b3b5d37885f19f92b7d2cdbbc6e66fd61f535cf9a4ecdc24b`,
opaque matte RGB24
`bda52d614b2ab6bf26fb47fc4d657e8711f2b618a68b6acacc6caa407ebc6a3a`.
VM/native fixture stdout SHA256
`b0fdd3dcfe0a0188aa2dc744333d9cc7a73284154aead2e8fee200033b408593`.
No runtime dependency, palette/gray/other-platform/throughput claim.

## GIF87a/89a single-image palette/LZW decode

`Image.DecodeGif(data,maxPixels,maxInputBytes,maxWork)` returns owned
contiguous top-down straight RGBA8 and dimensions, HasAlpha, Interlaced,
DelayCs. Only one complete full-canvas image is admitted (global or local
color table, optional transparency, four-pass GIF interlace, bounded
comments). LZW directly reads subblocks, validates clear/end codes,
dictionary widths through 12 bits, bounded prefix/stack, reset and exact
pixel/byte extent. Reject partial canvas, user input, disposal beyond
0/1, application/plain-text/unknown extensions, surplus compressed bytes,
multiple images/animation or trailing metadata; never present the first
frame of a refused animation. Limits: caller ≤4,194,304 pixels, ≤16MiB
input, ≤100,000,000 LZW work units plus bounded input preflight. Transparent
pixels preserve the palette's RGB (not decoder-specific hidden-color fill).

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 strict package/test/fixture
0 diagnostics; six GIF cases qualified each VM/WBC/native. Two 7×5 fixtures
(58 and 66 bytes, global/opaque and local/interlaced/transparent), and a
65×65 6,761-byte synthetic stream exercising full 12-bit dictionary/reset,
match independent palette pixels. All three actual FFmpeg test-only
decodes match exact alpha and visible RGB; as expected FFmpeg chooses
different hidden RGB in the transparent GIF, while the Wang result retains
the exact palette RGB. Capacity RGBA SHA256
`d1e01e6447cf6f0db7909c543a523363d22db2c06e6526924999546f75a4b534`.
VM/native fixture stdout identical SHA256
`4557407e0b6b9eb4338ad0e7e6ff33c8b5996337f6dfe75137d11c3d3bee86c0`.
Independent oracle receipt SHA256
`e20dee18440e82281443c2dff607d00b7f39843cd5e3d313169b232f32e1f307`.
No runtime external program, general GIF/animated decode or other-platform
claim. See [0.3.0 scoped verification](docs/Release0.3.0.md).

## Baseline JPEG decode (initial no-restart checkpoint after v0.3.0)

`Image.DecodeJpeg(data,maxPixels,maxInputBytes,maxMcus)` owns tight top-down opaque RGBA8 and reports dimensions, components and luma sampling. Bounded baseline 8-bit grayscale or JFIF YCbCr 4:4:4/4:2:2/4:2:0, single interleaved scan, DQT and canonical DHT, stuffed entropy and exact EOI. At this initial checkpoint non-JFIF color, progressive, restart markers, multiscan, EXIF/ICC/Adobe/CMYK and unknown markers refused; see the later DRI/EXIF extension below. Bounded comments ignored, no metadata preservation. At most 4,194,304 pixels, bounded compressed input and MCU work; centered bilinear chroma reconstruction and the shared fixed-point DCT basis, no external program. Not general JPEG compliance or lossless pixel equivalence across decoder kernels.

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 strict package ownership zero (257 functions/15 modules); existing three encoder regression tests and five new decoder cases each Source VM/WBC/native. Four analytically constructed gray/444/422/420 reference images compare exact independent mathematical pixels, and VM/native fixture outputs match. Independent FFmpeg gray/444 RGB exact; analytic subsampled fixtures differ by up to 27 due to decoder kernel/rounding. Two genuine 17×9 baseline JFIF images generated independently with libjpeg-turbo 3.2.2 (`scripts/JpegExternalReference.py`, maintainer-only), 444 690 B and 420 678 B, decode to identical Wang VM/native RGBA and compare to independent FFmpeg output: RGB MAE 0.01961/max 2 and MAE 2.77560/max 9 respectively, alpha all255, exact extent. FFmpeg and cjpeg are verification tools only, not runtime dependencies. No wider platform/throughput/metadata support claim. Previous v0.3.0 tag remains immutable.

## VP8L lossless entropy decode (historical no-transform checkpoint)

`Image.DecodeWebpLossless(data,maxPixels,maxInputBytes,maxWork)` returns detached top-down straight RGBA8, width/height and actual alpha use. This initial historical decoder supported exact single RIFF `VP8L` chunk, one spatial group, **no transforms**, simple and canonical normal Huffman trees (including the RFC9649 allowed duplicate simple symbol as one effective leaf), literal pixels, distance plane and overlapping LZ77 copies, and optional 1–11-bit color cache. All container, prefix, repeat, length/distance, output/bit/work limits preflight or refuse without partial result; max 4,194,304 pixels, 32 MiB compressed input and 500,000,000 work units with fixed bounded table sizes. Preserve RGB even when alpha zero. At that checkpoint VP8 lossy/VP8X/animation, transforms and spatial multi-group explicitly refused; see the current extension below. No external runtime or general format/performance claim.

Actual Wang1.0.11 Apple ARM64 CWANG=0 strict package ownership zero (273 functions/16 modules), existing encoder 1 and decoder 4 each Source VM/WBC/native. Independent synthetic 4×2 LZ-overlap and cache streams (68/70 B) decode to identical exact RGBA in actual Wang VM/native and developer-only FFmpeg, SHA256 `b850de623d0ee2e929c8c24f0c211d60fe4fe587c57d2de7aaa4f2763d4e46cb`; explicit transparent hidden RGB retained. Normative duplicate simple Huffman fixture separately passes all Wang backends and independent FFmpeg exact RGBA `00010000`. Earlier experimental duplicate refusal was corrected before this checkpoint per RFC9649 §3.7.2.1.1; no previous released tag changed. Existing encoder remains scoped literal-only. [RFC9649](https://www.rfc-editor.org/rfc/rfc9649.html).

## Owned RGBA8 transforms (development checkpoint)

`Image.CropRgba8`, `OrientRgba8` and `ResizeRgba8` return checked owned tight top-down straight RGBA8. Crop is an exact in-bounds rectangle; orientation applies 0–3 clockwise quarter rotations then destination-axis flips. Resize uses destination-center nearest (mode 0), alpha-correct premultiplied bilinear in code values (1), or bilinear in linear-sRGB using a pinned Q16 transfer table (2). Identity preserves hidden RGB; filtered alpha-zero results canonicalize RGB to zero. Explicit pixel and byte ceilings before allocation, at most 4,194,304 pixels / 16 MiB. No ICC, general antialiasing, arbitrary affine transform, or external runtime.

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 package strict zero (288 functions/17 modules), three affected public API tests each Source VM/WBC/native. Independent `scripts/ImageTransformReference.py` mathematical nearest, code-value and linear-sRGB resize and asymmetric orientations match the exact synthetic expectations. No large-image/throughput/other-platform claim; v0.3.0 tag remains unchanged.

## VP8L inverse transforms (prior one-group checkpoint)

`Image.DecodeWebpLossless` now admits all four VP8L inverse transforms in one spatial entropy group: predictor modes 0–13 with exact edge rules, signed color transform, subtract-green, palette delta and 1/2/4/8-pixel bundling. Unique transform kinds, reverse application order, nested bounded entropy, strict per-image geometry/work, transparent hidden RGB preserved (out-of-table palette indices produce transparent black as RFC9649 specifies). Limits remain 4,194,304 pixels, 32MiB compressed input and 500,000,000 work units. At this one-group checkpoint spatial multiple groups, VP8 lossy, VP8X/animation and unadmitted container layouts refused; see spatial extension below. No compression/throughput or full WebP claim.

Actual official Wang 1.0.11 Apple ARM64 CWANG=0 package ownership zero (295 functions/17 modules). Five legacy/subtract-green, nineteen transform/malformed, and three genuine independent cwebp lossless `-exact` samples (7×5 palette, 17×9 gradient and opaque, 78/74/56 bytes) pass each Source VM, WBC and Native: 27/27 each, 81 actual tests. Independent FFmpeg exactly decoded all eighteen positive normative transform fixtures and the three real cwebp streams, matching original RGBA including hidden RGB. Developer-only `scripts/WebpTransformReference.py` and `scripts/WebpExternalTransformReference.py`; external evidence SHA256 `4ddb988ed85ae613503318b785c6dd95e00257393588dbe88ab720b959eecad8`. No external codec/runtime or other-platform claim. Immutable v0.3.0 unchanged.

## VP8L bounded spatial entropy groups (current development checkpoint)

`DecodeWebpLossless` now supports spatial meta-group images (4–512-pixel blocks), group identity R×256+G, at most 128 groups, with exact nonrecursive nested entropy and one shared bit/work reader. Each group has five complete canonical Huffman trees; bounded map/table work preflight, one color cache for the current image, and LZ token decoded by its starting pixel group even when copying across tile boundaries. Unknown >127 group identities and exhausted table budget refuse. Existing four inverse transforms remain unchanged; no VP8 lossy/VP8X/animation, full conformance, throughput or other-platform claim. Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict297/17 zero; affected previous27 and new3 tests pass all Source VM/WBC/native (30×3). Independent 8×1 fixtures (198/234 bytes) for two groups and LZ crossing use exact RGBA and developer-only FFmpeg byte-identical output, receipt SHA256 `66e0689fd21ea2a8d61afa93b93665b461a2e837e9a031ac17d465fb081f29ec`. No external runtime or old v0.3.0 change.

## GIF animation cursor (current development scope)

`Image.NewGifAnimation(data,maxPixels,maxInputBytes,maxWork,maxFrames,backgroundMode)` provides an owner-local finite cursor over one detached bounded GIF87a/GIF89a source. `Ready`, `Next` and `Close` have no filesystem, display, network or player effects. Each successful frame returns detached full-canvas RGBA, zero-based index, exact centisecond delay/start and Netscape loop metadata (-1 absent,0 infinite,positive count); no auto-play, delay clamping or automatic loops. Reuses the sole still-image LZW/palette/interlace raster authority; `DecodeGif` remains single full-canvas only. Partial frame positions, local/global palettes, transparent pixels that leave prior canvas intact, disposal0/1 retain,2 restore selected background,3 restore prior rectangle. Background policy is caller-selected:0 canonical transparent black,1 opaque global palette background. No automatic policy guess. Explicit unknown extensions/reserved/user input/malformed structures refuse, cursor terminal on a bad next frame (earlier detached frames remain valid). Limit4,194,304 canvas pixels,16MiB input,100,000,000 cumulative work,4096 frames; one canvas, one prior disposal rectangle, one temporary raster and caller-owned returned frame, not all-frame accumulation or process RSS guarantee.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 standalone and final public package old6 still/new3 animation tests each Source VM/WBC/native (9×3), final package strict ownership zero (306 functions/17 modules); 126-byte 7×5 three-frame independent timeline with disposal2/3, both background modes, exact delays3/7/11cs and loop metadata2. Independent `scripts/GifAnimationReference.py` yields six exact RGBA frames; developer-only FFmpeg matches all3 frame alpha and visible RGB for transparent mode, but chooses different hidden RGB and does not use caller-selected opaque policy. Receipt SHA256 `5906eae7452593ee3a9d5a3b215e0e31bfdb40e233b20f093e5ff0e7ed7ec9c2`. No GIF encoding, arbitrary metadata/player/real-time claim or external runtime. Immutable v0.3.0 unchanged.

## Baseline JPEG restart intervals and EXIF orientation (current development)

`Image.DecodeJpeg` adds one exact DRI interval, expected cyclic RST0–7 at real MCU boundaries, checked all-one alignment and DC predictor reset. Strict malformed interval/marker/padding/order refusal; no restart recovery, arbitrary repeated marker fill, progressive or multiple scans. It also exposes bounded EXIF IFD0 orientation as `ExifOrientationPresent` and `ExifOrientation` (SHORT count1 1–8; zero if absent). Exact TIFF LE/BE extent, ≤128 entries, duplicate/malformed orientations and unknown APP1 refuse; other entries ignored, never dereferenced. Original decoded dimensions/bytes unchanged, no implicit rotate or ICC/Adobe/CMYK/profile claim. Use explicit `OrientRgba8` if caller chooses.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 package strict310/17 zero; existing encoder3+decoder5, restart4 and EXIF4 tests each Source VM/WBC/native (16×3). Independent analytic DRI fixtures include gray73×9 twenty MCUs with cyclic marker wrap and 17×9 sampling444/420, plus exact LE/BE orientation/no-orientation controls and malformed inputs. Two genuine libjpeg-turbo 3.2.2 `-restart 1B` streams 17×9 JFIF444/420 are 710/689 B; exact decoder source separately run in VM/native, identical RGBA output SHA256 `eab015568b23a82afed4c4571f09a7124843e11117751700cd27245a87c7c8bf`, independent FFmpeg RGB MAE0.01961/max2 and MAE2.77560/max9, alpha255 and exact extent. Developer-only `scripts/JpegRestartReference.py`, `JpegExifReference.py`, `JpegRestartExternalReference.py`; oracle receipt SHA256 `5bce6618f00f74c18ea33b65d78065dafb5286f620bd29b57a50caa1d91a8516`. No external runtime, throughput/general JPEG/metadata or other-target claim; old v0.3.0 immutable.

## v0.4.0 source qualification

Official Wang 1.0.11 Apple ARM64 CWANG=0, strict ownership zero (310 functions/17 modules). All 16 test files, 69/69 each Source VM, WBC and Native (207 actual executions, no skipped/unsupported); exact raw aggregate receipt SHA256 `ee19e819a0ea94c3bce6a476a3a4fad9b39b43335f09ae5228f7c380c933a65a`. Stable source-only scope: explicit BMP24/V4 RGBA32, noninterlaced intrinsic RGBA8 PNG, type2/10 truecolor TGA encode/decode; GIF still and bounded animation decode cursor; baseline gray/JFIF JPEG decode including exact DRI/RST and explicit orientation metadata, RGB24 baseline 444 encode; literal VP8L encode and bounded decode all four inverse transforms with ≤128 spatial groups; tight owned RGBA8 crop/orientation and alpha-correct resampling. Earlier immutable v0.3.0 unaffected. No general JPEG/WebP/GIF standards coverage, progressive JPEG, VP8 lossy/VP8X/animation, GIF encoder, PNG palette/other color variants/APNG/interlace, ICC, large-scale throughput or other hardware/platform qualification. Independent developer-only codec/reference comparisons per section; no external program dependency at runtime. Independent tag-installed consumer is the separate release gate.

## TIFF6 classic initial uncompressed strips (historical development scope)

`DecodeTiff(data,maxPixels,maxInputBytes,maxStrips)` accepts one classic TIFF IFD with sorted unique supported tags, II/MM byte order, chunky 8-bit black/white-is-zero gray, RGB or explicitly unassociated RGBA, compression=1 and ascending physically nonoverlapping strips. Bounds are 4,194,304 pixels, 32MiB input, 4,096 strips; metadata and all strip extents/nonoverlap are validated before output allocation. Orientation 1–8 is returned separately (default1, presence flag); pixels remain in stored order, no implicit rotate. Detached RGBA8 output and explicit alpha preserve hidden RGB. Refuses other compression, planar/palette/tiles, associated alpha, BigTIFF/multiple IFDs, ICC/unknown tags, malformed extents and arbitrary strip ordering. No auto-sniff or full TIFF support. Original authority: [TIFF 6.0](https://www.itu.int/itudoc/itu-t/com16/tiff-fx/docs/tiff6.pdf).

Standalone actual official Wang1.0.11 Mac ARM64 CWANG=0: strict zero diagnostics (25 functions, 2 modules), 17 tests each Source/WBC/native (51), no skipped/unsupported; independent `scripts/TiffReference.py` synthetic LE/BE grayscale/RGB/RGBA and explicit unrotated orientation five complete byte-for-byte RGBA matches with developer-only FFmpeg. No process/runtime dependency, additional platform or throughput claim. Immutable v0.4.0 unchanged.

Integrated public `Image.DecodeTiff` actual package strict319 functions/18 modules zero diagnostics and two direct public orientation/RGBA tests each Source/WBC/native (6), no skips/unsupported.

## JPEG SOF2 initial spectral selection checkpoint (historical development scope)

`DecodeJpegProgressive(data,maxPixels,maxInputBytes,maxMcus,maxCoefficientBytes,maxScanWork)` adds explicit bounded Huffman progressive spectral selection with Ah=Al=0, 8-bit grayscale or JFIF YCbCr 4:4:4/4:2:2/4:2:0. The existing baseline `DecodeJpeg` remains separate and unchanged in its supported profile. Both share one marker/Huffman reader, quantization/IDCT and centered chroma/color conversion. Complete nonoverlapping bands required in this profile, DC before AC, interleaved DC and single-component AC; bounded EOB runs, exact scans, checked all-one pad/EOI and optional single pre-scan DRI with cyclic restart/reset. Coefficient payload ≤32MiB, caller scan work ≤67,108,864, shared segment cap128, no partial preview or result on malformed input. DHT replacement only after first scan; no successive approximation, ICC, Adobe/CMYK, arithmetic coding, full progressive claim or throughput guarantee. Original standard semantics: [ITU-T T.81 Annex G](https://www.w3.org/Graphics/JPEG/itu-t81.pdf).

Actual official Wang1.0.11 Mac ARM64 CWANG=0 package strict330 functions/18 modules zero; new12 and unchanged prior JPEG encode/decode/restart/EXIF16 each Source/WBC/native (84 executions), no skips/unsupported. Developer-only real cjpeg 3.2.2 299/626/528-byte grayscale/444/420-restart custom spectral scans and corresponding baseline encodes; both independently decoded by djpeg and FFmpeg with exact baseline↔progressive RGBA within each decoder. Wang baseline↔progressive exact, centered fancy djpeg independent RGB MAE0.0131/0.0566/0.0937 and maxima1/2/2 (459 RGB components per sample). The initial high-frequency 420 FFmpeg comparison measured RGB MAE14.0131/max76 against the existing shared centered reconstruction; FFmpeg itself produced identical baseline and progressive bytes, and centered djpeg matched closely. This is explicitly a reconstruction-policy difference on that fixture, not a general identical-decoder claim. Independent hand-coded EOB run, malformed band/restart/work/EOI/refinement refusal and prior exact regressions. Retained initial wrong comparator receipt separately; no product change or relaxed matching threshold. No external runtime dependency; immutable v0.4.0 unchanged.

## APNG default-included RGBA8 animation (development source)

`NewApngAnimation(data,maxPixels,maxInputBytes,maxFrames,maxFrameWork,maxTotalWork)` is one owner-local bounded cursor for the PNG3 APNG subset: first frame is the full default IDAT image, intrinsic RGBA8 noninterlaced, strict acTL/fcTL/fdAT contiguous chunk sequence/CRC/rect/count and terminal IEND. No excluded default, ancillary/profile chunks or alternate colour types. One detached source, canvas, optional affected-rectangle PREVIOUS backup, one current frame PNG and returned detached snapshot; no accumulated frames. Each frame is reconstructed as minimal validated PNG using stock Checksum and sole existing PngCodec/stock Zlib authority, not a second decoder. Full container structure and conservative work reservation validated before canvas allocation; each compressed raster checked on demand before disposal/composition. Decoder failure closes cursor without a partial new frame; earlier caller-owned snapshots unaffected. Explicit SOURCE (all channels) or code-value straight-alpha OVER (alpha0 source leaves destination), disposal NONE/BACKGROUND (transparent black)/PREVIOUS (first PREVIOUS normalized to BACKGROUND). Exact rational delay numerator/denominator (zero denominator interpreted100), loop count metadata only; no scheduler, gamma/ICC conversion, encoding, broad APNG or performance promise. Caller caps up to4,194,304 pixels, 32MiB input, 256 frames, 4,096 chunks, aggregate abstract work2e9. Original [W3C PNG3 §11.3.6](https://www.w3.org/TR/png-3/#apng-chunk-types).

Actual standalone official Wang1.0.11 Mac ARM64 CWANG=0 strict146 functions/8 modules zero, 11 tests each Source/WBC/native (33), no skip/unsupported. Independent original synthetic 412-byte 3×2 four-frame wire with split IDAT/fdAT, SOURCE/OVER and both disposal controls, all four complete RGBA snapshots including hidden alpha exactly match developer-only FFmpeg; full raw SHA d8a3ff1a8ca62500c8a775158a0694911d897256fd59498c4ac1fd6de48d9535. Corrected only malformed-frame-count test budget to reach intended IEND check; earlier correct work refusal retained. No runtime external dependency, other platforms or physical media claim. Immutable v0.4.0 unchanged.

Integrated public `Image.NewApngAnimation` actual package strict341 functions/19 modules zero diagnostics and two direct public timeline/frame-count tests each Source/WBC/native (6), no skips/unsupported.

## JPEG SOF2 successive approximation (development source)

The same `DecodeJpegProgressive` entry now admits bounded full coefficient precision for the supported 8-bit Huffman grayscale/JFIF YCbCr 444/422/420 profile, with Ah/Al initial and one-bit refinement scans. Every component coefficient must progress through exact non-overlapping initial bands and adjacent precision stages until final Al=0; missing/reordered/refined-before-initial bands refuse, no partial preview. Shared packed signed16 coefficient storage, DC differential/low-bit reconstruction, AC magnitude correction/new-sign and exact zero-run/EOBRUN handling, restart resets, marker/table bounds and existing IDCT/chroma authority. Existing caller coefficient cap32MiB/scan-work67,108,864 retained; refinement scan charge doubled. Single fixed DRI, conservative table/marker/layout rules, no arithmetic/12-bit/CMYK/ICC/full generic JPEG or other platform/throughput claim. Based on ITU-T T.81 Annex G.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 package strict343 functions/19 modules zero, 10 new refinement +12 spectral +16 baseline encode/decode/restart/EXIF each Source/WBC/native (114), zero skip/unsupported. The three formerly valid-default refusals are explicitly superseded by malformed Ah/Al relation refusals; valid default is positively tested in the new suite. Independent real cjpeg 3.2.2 default 376B grayscale6 scans,791B444/773B420 restart10 scans: Wang baseline↔progressive identical; independent djpeg and FFmpeg each produce exact baseline↔progressive pixels. Centered djpeg RGB MAE0.0131/0.0566/0.0937, maxima1/2/2; prior high-frequency FFmpeg reconstruction discrepancy remains recorded. Original independent hand-coded 174/175/163B negative DC/signed AC insertion, 16-zero ZRL refinement and two-block EOBRUN correction all complete RGBA exactly match djpeg, with independent FFmpeg baseline↔progressive parity. Explicit EOBRUN overrun, invalid progression/order and incomplete refinement refusal. No external runtime; immutable v0.4.0 unchanged.

## TIFF6 PackBits strips (development source)

The same `DecodeTiff` now also admits classic compression32773 PackBits on the existing 8-bit chunky gray/RGB/unassociated RGBA single-IFD ordered-strip profile. One exact per-row packet parser reused for full preflight and decoding: literal1–128, repeated2–128, explicit -128 no-op, no output run crossing a row, exact row length and strip input consumption (no-op-only suffix allowed). Source strip and metadata nonoverlap/extent before decoding; every compressed strip raster preflight before final output allocation, then one reused row scratch ≤65,536 bytes and sole exclusive-owner row colour conversion for both compression1/32773. Existing caps4,194,304 pixels/32MiB input/4,096 strips and unrotated orientation metadata preserved. No LZW/Deflate/tiles/palette/associated alpha/BigTIFF/ICC or arbitrary TIFF/support/performance claim.

Actual Wang1.0.11 Mac ARM64 CWANG=0 whole package strict350 functions/19 modules zero diagnostics, new9 public PackBits +17 original TIFF +2 public prior tests each Source/WBC/native (84), no skip/unsupported. Independent original 310/440/489B synthetic BE/LE white-gray/RGB/unassociated RGBA compressed wire with repeat/literal/no-op packets and final short strip, all three complete RGBA byte-identical with developer-only FFmpeg including alpha. Row crossing, truncation, no output and surplus output explicit refusals; prior uncompressed exact regression unchanged. No external runtime; immutable v0.4.0 unchanged.

## v0.5.0 source qualification

The bounded source scope adds complete supported SOF2 spectral/ordered successive approximation through Al=0, default-included intrinsic RGBA8 APNG cursor, and classic TIFF6 uncompressed/PackBits gray/RGB/unassociated RGBA ordered strips, while preserving all v0.4.0 image and transform profiles. Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict350 functions/19 modules zero diagnostics. Final version-coupled 23 test files, 132 each Source/WBC/native (396 actual executions), explicit strict each mode, no skips/failures/unsupported; raw aggregate receipt SHA256 `1e450c5a87c1652d05aac9625bd879d4781e4d6a8061761a95eb9f5d3345c17c`. Independent original synthetic and real maintainer encoder/decoder results in the individual sections above, including reconstruction-policy differences; no runtime external tools, other-target, hardware, generic codec or throughput claim. A separately installed exact v0.5.0 tag and consumer verification is required for the source-only release record; previous v0.4.0 immutable.


## Lossless animated WebP (development source)

`Image.NewWebpAnimation(data,maxPixels,maxInputBytes,maxFrames,maxFrameWork,maxTotalWork,colorSpace)` admits a bounded RFC9649 VP8X/ANIM/ANMF cohort with one lossless VP8L chunk per frame. Strict RIFF/chunk padding/flags/order and even offsets, rectangle, frame and aggregate abstract work checks precede canvas allocation; decoded dimensions and actual alpha checked before composition. One detached source/canvas, current decoded frame and detached returned snapshot, no accumulated frame history. All VP8L raster decoding remains in the existing decoder. Shared FrameCanvas and exact sRGB transfer table also replace the former separate APNG compositor and resampling LUT authority without changing their supported policies. SOURCE copies hidden RGBA exactly; explicit OVER colorSpace0 is nearest-rounded code-value, 1 is linear-sRGB Q16. Both-alpha-zero OVER canonicalizes to transparent black, while APNG retains its prior destination-hidden policy. ANIM BGRA background explicitly used for initial canvas and disposal (viewer policy), NONE/no-dispose otherwise; exact integer frame milliseconds/start/loop metadata only, no scheduler. Caps 4,194,304 pixels/32MiB input/256 frames, per-frame abstract work500m and aggregate2e9. No lossy VP8/ALPH/ICC/unknown chunks, encoder, generalized animated WebP, throughput or other platforms. Original [RFC9649 §2.7.1.1](https://www.rfc-editor.org/rfc/rfc9649.html#section-2.7.1.1).

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict366/22 zero diagnostics: 9 public WebP animation + 3 compositor +13 existing APNG +3 existing transform cases each Source/WBC/native (84 actual executions), no skips/failures/unsupported. Real maintainer-only cwebp/webpmux 334B synthetic four-frame 5×3 animation; 12 full RGBA independent arithmetic snapshots for code-value, linear and explicit nonopaque background. Independent Pillow/libwebp differs on frame1 blend by -1 in red/blue (127/126 vs rounded128/127), retains both-zero hidden RGB 07132b instead of zero, and fills two disposed pixels with transparent black instead of explicit ANIM 11223340. These exact observed alternate complete outputs are pinned separately; initial external equality refusal retained, no Wang expectation or product changed. No external runtime dependency; source-only stable v0.5.0 remains immutable.


## TIFF compression8 Deflate strips (development source)

`Image.DecodeTiffDeflate(data,maxPixels,maxInputBytes,maxStrips,maxStripWork,maxTotalWork)` explicitly admits TIFF compression8, Predictor1 only, on the same classic single-IFD ordered strips, 8-bit gray/RGB/unassociated RGBA profile. Original `DecodeTiff` remains compression1/32773 with unchanged scope. Shared parser, row conversion and sole stock `Zlib.decode_window`: exact bounded zlib stream and decompressed sample extent per strip, no concatenation, dictionaries, trailing input or output. Complete directory/range/nonoverlap and conservative work reservation before output allocation; compressed stream decode validated on demand, failure returns no partial pixels. One current decoded strip and private output; caller caps 4,194,304 pixels/32MiB input/4096 strips, per-strip work500m and aggregate2e9. No Predictor2, LZW, compression32946, tiles, palette, associated alpha, BigTIFF, ICC, arbitrary TIFF or throughput/other platform claim.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 package strict369 functions/22 modules zero diagnostics, new13 + prior28 TIFF cases each Source/WBC/native (123 executions), no failures/skips/unsupported. Independent zlib-produced 333/432/485-byte BE gray/LE RGB/BE RGBA three complete 7×5 RGBA fixtures exact with maintainer-only FFmpeg. Late Adler corruption, truncation, trailing/concatenated streams, dictionary, short/long output, alternate compression, overlap, work cap, old API refusal and detached result checked. No external runtime dependency, immutable stable v0.5.0 retained.


## TIFF8 horizontal Predictor2 (development source)

The explicit `Image.DecodeTiffDeflate` adds only TIFF Predictor2 horizontal differencing for admitted 8-bit chunky compression8 strips; Predictor1 unchanged, legacy `DecodeTiff` continues to reject Predictor2. Each channel is reconstructed modulo256 from the preceding pixel in the same row, with reset at the first pixel of every row, including single-pixel rows and final short strips. One reused row scratch ≤65,536 bytes, existing exclusive row colour conversion, exact additional sample-work charge reserved before output allocation. Other predictor values, compression32946, LZW, 16-bit, tiles, planar/associated-alpha, general TIFF and throughput remain unsupported. Actual official Wang1.0.11 Mac ARM64 CWANG=0 package strict369/22 zero, new5 + prior41 TIFF cases each Source/WBC/native (138 executions), no failures/skips/unsupported. Independent 221/248/268/222-byte zlib-generated BE gray/LE RGB/BE RGBA and 1×3 LE RGBA fixtures, all four complete RGBA byte-identical with maintainer-only FFmpeg. Exact work boundary, prior API refusal, Predictor1 and malformed predictor controls. No external runtime; stable source v0.5.0 unchanged.


## v0.6.0 source qualification

Bounded new lossless animated WebP with shared canvas/sRGB authority (existing APNG and transform policies retained); explicit TIFF compression8 Predictor1/8-bit horizontal Predictor2. All v0.5.0 supported profiles retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict369 functions/22 modules zero diagnostics; final version-coupled 27 test files, 162 each Source/WBC/native, explicit strict each mode (486 actual executions), no failed/skipped/unsupported. Raw aggregate receipt SHA256 `b2ab2f7a88eab5182a86560219c8250fdb5fb8f9c6707e019369fb44e7a4d281`. Independent real maintainer WebP encoder and exact normative compositor snapshots (external policy differences explicitly disclosed), TIFF zlib/Deflate/Predictor2 complete pixels independently verified; no external runtime, other target, hardware, generic codec or throughput claim. Separate exact immutable-tag installed consumer required for the source-only stable release record; previous v0.5.0 remains immutable.


## Full-canvas native APNG writer (development source)

`Image.NewApngWriter(width,height,frames,loop,maxPixels,maxOutputBytes,maxWork)` accepts a known 1–256-frame count and tight RGBA8 full-canvas frames through `Append(rgba,delayNumerator,delayDenominator)` (0–65535 numerator and positive 1–65535 denominator). SOURCE/NONE only, always default-included first image, exact acTL/fcTL/IDAT/fdAT/IEND sequence and stock CRC; each frame uses sole existing stock PNG stored-DEFLATE encoder and checked single IDAT container, no duplicate raster codec. Full output extent and conservative abstract work reserved before allocation; maximum4,194,304 pixels, 32MiB output and2e9 work. One exact-size private encoded buffer, current stock PNG and temporary full detached Slice at Finish; no all-frame raw history or zero-copy claim. Invalid frame/timing is retryable without effects, incomplete Finish exposes no partial bytes, cancellation closes owner, completed Finish transfers detached output and cannot repeat. No file I/O, arbitrary partial/OVER/disposal encoder, bitrate/compression-ratio, playback/GIF/general animation or hardware claim.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict382 functions/22 modules zero, 4 new + prior APNG13 and PNG2 each Source/WBC/native (57 actual executions), no skips/failures/unsupported. Independent exact 334-byte 3×2 three-frame APNG (stock stored zlib, CRC, sequence, rational delays), complete wire equal to Wang output in all modes and independent maintainer-only FFmpeg complete RGBA pixels including hidden alpha exact. 4228-byte 1024×1 stored block boundary (4096+1 scan bytes) exact independent digest, validates existing decoder roundtrip. Exact output/work bound, invalid frame/time, premature Finish, cancellation, detached bytes and previous decoder/PNG tests retained. No runtime external tool; stable v0.6.0 remains immutable.


## Native opaque indexed GIF89a writer (development source)

`Image.NewGifIndexedWriter(width,height,frames,loop,palette,maxOutputBytes,maxWork)` takes an explicit exact global RGB palette of 2–256 power-of-two colors, declared 1–256 full-canvas frames and loop count0–65535. `Append(indices,delayCs)` requires exact one-byte-per-pixel indices within palette and centisecond delay0–65535; opaque GIF89a, full canvas disposal1, no alpha inference, local palette, RGBA quantization or hidden lossy mapping. Existing GIF module and sole DecodeRaster unchanged; new inverse LZW dictionary encoder (4096 codes, 8192 bounded open-address slots, epoch resets), exact decoder-aligned 3–12-bit widths, bounded 255-byte subblocks and EOI, no literal-only clear spam. One caller-capped private output buffer ≤16MiB, one current private compressed frame and bounded dictionary/scratch, final detached Slice; no accumulated raw frames or zero-copy guarantee. Pixel cap4,194,304, work≤100m abstract; each attempted private compression bounded by remaining accepted-frame work (refusals do not advance frame or publish bytes), exact output and cost checked before commit. Incomplete Finish exposes no partial bytes; cancellation closes and Finish returns a detached result once. No file I/O, GIF alpha/quantization, other encoder profile, throughput/realtime or external runtime claim.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict401/22 zero diagnostics, 4 new +9 prior GIF still/cursor tests each Source/WBC/native (39 actual executions), no errors/skips/unsupported. Independent original bytestring dictionary encoder and separate decoder-state width pack: three-frame 117B exact complete wire, 1000-pixel two-color run138B (78B LZW), 8192-pixel 256-color stress12,035B (11170B LZW, widths9/10/11/12 with 766/1076/2048/4098 codes and3 clears including initial clear), exact independent digests across all Wang modes and complete RGBA exact Pillow/FFmpeg maintainer decoder. Prior decoder roundtrip, exact cap−1 refusal, invalid palette/index/timing/incomplete/cancel and detached snapshot checks. No external runtime; stable v0.6.0 immutable.


## v0.7.0 source qualification

New bounded full-canvas native APNG writer (explicit RGBA8 SOURCE/NONE, stock PNG/CRC) and opaque indexed GIF89a writer (caller exact global RGB palette, bounded native LZW), prior v0.6.0 supported scopes retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0, Git-only PATH and Git transport disabled, strict401 functions/22 modules zero diagnostics; final version-coupled 29 test files, 170 each Source/WBC/native, explicit strict each mode (510 actual executions), zero failed/skipped/unsupported. Exact source/test readset, own manifest/toolchain and lock unchanged pre/post; raw aggregate receipt SHA256 `10fc520b294387e913ec9c79cb452b97e2059565c561b3892164cf5405e15b68`. Independent exact synthetic encoded wire/pixels and decoder roundtrip, maintainer FFmpeg/Pillow only; no implicit GIF RGBA quantization/transparency, arbitrary APNG profile, compression ratio/throughput, hardware, other platform or runtime external dependency. Independent exact immutable-tag installed consumer required for source-only stable release record; prior v0.6.0 remains immutable.


## Native full-canvas lossless WebP writer (development source)

`Image.NewWebpAnimationWriter(width,height,frames,loop,backgroundRgba,maxPixels,maxOutputBytes,maxWork)` takes an exact declared1–256 full-canvas tight RGBA8 frame count, loop0–65535, explicit 4-byte RGBA background written ANIM BGRA and per-frame `Append(rgba,durationMs)` 0–16,777,215ms. Full SOURCE/no disposal only (ANMF flag2); actual frame alpha OR sets VP8X alpha at Finish, background metadata itself is separate. Shared existing literal-only VP8L still encoder and one exact shared encoded-length helper, checked sole nested VP8L identity before copy, exact even RIFF/ANMF extents. Pixel cap4,194,304/output32MiB/abstract work2e9 checked before exact private encoded-buffer allocation. One current encoded still plus final detached output Slice, no accumulated raw-frame history, zero-copy or compression-ratio claim. Invalid caller frame retryable before output effects; incomplete Finish no partial publication, cancellation closes, final detached output once. No arbitrary partial/OVER/disposal, lossy VP8, profiles/ICC, file I/O/playback/throughput or runtime external dependency.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict414 functions/22 modules zero diagnostics, 3 new plus prior still1/cursor9 each Source/WBC/native (39 actual executions), no skipped/failure/unsupported. Independent canonical literal bit-list and RIFF reference 686B 3×2 three-frame animation, exact complete wire and 202B per-frame still bytes across all Wang modes. Maintainer-only Pillow full animation and webpmux exact nested VP8L extraction then FFmpeg decode: all complete RGBA including hidden alpha-zero RGB exact. Opaque 238B nonopaque background metadata, max24-bit delay/16-bit loop and false alpha declaration exact through cursor, all cap/invalid/retry/cancel and old decoder/encoder regression. Stable v0.7.0 immutable.


## Explicit binary-transparent indexed GIF89a writer (development source)

`Image.NewGifTransparentIndexedWriter(width,height,frames,loop,palette,transparentIndex,maxOutputBytes,maxWork)` uses the same bounded indexed owner and sole inverse LZW encoder as the opaque path. Explicit global palette entry must be in-range and RGB000000; that exact index (not color equality) becomes transparent and the global background index. Full-canvas frames only, disposal2 and transparency flag/index; existing cursor backgroundMode0 clears previous canvas to transparent black before next frame, canonical hidden RGB zero. Other caller-selected backgroundMode1 remains explicitly opaque. No arbitrary transparent color, partial alpha, RGBA quantization, dither, partial frames/OVER or new encoder authority; old opaque constructor/bytes unchanged. Same16MiB encoded/pixel/work/frame bounds, invalid frames retryable before effects and detached Finish only.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict417 functions/22 modules zero, new3+prior13 GIF cases each Source/WBC/native (48 actual executions), no failures/skips/unsupported. Independent118B 3×2 three-frame complete wire with opaque black index0 and transparent black index2, previous-frame clear/fully transparent final snapshot, exact wire/own full RGBA. Maintainer-only Pillow complete RGBA exactly matches canonical reference; FFmpeg agrees visible RGB and alpha exactly but differs in 33 hidden RGB components under alpha0, explicitly distinct decoder policy. Exact mode1 alternate opaque background, two-color/max delay/loop, invalid palette/index/extent/delay/output cap−1, retry/cancel and all old opaque byte regressions. No external runtime; stable v0.7.0 remains immutable.


## v0.8.0 source qualification

New bounded native full-canvas lossless animated WebP writer (sole literal VP8L encoder and shared length, explicit SOURCE/no disposal and alpha/background/time) and explicit canonical binary-transparent indexed GIF writer (same inverse LZW and opaque path), all prior v0.7.0 supported profiles retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0, Git-only PATH and transport disabled, strict417 functions/22 modules zero diagnostics. Final version-coupled 31 test files176 each Source/WBC/native, explicit strict every mode (528 actual executions), zero failed/skipped/unsupported; exact source/test readset, own manifest/toolchain/lock unchanged before/after. Raw receipt SHA256 `83443531c345d44cdb936314724e53bb16b16dea18db3886fa3ce2e5140d1acd`. Independent complete wire and pixels, maintainer-only Pillow/webpmux/FFmpeg; explicit GIF decoder hidden-RGB difference (33 components, visible RGB+alpha exact). No implicit quantization/partial alpha, arbitrary encoder, bitrate/throughput/physical/hardware/other-target or external runtime claim. Independent exact immutable tag installed consumer required for stable source-only release record, previous v0.7.0 immutable.

### Explicit lossy global GIF palette and RGBA8 index mapping (development source)

`Image.NewGifPaletteBuilder(entries,threshold,matte,maxSamples,maxWork)` accumulates a global palette over caller-selected tight straight RGBA8 sample frames with `Add(rgba,width,height)`, then publishes one detached `Build()` result. Entries must be a power of two 2–256; each sample geometry ≤16384 per axis, cumulative samples ≤4,194,304 (including transparent), caller abstract work ≤2 billion. Threshold 0 explicitly mattes every pixel to opaque RGB; threshold 1–255 reserves canonical black transparent index0 and makes alpha strictly below threshold transparent. Other pixels, including partially transparent retained pixels, are explicitly composited against caller RGB matte with code-value integer half-up divide by255. No dithering, implicit quantization, color-profile conversion, retained raw frames, or automatic quality/rate guarantee.

512KiB dense RGB5 histogram stores uint32 count and RGB sums; maximum channel sum 1,069,547,520. Fixed 6144B box data and 128B axis counts plus owned 3B matte (530,563 bytes scalar byte payload, excluding language objects/result). Weighted box priority is population × largest occupied 5-bit-axis range; ties choose earliest box and R/G/B axis. Split minimizes absolute population imbalance with lowest cut on ties; tighten disjoint children, weighted actual RGB means rounded half-up, stable box order, final unused entries repeat last retained palette color, all-transparent palette black. `UsedColors` counts occupied nontransparent boxes only. Build charges conservative abstract scan/choice reservation 32768 + (target-1)×(65536+256+160) + entries, target=entries minus reserved transparent slot, apart from one unit per accepted sample in Add. No interpretation of work units as wall time or process RSS.

`Image.MapGifPalette(rgba,width,height,palette,threshold,matte,maxPixels,maxWork)` explicitly maps a frame to one owned byte per pixel with the same caller alpha/matte policy and exact minimum squared code-value RGB distance (lowest index wins ties, reserved transparent excluded). Caller supplies the palette; preflight work one pixel unit plus one candidate-comparison unit per nonreserved entry (including possible transparent pixels), ≤2 billion. Result reports retained/transparent counts, RGB squared/absolute error sums and maximum channel error relative to retained **composited** RGB, not raw RGB or alpha fidelity. Caller may sample only selected frames to build one global palette, then map subsequent frames independently; passing mismatch policy is caller error. Feed exact palette/indices into existing opaque or binary-transparent indexed GIF writer; old writers and LZW authority unchanged. No large-image throughput or general visual quality claim.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict435 functions/23 modules zero diagnostics, four new + sixteen unchanged GIF tests × Source/WBC/native (60 actual passes, no skip/fail/unsupported). Independent sparse tuple reference generates exact palette/index/error vectors and two-frame GIF writer/cursor decoded RGBA; 4-color mixed frames SSE12671/4996, absolute error sums289/180, maximum81/42, retained5 each; opaque matte fixture SSE29/max3; 256 exact distinct-bin colors zero SSE. These are tiny synthetic fixture-specific errors, not typical screenshot quality. Raw affected receipt SHA256 `2c46b9cd3d793b1a327c3b253a678902901c8920dc432cf8c97b4055ccae3716`; single four-case test commands including start/compile overhead were Source1911.8ms, WBC1227.2ms, native465.4ms, not throughput benchmarks. Image v0.8.0 stable tag and prior release stay immutable.

### v0.9.0 qualification

New explicit caller-opt-in lossy global GIF palette builder and nearest RGB index mapping only; existing indexed writers unchanged. Bounded selected-frame RGB5 histogram/weighted deterministic median cut, explicit matte or binary threshold, transparent black reservation, caller work budget, composited retained RGB error metrics, no raw-frame accumulation, dithering, implicit quantization, universal quality or rate guarantee. Prior v0.8.0 profiles retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0, Git-only PATH and Git transport disabled, strict435 functions/23 modules zero diagnostics, 32 test files180 each Source/WBC/native (540 actual executions, zero failed/skipped/unsupported). Source/test closure, manifest/toolchain and lock unchanged pre/post. Raw aggregate receipt SHA256 `e94f201c42fa5af0fa74c43286c132907fa1d98822a2d90f8a5019952047e79a`. Independent exact tiny palette/index/error and two-frame decoded GIF reference, 256 exact colors zero SSE; no throughput/physical/other target/runtime external dependency. Independent immutable-tag installed consumer required before release; prior v0.8.0 immutable.

### Explicit fixed-Huffman compressed RGBA8 PNG (development source)

`Image.EncodePngCompressedRgba8(rgba,width,height,maxPixels,maxOutputBytes,maxWork)` is a separate opt-in encoder. Existing `EncodePngRgba8` stock stored-block output bytes and APNG stored writer are unchanged. This path writes original RFC1950/1951 one final fixed-Huffman DEFLATE block with a greedy exact single last-position 3-byte hash candidate (65536 slots, 262144 byte table), distances1–32768, lengths3–258 including source-verified overlap; no dynamic trees, hash-chain search, hidden stored fallback or external runtime. A collision is always compared against actual source bytes. Fixed canonical code/extra-bit ranges and stored checksum authority: stock Checksum.Adler32 and CRC32, stock PngCompressed/Zlib decoder; new encoder does not duplicate decoder. Before compression, one top-down filtered RGBA8 buffer chooses each row's filter0–4 by minimum sum of signed-byte residual absolute values, lower filter number wins ties. Exact original straight RGBA including hidden RGB under alpha0 retained. Shared locally owned minimal frame PNG builder is extracted from existing APNG standalone-frame reconstruction: raw zlib mode or APNG IDAT/fdAT checked chunk extent/tag/total, APNG caller still validates original CRC/sequence. Final intrinsic RGBA8 PNG has one IDAT and IEND; no metadata/interlace/wider format claim.

Geometry≤16384 per axis, ≤4,194,304 pixels; exactly w*h*4 input bytes, filtered≤16,793,600, caller PNG output≤32MiB. Fixed DEFLATE bound ceil((9*n+10)/8)+6 for filtered bytes n; cap applies while writing private bitstream and no partial publication. Work preflight abstract 6×RGBA bytes + height + (32×filtered bytes+66560) + 2×min(DEFLATE worst bound, caller output cap−57)+57; ≤2 billion. Work units cover bounded filter/match/table/frame operation model, not elapsed time or exact instruction count. Private filtered buffer, 256KiB hash +858B code table, capped encoded bitstream and detached zlib result then owned final PNG; no zero-copy, constant memory or RSS claim. A noisy input may be **larger than stored**; caller chooses this explicit mode.

Actual exact official Wang1.0.11 Mac ARM64 CWANG=0 strict459 functions/24 modules zero, 8 new +19 prior PNG/APNG cases each Source/WBC/native (81 actual), no fail/skip/unsupported; receipt SHA256 `35e594b4806ded30b5bd7a17a65e570b4e452b6b038ea7545b964263c05459d8`. Independent Python bit-string reference, standard zlib decompression and developer-only Pillow complete synthetic RGBA including hidden pixels; test exact compressed wire hashes/lengths and stock decoder/old stored lengths. All five filters across cohort, overlap258, collision and every length/distance virtual boundary including32768, cap-exact and cap−1. Initial four call-site syntax red SHA `29ac064e55aba07dcb186ccda930331b108dd65f7db4c7ebbe20ec5121e9116b`; second exclusive-borrow framing refusal SHA `2d658f336e1b4625690689662810124cdf10c223d232a858a5d6679b35a2e00b`; corrected sole locally owned shared frame helper, no checker weakening or fixture relaxation. Tiny measured complete PNG bytes compressed/stored: flat32×16 94/2132, gradient32×16 193/2132, noise16×16 1160/1108 (larger), hidden3×3 98/107, filter cohort4×4 136/136. These are exact synthetic witnesses, not a typical screenshot ratio.

Tiny developer native timing witness `PngCompressionBench.wang`: warm each then three interleaved samples each, same exact fixture sizes and byte hashes checked outside timing. Median stored/fixed wall-clock µs: flat443/933, gradient379/901, noise181/982. Strict461/25 zero, actual native receipt SHA `8152196ff39035e174cf85cf1ae355b4fc172740b7f7b4cb9c7bfe7998f1d90b`. Initial standalone timing check E_GIT_PACKAGE_SCOPE SHA `41c49d1ec1d19da3d91864db4767e5a5d76086f3fd2b46b4faeb2a26ee309bb8`; identical bench was built from an isolated ordinary package with only entry changed, not product graph. These very small timings include allocations/checks and are not throughput, FPS or large-image estimates; no external runtime. Stable v0.9.0 immutable.

### Explicit variable-size compressed APNG writer (development source)

`Image.NewApngCompressedWriter(width,height,frames,loop,maxPixels,maxOutputBytes,maxWork)` independently opts into the existing full-canvas SOURCE/NONE APNG owner with sole fixed-Huffman compressed PNG raster path. No stored fallback or second encode/CRC authority. Known1–256 frames, loop0..4294967295, exact rational delay numerator0..65535 and denominator1..65535, tight RGBA8 incl hidden RGB, geometry≤16384 per axis and ≤4M pixels. Existing fixed stored writer unchanged. Shared checked frame append uses stock Png.inspect_rgba8_container (exact dimensions/single IDAT and CRC) then existing fcTL/IDAT/fdAT/sequence/CRC authority. Variable current compressed payload may differ per frame; private cap buffer≤32MiB and one current PNG/filtered raster/zlib scratch, no all-frame raw accumulation. Finish only at exact count, writes IEND and detached used-range Slice; no zero-copy or RSS claim.

Before allocation require minimal wire envelope 61+62×frames and reserve 2×maxOutputBytes+65 work (output/final copy/header). Before each compressed append protect remaining minimal fdAT envelope62 per future frame and IEND12; cap current IDAT payload before encoding. Shared still encoder bound/work formula, additional conservative frame verification/copy/CRC reservation 3×current bounded zlib payload+frame overhead+57. Accepted-frame cumulative reservation ≤caller maxWork≤2 billion; each attempted frame processing bounded by remaining work, retryable refusals don't charge accepted-frame work, no aggregate bound over unlimited caller retry calls. Invalid input/timing or cap/work/encode refusal does not mutate index/sequence/output; internal identity refusal closes. Caller can retry different content if cap remains; no partial encoded output. Cancel closes and Finish on incomplete refuses.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict465 functions/24 modules zero, 3 new +27 prior PNG/APNG cases each Source/WBC/native (90 actual), no fail/skip/unsupported. Raw receipt SHA256 `a8d845833e8009c0480de8320fe07a1f6e01761e03a8f34bd1fa22341a81eac4`. Independent developer-only APNG container oracle reuses exact prior original PNG bit-string reference in disposable scratch and Pillow verifies all complete RGBA frames incl hidden; reference SHA256 `a5098e4c39ee9b80d1dabe0069312fe9bde2737b639ff90e43c44e25bc7f438b`. Three synthetic16×16 frames (flat/gradient/noise) complete variable compressed APNG1500B, exact standalone zlib payloads31/140/1106, prior stored3376B; exact cap−1 rejects final noisy frame before effects, retry final flat gives exact425B with payloads31/140/31. Exact loop and rational durations, caller mutation/detached outputs, minimum geometry/output/work limits and prior still/stored bytes. Fixture-specific byte counts only, not practical animation bitrate, throughput or generic screenshot ratios. No external runtime/other target/physical capture claim. Stable v0.9.0 unchanged.

### v0.10.0 qualification

New explicit fixed-Huffman compressed intrinsic RGBA8 PNG and variable-size full-canvas SOURCE/NONE compressed APNG writers, deterministic row filtering, bounded greedy verified LZ77, stock checksum/decoder and shared checked frame authority. Old stored mode/bytes unchanged, no fallback/dynamic tree/unsupported profiles; prior v0.9.0 scopes retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0, Git-only PATH and Git transport disabled, strict465 functions/24 modules zero diagnostics, 34 test files191 each Source/WBC/native (573 actual executions), zero failed/skipped/unsupported. Exact62 source/test closure and own manifest/toolchain/lock unchanged pre/post. Raw aggregate SHA256 `1bb535756c83f63c83c95b674a308778b80264a8740bf6e150dab28901d6813e`. Independent zlib/Pillow complete synthetic RGBA and exact wire; tiny flat/gradient/noisy/hidden PNG and three-frame variable APNG size results scoped only (noise can expand), native tiny timing shows compressed slower, not typical ratios/throughput or other target/physical device/runtime external claim. Independent exact immutable-tag installed consumer required before stable release; prior v0.9.0 immutable.

### Explicit bounded sequential PNG row chunks (development source)

`Image.PlanPngRows(width,height,maxPixels,maxOutputBytes,maxWork)` computes virtual bounds without image-sized allocation. `Image.NewPngRowWriter(...)` provides a caller-owned **incomplete-until-Finish** stream: Header once, Append exact zero-based sequential row index and tight straight RGBA8 bytes, then Finish only after all rows yields IEND and Complete=true. Each successful step returns one detached chunk and exact cumulative emitted bytes; no aggregate output retained, no filesystem or capture action. Invalid/out-of-order rows, insufficient cap/work or encode refusal do not advance index/bytes/state, caller may retry before effects. Cancel closes, no further append/finish; already delivered pieces remain caller-owned and are not a complete PNG until valid IEND. Caller must discard incomplete stream and independently commit a transactional sink only after successful Finish.

Explicit landscape geometry up to7680×4320 and ≤33,177,600 pixels, max logical output≤160MiB (167,772,160), caller abstract work≤8 billion, signed64 cumulative bounds. One previous detached RGBA row≤30,720B, one filtered row≤30,721B, rolling stock Adler32; transient current fixed code table858B and latest-position hash262144B, bounded bitstream (≤34,567B) and detached block, one exact IDAT chunk≤34,581B (max geometry, multi-row). No whole raw image/output allocation, growing history, zero-copy or process RSS claim. Same deterministic signed residual filter0–4 and lower tie, same fixed-code greedy verified LZ77 Body and stock checksum / shared intrinsic header/IEND. One zlib stream, one independent fixed-Huffman block per row (history resets per row), nonfinal row followed by an **empty** nonfinal stored block solely to align byte boundary; no pixel stored fallback or second compressor. First IDAT carries one zlib header, final row BFINAL1 and global Adler32 trailer. Full intrinsic RGBA8 including hidden alpha0. Prior stored and compressed still/APNG exact wire unchanged.

Let n=4×width+1. Conservative raw fixed row bound final=`ceil((9n+10)/8)`, nonfinal=`ceil((9n+13)/8)+4`; min entire output=47+18×height, worst=51+(height−1)×(12+nonfinal)+12+final. Abstract row work=6×rowBytes+1 + (32×n+66560) +2×n+3×(rowBlockBound+6)+12, total45+sum rows; conservative full-work preflight and future output minimum18 per later row plus IEND12. Work is not wall time/instruction count. Actual cap checked while private row encoded, no partial row result. 4K3840×2160 virtual worst37,365,887B, max chunk17,301B, work1,583,033,793; 8K7680×4320 worst149,381,327B, max chunk34,581B, work6,044,224,353. Only **virtual geometry/arithmetic** verified, no actual 4K/8K allocation, throughput, device or large disk test. Prior whole-image PNG encode/decode caps 4M pixels/32MiB unchanged.

Filesystem boundary: exact released Wang1.0.11 `docs/fs.md` `open_new_byte_writer(path,total)`/append/commit is an explicit Linux x64 anonymous held-byte writer with **known exact total before open**, Mac/Win unsupported; atomic-new whole-byte publication limited8MiB. This variable-size row stream does not acquire or support a one-shot high-res local output transaction. A replayable source could independently determine exact total on first pass then reproduce verified chunks for Linux held writer, not implemented here; one-shot desktop capture requires separate typed transactional sink/provider. No hidden path, append-to-visible file, external executable, or fallback.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict490 functions/25 modules zero, 4 new +30 prior PNG/APNG cases each Source/WBC/native (102 actual, zero failed/skipped/unsupported); receipt SHA256 `733ced4b1b87c2c92fb6ff702f4b75ea2240de54158347832dfa708f15d94e79`. Independent original bit-list prior body reused in disposable developer oracle, standard zlib and Pillow full synthetic RGBA incl hidden, reference SHA256 `bd97a4595f23061e29e460e5cd1b204e64db4635e0171158fc24fdf8642e5e68`. Exact tiny8×3 wire153B with chunks33/33/22/53/12 and filters1/2/0; cap−1 rejects final row then lower-size retry121B, exact single-row76B; mutation/detach, sequence, min cap/work, Finish/cancel, unchanged old wire regression and pure virtual 4K/8K plan/control. No runtime external dependency or physical high-resolution claim. Stable v0.10.0 immutable.

### v0.11.0 qualification

New explicit sequential intrinsic RGBA8 PNG row stream and pure virtual up-to-8K landscape plan. Shared fixed compressor/filter/checksum/header authority, independent per-row fixed blocks and empty stored alignment only, bounded previous row/transient scratch, detached chunks and exact cumulative cap/work/sequence/Finish; caller must commit only complete IEND, no file publication or capture. 4K/8K **virtual arithmetic only**, no actual high-resolution allocation or disk; exact released1.0.11 Linux held byte writer needs known total before open and Mac/Win unsupported, old whole-image caps unchanged. All v0.10.0 scoped codecs/transforms/prior exact wires retained. Official Wang1.0.11 Apple ARM64 CWANG=0 Git-only PATH transport disabled, strict490 functions/25 modules zero diagnostics, 35 files195 each Source/WBC/native (585 actual executions), no skipped/fail/unsupported. Exact64 source/test closure and manifest/toolchain/lock unchanged pre/post; raw aggregate SHA256 `feff7fbd9fb9331d98ae43a94a75f8e543a1d1dfed7ee9db5ff59949158263a4`. Independent synthetic zlib/Pillow complete RGBA and exact tiny row bytes153/121/76; no typical compression/throughput/device/other target/external runtime. Independent exact immutable-tag installed gate before stable release; prior v0.10.0 immutable.

## Explicit classic TIFF RGBA8 export (development source)
`Image.EncodeTiffRgba8(rgba,w,h,little,rowsPerStrip,maxPixels,maxOutputBytes,maxStrips)` writes one classic TIFF 6.0 IFD, uncompressed tight top-down straight RGBA8 with ExtraSamples=2 (unassociated alpha), little- or big-endian, explicit positive rowsPerStrip up to height. Sorted twelve known tags, Orientation=1, one SHORT BitsPerSample array, inline one-strip LONG offset/count or two nonoverlapping LONG arrays, ascending contiguous strips and exact short final strip. The exact extent is 166 + 4*w*h bytes for one strip, or 166 + 8*strips + 4*w*h for multiple. Checked dimensions max16384, caller pixel cap ≤4,194,304, output cap ≤32MiB, strip cap ≤4096 and exact source extent before allocating output; result detached and no publication on refusal. Hidden RGB of fully transparent pixels preserved, no implicit rotation, compression, associated alpha, palette, grayscale, arbitrary metadata/ICC, tiles, multiple IFD, BigTIFF, direct file publication, capture, or throughput claim. Uses existing stock Binary endian writers and the sole existing TIFF raw decoder for exact roundtrip; no external runtime.

Independent original `scripts/TiffEncodeReference.py --ffmpeg <developer-tool>` checked four exact wire images via Python struct (218-byte LE and BE 3×3 two-strip examples, 202-byte LE single strip, 170-byte BE 1×1), Pillow and pinned developer-only FFmpeg complete RGBA including hidden alpha-zero RGB. Initial FFmpeg image2pipe invocation returned rc234 before tests; corrected only external invocation to temporary tiny TIFF path, retained raw SHA256 `b4ab44b280147edd91b0f98a56e3c1d8d2859ebfe937ff209b085a44eb95e3f3`, no product/expected change. Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict493/25 zero diagnostics and 5 new+46 unchanged TIFF tests each Source/WBC/native (153 actual, no skip/fail/unsupported), including exact cap−1, invalid geometry/strip limits, virtual giant refusal without allocation, and detached input mutation. Independent reference SHA256 `554b67cf2e682adabef973688e30dd9695156a33f0406230dbfe0e5855f97ceb`; raw receipt `0d754f0cd027ed38afe7ca2ebab13323f947909f4ba3087dd6347ceed21dbc99`. Stable v0.11.0 immutable.

## v0.12.0 source qualification
The explicit bounded classic TIFF RGBA8 export above joins all prior v0.11.0 scoped APIs unchanged. Exact official Wang1.0.11 Apple ARM64 CWANG=0, strict ownership493 functions/25 modules zero diagnostics, 36 test files200 each Source/WBC/native (600 actual executions, no skip/failure/unsupported), raw aggregate SHA256 `b8afd5fe182cca049931edf671787fcec548ca4741a3e047a86c14ae6c3b8023`. Same exact source/test closure, manifest/toolchain/lock before/after; independent synthetic full TIFF wire and RGBA, no native file, capture, generalized TIFF, platform, runtime dependency or performance claim. Prior v0.11.0 immutable; separate exact tag-installed consumer required before release record.

## Explicit fixed-Deflate TIFF RGBA8 export (development source)
`Image.EncodeTiffDeflateRgba8(rgba,w,h,little,rowsPerStrip,predictor,maxPixels,maxOutputBytes,maxStrips,maxWork)` explicitly selects TIFF compression8 with one complete fixed-Huffman zlib stream per strip. Predictor1 stores samples unchanged before compression; Predictor2 computes horizontal 8-bit same-channel modulo256 differences with row reset. Reuses the existing sole fixed zlib encoder and original IFD owner/stock Binary authority; raw API keeps exact former twelve-tag wire and preflight, compressed adds sorted Predictor317 (13 tags). Straight unassociated RGBA8, Orientation1, LE/BE, inline single-strip or two LONG arrays, exact short final strip. Between compressed strips only, an odd end is padded by one zero byte outside StripByteCounts; no trailing pad. Geometry≤16384 each, ≤4,194,304 pixels, output cap≤32MiB, ≤4096 strips, caller abstract work≤2b. Before allocation conservative sum of each fixed compressor bound/work plus raw preparation/copy and framing, reserve at least eight bytes per future strip, exact hard output cap; one current strip scratch and compressor at a time, bounded staged output and detached final exact slice after complete. Refusal exposes no partial bytes; no raw fallback, dynamic Huffman, other TIFF profile, ICC/metadata transformation, file/capture, typical ratio or throughput claim.

Independent original `scripts/TiffDeflateEncodeReference.py --ffmpeg <developer-tool>` reuses pinned pure bit-list zlib oracle only (not prior generation side effects) and independent sorted TIFF struct/offset/predictor, standard Python zlib reverse and complete Pillow/FFmpeg synthetic RGBA including hidden alpha-zero RGB. Exact five wire images 246/246/193/190/221 bytes; odd two 13-byte streams offsets194/208, zero at207 excluded from length, final byte extent221. Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict496/25 zero, 5 new +51 prior TIFF+34 PNG/APNG cases each Source/WBC/native (270 actual), then test-only odd witness added with all original5 expressions byte-identical and six affected cases each modes (18 actual, five repeats plus one new). Prior raw/PNG/APNG exact regression retained; no skipped/failed/unsupported. Raw receipts `6a052a784332fc0bb226db122828222830ea3c018d657e9622e51a5891cf29dd`, `03dbcb8c876048048c3ab9df168ebd8f5549a4cb2a7fc9b3a10697c5581264e9`, independent reference `05829092c82d9a225663c2192e7da98a795828a275c4be60fa3ec824ed9d6ce2`. Stable v0.12.0 immutable; external decoder developer-only.

## v0.13.0 source qualification
The explicit fixed-Deflate TIFF RGBA8 export above joins all prior v0.12.0 scoped APIs unchanged. Exact official Wang1.0.11 Apple ARM64 CWANG=0, strict496 functions/25 modules zero diagnostics, 37 test files206 each Source/WBC/native (618 actual executions, no skip/failure/unsupported), raw aggregate SHA256 `b495bdf067eff69c1ca524403ac8817cd56f21907f2cd8c3c564c92b2478dfeb`. Same exact source/test closure, manifest/toolchain/lock before/after; independent five synthetic wire/full RGBA including odd inter-strip pad, no file publication/capture, generalized TIFF, platform, runtime dependency, compression ratio or performance claim. Prior v0.12.0 immutable; separate exact tag-installed consumer required before release record.

## Explicit baseline JPEG 4:2:0 matte export (development source)
`Image.EncodeJpeg420Rgb24(rgba,width,height,quality,matteRgb,maxOutputBytes,maxMcus)` explicitly selects baseline JFIF Y0x22 and Cb/Cr0x11; old `EncodeJpegRgb24` remains 4:4:4 with exact old wire/rejection behavior. Same sole existing integer matte/YCbCr conversion, Annex K quantization/Huffman, Q14 transform, entropy writer and DC predictors. Four row-major luma blocks + one Cb/Cr block each per 16×16 MCU; clamped edge replication, average four clipped code-value chroma samples half-up, then level shift. Fixed 384 sample scratch (+64 transform/64 coeff) vs old192; explicit quality1–100 and opaque caller matte, hidden alpha0 input RGB ignored by matte. New pixel cap≤4,194,304/output≤32MiB, checked dimensions/extent and maxMcus, conservative 2,520B per 6-block MCU plus fixed envelope, detached exact completed bytes or no output. No automatic sampling selection, alpha/ICC, progressive encoder, generalized quality or performance claim.

Independent original direct integer DCT/IDCT and bit-string/standard table wire oracle, exact both 4:4:4 and 4:2:0 wires and Wang decoded RGBA SHA. Tiny code-value RGB error against explicit matte-composited original: 1×1 quality100 617→619B and MAE0.667→0.667; 17×9 quality90 924→820B and MAE5.431→17.649; 19×17 high-color edge quality85 1018→871B and MAE4.684→48.748 (4:4:4→4:2:0). Not a typical compression ratio; tiny flat sample expands and sharp chroma loses detail. Pinned developer-only centered djpeg actual maximum RGB delta≤2 and MAE≤0.108 vs Wang exact decoded samples; FFmpeg alternate reconstruction differs on 4:2:0 odd matte/edge cases max55/115 and MAE9.601/27.064, not pixel equivalence or hidden runtime. Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict499/25 zero, 4 new+38 old JPEG cases each Source/WBC/native (126 actual), no skipped/failed/unsupported. Exact synthetic wire/reference `a9f838b1a2f8b9621766a1f49b034be8281067aeebacc0bbcf12e46f1554e3d2`, raw receipt `5a1f58d613dd1a88d03a206dda0039334447afb5ffd3bf7798748af8daa2da3f`. Stable v0.13.0 immutable.

## v0.14.0 source qualification
The explicit baseline JPEG 4:2:0 matte export above joins all prior v0.13.0 scoped APIs unchanged, old 4:4:4 exact wire retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict499 functions/25 modules zero diagnostics, 38 test files210 each Source/WBC/native (630 actual executions, no skip/failure/unsupported), raw aggregate SHA256 `6e04659556a020828fd219594af0572f36da6d1abe30c720809e5f6a77441a98`. Same exact source/test closure, manifest/toolchain/lock before/after. Exact independent three tiny wire/own decoded SHA profiles both sampling modes; size/error tradeoffs and real developer decoder chroma-policy differences disclosed above. No general JPEG/quality/ratio, physical/device, runtime external dependency or performance claim. Prior v0.13.0 immutable; separate exact tag-installed consumer required before release record.

## Explicit baseline JPEG 4:2:2 matte export (development source)
`Image.EncodeJpeg422Rgb24(rgba,width,height,quality,matteRgb,maxOutputBytes,maxMcus)` explicitly selects baseline JFIF Y0x21 and Cb/Cr0x11, 16×8 MCU two row-major Y blocks + Cb/Cr each. Existing private sampling pair (1,1)/(2,1)/(2,2) shares the sole previous matte/YCbCr conversion, edge replication, Q14 transform, Annex K quant/Huffman, entropy/DC and exact old 4:4:4/4:2:0 API bytes/refusals. Horizontal pair of clipped chroma code values half-up then level shift; fixed 256 sample scratch (+64 transform/64 coeff), ≤4,194,304 pixels/32MiB output/caller maxMcus, conservative 1,680B per four-block MCU plus envelope. Exact detached complete output/no partial refusal, no automatic sampling switch, alpha/ICC, progressive encoder, general quality or performance claim.

Same independent original direct integer DCT/IDCT and bit-string oracle generalized sampling pair; default previous test and reference regenerate byte-identically, explicit `--422` mode verifies tiny exact new wire/own decoded SHA and compares all three. 444/422/420 bytes: 617/617/619 hidden 1×1 q100; 924/851/820 odd 17×9 q90; 1018/943/871 color edge 19×17 q85. Own MAE vs explicit matte-composited RGB: 0.667 all; 5.431/15.771/17.649; 4.684/31.927/48.748, tiny signals only. For 422 centered developer-only djpeg vs Wang max3/2 and MAE0.233/0.226 on two odd cases; alternate FFmpeg reconstruction max60/109 and MAE7.436/30.665, not pixel equality. No typical compression ratio or universal mid-profile quality guarantee. Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict502/25 zero, 4 new+42 old JPEG cases per Source/WBC/native (138 actual), no skip/fail/unsupported. Prior oracle reference `a9f838b1a2f8b9621766a1f49b034be8281067aeebacc0bbcf12e46f1554e3d2`, new `0c2e1423cfd9aa9bb383d3db6aeb27e38724313d31439b21509e0cda37019106`, raw receipt `0b94ee9410100c463e0fefc5948b4d8d5f7bb5613457eb344a1af8174cfa9771`. External tools developer-only; stable0.14 immutable.

## v0.15.0 source qualification
The explicit baseline JPEG 4:2:2 matte export above joins all prior v0.14.0 scoped APIs unchanged, old 4:4:4/4:2:0 exact wire and independent prior oracle byte regeneration retained. Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict502 functions/25 modules zero diagnostics, 39 test files214 each Source/WBC/native (642 actual executions, no skip/failure/unsupported), raw aggregate SHA256 `8d28a57b0aaa6accaa70cf60e2630a1103877e6c381b9c51a6184a3998ef1fd4`. Exact source/test closure, manifest/toolchain/lock unchanged before/after. Three tiny independent new profiles' exact wire/own decoded SHA; size/error comparisons across 444/422/420 and alternate developer decoder chroma policy only. No typical compression ratio, quality, physical/device, runtime external dependency or performance claim. Prior v0.14.0 immutable; separate exact tag-installed consumer required before release record.

### Known-total top-down V4 BMP row chunks (development after v0.15.0)

`Image.PlanBmpRows(w,h,maxPixels,maxOutputBytes)` performs only exact bounded arithmetic: width 1..7680, height 1..4320, pixel cap 1..33,177,600, output cap 1..132,710,522, file extent `122+4*w*h`, row bytes `4*w`, largest returned chunk `max(122,4*w)`. Virtual 3840x2160 and 7680x4320 plans are exactly 33,177,722 and 132,710,522 bytes; maximum row chunks 15,360 and 30,720 bytes. No actual large buffer or file is created.

`Image.NewBmpRowWriter` requires the same limits and returns a private sequential owner. Call `Header()` once for the exact 122-byte DIB108 header with negative height, explicit RGBA masks and sRGB, then `Append(rowIndex,rgba)` with each tight straight RGBA8 row in increasing zero-based order. Each successful call returns independent BGRA bytes (including hidden RGB at alpha zero), row index and exact cumulative extent. A refused order/extent does not advance state; retry the correct row. `Finish()` succeeds exactly once after all declared rows and bytes, returning an empty completion receipt. `Cancel()` retires the owner, including if called after Finish, but cannot revoke, erase or roll back returned bytes. The caller must retain or transactionally publish the full header/rows only after completion; this API is not a file writer, sink, capture or provider. No image-sized output buffer or raw row history is held by the owner.

The existing whole-image BMP RGB24 matte and V4 RGBA32 top-/bottom-down writer and decoder remain capped at 4,194,304 pixels and 16,777,338 file bytes; both writers share exact header/pixel authority. No implicit high-resolution still decoding, physical display/capture, 4K/8K transfer, zero-copy, throughput or FPS claim. Developer-only independent tiny reference uses Pillow and explicitly pinned FFmpeg; no external runtime dependency.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict517 functions/25 modules zero diagnostics; three new row tests plus prior BMP3/Inspect2 each Source/WBC/native (24 executions, zero failed/skipped/unsupported). Exact raw aggregate receipt SHA256 `f6d818c3a2e1b7a60c36d2449b2cd10d3c7a4532f92e8f1cf75273d5d649df50`. Independent struct wire 146B (3x2 mix including hidden alpha) and 126B (1x1 all-transparent), SHA256 `01519d4660718df68f496f3ffe55f4872cd47f10dc3d4e95b0e5a2df3d6d7e26` and `5c77be562f53268e8bbb3ea487a532468cf9790134ba5d7196119a5826242398`. Pillow complete RGBA exact for both; pinned FFmpeg mixed-alpha exact, but its 1x1 all-zero-alpha returns deadbeff rather than normative/Pillow deadbe00. This explicit external alternative is not an equality or general parity claim. Initial developer-only Python parse failure and external comparator failure retained in exact private raw evidence; no product execution occurred in either failed oracle. Final independent oracle SHA256 `9ccaf0169e9b369f5758ddeaec4646313bb4f09c89a52e69ec6d86f9b46c73f6`. Prior immutable v0.15.0 unchanged.

### v0.16.0 bounded source aggregate

Official Wang1.0.11 Apple ARM64 CWANG=0 strict517 functions/25 modules zero diagnostics; 40 test files217/217 each Source/WBC/native (651 actual, no failed/skipped/unsupported), exact raw aggregate receipt SHA256 `2bdd74b4ef3fb46fd2088c2ef473513e05a1de7499c316dec273b087227c6b01`. Since immutable v0.15.0 only explicit known-total V4 BGRA32 sequential row chunks, virtual4K/8K cap arithmetic, no actual large allocation/file/capture/sink/hardware or performance claim. Independent exact tagged consumer is separate release gate.
