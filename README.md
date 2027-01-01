# wang-image

English | [简体中文](README-CN.md)

Bounded Wang-native image codecs and RGBA8 transforms. Source scope is explicit for each format; external codecs are maintainer-only verification tools.
The current source baseline requires exact Wang 1.1.0 (`v1.1.0`), declared in `wang-toolchain.toml`. ByteCodec is locked to `090522f96fb8807257cd5109c7f921a60283caba`; do not silently update the mutable main selector.

Current scoped qualification ([run 53209637719](https://github.com/neko233-com/wang-image/actions/runs/53209637719)): official Wang 1.1.0 Linux x64, stock `CWANG=0`; genuine public HTTPS acquisition of the exact ByteCodec dependency, frozen offline strict package-root check (40 modules, 842 functions, 116 structs), and a new synthetic 33-byte PNG IHDR metadata/bad-CRC test in Source/WBC/native (3/3). No real pixel decoding, third-party Wang Image installation, compiler-native declaration enforcement, or other-target qualification in this witness. Historic versioned evidence below and existing release tags are unchanged.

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

### Large PNG texture pages

Use the explicit large profile for atlas pages up to 8192 × 8192. It takes
straight, tightly packed RGBA8, preserves RGB under transparent pixels and
uses the bounded row compressor. The atlas profile samples None, Sub and
Up filters, compares matching spans in 16-byte groups and reuses consecutive
identical filtered rows. Duplicate source rows share their zero-delta
blocks across separate bands. For widths of at least 256 pixels, a
writer also reuses a 132,248-byte fixed-code table and 65,536 dictionary
slots. Each scanline starts with an empty match history. The writer
reuses its bit cursor storage and flushes complete 32-bit words from a
64-bit buffer. The corresponding reader checks the logical input extent
before each vector load and handles the tail one byte at a time.
The decoder checks the container and CRCs, verifies independent fixed-code
scanlines and checks the Adler trailer. Other valid layouts use the stock
decoder within the remaining budget.

```wang
const plan=Image.PlanPngLargeCompressedRgba8(w,h,67108864,33554432,16000000000);
if(plan.Ok){
    const image=Image.EncodePngLargeCompressedRgba8(rgba,w,h,plan.Pixels,33554432,plan.WorkBound);
    if(image.Ok){
        // Check every byte without allocating a second atlas on this path.
        const error=Image.VerifyPngLargeRgba8(image.Data,rgba,w,h,plan.Pixels,image.Data.Len(),16000000000);
        AssertEq(error,"");
    }
}
```

Use `Image.DecodePngLargeRgba8(data,maxPixels,maxInputBytes,maxWork)` to
obtain independent decoded pixels. Verification rejects wrong dimensions,
hidden RGB differences and malformed input. Its row path needs only scanline
scratch beyond the encoded data and the expected source image.

Planning allocates no image buffer. The maximum encoded size is 32 MiB
and the work cap is 16 billion abstract units. A noisy image can exceed
the chosen byte cap even with a valid plan. Failure returns no partial
image. An 8192² surface uses 256 MiB before decoder scratch and other
retained pages. Prefer smaller pages for constrained devices. Existing
PNG, APNG and sequential row APIs keep their previous limits.

Use `Image.DecodePngLargeRgba8Into(data,width,height,destination,offset,stride,maxPixels,maxInputBytes,maxWork)`
for a tile on an independent, private staging canvas. Both offset and stride
are in bytes. The stride must fit a complete RGBA8 row, the last row must
fit the buffer, and the canvas is capped at 256 MiB. The row path restores
directly into that rectangle. The ordinary PNG fallback can also allocate
a complete temporary image. Keep the input separate from the canvas.
Publish only on an empty error. On failure discard or fully overwrite the
tile, since a late checksum error may follow provisional writes.

For repeated edits, keep one `Image.NewPngTileReader()` in each worker.
Call `reader.UpdateInto(data,w,h,destination,offset,stride,changes,maxPixels,maxInputBytes,maxWork)`
with a separate `h`-byte mask. Success returns an empty string and sets
each mask byte to 1 if the corresponding RGBA row changed, otherwise 0.
The reader refuses input bytes equal to either output, including identical
copies. Keep all three buffers independent and use only private staging
storage. Repaint after a failed operation before publishing.
For reusable input capacity use `UpdatePrefixInto(data,used,w,h,...)` with
the same remaining arguments. Only the first `used` bytes form the PNG.
Keep the whole backing buffer separate from both outputs. For cold placement
use `DecodePrefixInto(data,used,w,h,destination,offset,stride,maxPixels,maxInputBytes,maxWork)`
without a mask. Both calls support single fixed blocks and the atlas writer's
row streams. With sufficient work budget the latter compact checked IDATs
in one private buffer up to 8 MiB per reader. A failed cold placement may
have written provisional pixels. Discard or fully repaint the staging tile.
Other layouts use the general decoder on the exact extent.

The reader reuses bounded scratch for noninterlaced RGBA8 tiles with a
single IDAT and a single final fixed-Huffman block, up to 262144 pixels and
1200000 input bytes. It checks the frozen PNG, all filters and checksums
before painting. Compressed and filtered scratch grow to at most 1200000
and 1056768 bytes respectively. Other PNG layouts and tight work budgets
use the ordinary bounded update route, which may allocate temporary pixels.

#### Update only changed scanlines

Keep one `Image.PngAtlas` per editable page with a single writer.
The caller owns the full RGBA canvas and marks **every** changed row
including padding. The mask contains one byte per scanline, 0 or 1.

```wang
const page=Image.NewPngAtlasRgba8(w,h,w*h,33554432,16000000000);
const first=page.Encode(rgba);
if(first.Ok){
    const rows=Bytes.New(h);
    rgba[0]=57;
    rows[0]=1;
    const edit=page.Update(rgba,rows);
    if(edit.Ok){AssertEq(edit.EncodedRows+edit.ReusedRows,h);}
}
```

The encoder re-filters marked rows and the next line of each interval.
It checks unchanged neighbours against committed pixels, replaying
at most 128 rows from sparse checkpoints. Other unmarked rows retain their
old pixels even if the caller's canvas differs. Rebuild with `Encode`
when the dirty set is unknown. Each newly compressed row is decoded and
compared, including transparent RGB. Reused rows keep verified DEFLATE
blocks. Pending records cover only replacement rows and the final trailer.
An empty mask returns an independent snapshot without rebuilding the encoder.
Each successful result is a complete detached PNG with a valid global
checksum. File I/O still involves the entire PNG.

`Snapshot()` returns a detached copy of the last good PNG, initially empty.
`EncodedBytes()` reports its length. A rejected patch has empty Data and
leaves the last good image intact. Keep the ordinary large page limits
and allow extra work for verification. The owner retains compressed
blocks and per-row metadata. Each row has separate active and inactive
slots. Only encoded lengths count toward the PNG limit. After an update,
allow up to 2 MiB of active padding, 8 MiB of inactive IDAT storage,
and 2 MiB each for active and staging predictor checkpoints. Allocation
is lazy. Failed updates can reuse staging capacity without publishing
its contents. After the first encode, budget about 1 MiB per page for reusable dictionary
storage, fixed codes, checksum tables and verification rows. Match history
still resets every scanline, including after rejected patches. Allow for
the output, pending changes and caller's canvas separately.

For repeated publication, call `page.UpdateInto(rgba,rows,spare)` with
inactive storage of at most 32 MiB. Do not pass the live page or either
input. The writer conservatively rejects nonempty storage with the same
contents as an input. Check `Ok` first. On success, empty `Data` means the
writer filled the prefix of `spare`. Otherwise use the replacement in
`Data`. A new allocation can reserve up to 256 KiB for later edits within
the page's output limit. Only the first `page.EncodedBytes()` bytes are
the PNG. Never hash or publish the unused suffix. Separate the active and
staging buffers until the consumer accepts the update. `Encode`, `Update`
and `Snapshot` still return exact-length detached bytes.

For a single writer that consumes each status immediately, call
`page.UpdateBorrowed(rgba,rows,spare)` and read `page.Report`. It has the
same output selection, admission and verification rules as `UpdateInto`.
Treat the report as read-only. It is overwritten on the next borrowed
update, including on failure. Save needed counts and the replacement
`Data` reference before the next call. A rejected edit clears the report
dimensions, row counts and data, leaving the committed PNG unchanged.
On pages at least 1,024 pixels wide, short IDAT chunks of at least 1/128
of the RGBA stride can use a 2 KiB slot from the first encode. This lets
a displaced row accept a different band on the next edit. Other growing
slots in short bands can reserve up to 1,536 extra bytes. All active
padding shares the same 2 MiB page budget.

Use one `Image.NewPngAtlasReader()` per live atlas page. Call
`reader.Decode(png,maxPixels,maxInputBytes,maxWork)` with the complete
file and the same limits as `DecodePngLargeRgba8`. The reader can reuse
previously verified independent rows when the entire IDAT chunk and its
predictor inputs still match. It validates the complete stream checksum.
Other layouts use the full decoder. Inspect `DecodedRows()` and
`ReusedRows()` after a successful decode. Failed input leaves the prior
history intact. The reader keeps private compressed rows and pixels in
addition to the detached output. Budget another 256 MiB of cached pixels
for an 8192 square, plus compressed data and pending rows. Release the
reader with the page or use the stateless decoder for one-shot reads.

To reuse caller storage, pass a detached staging buffer to
`reader.DecodeInto(png,maxPixels,maxInputBytes,maxWork,destination)`.
An empty error string means all `4 * width * height` bytes are ready.
The destination must have exactly that length. Keep the displayed frame
separate until the entire candidate passes validation. The reader can
reuse two sets of compressed row buffers and retains up to 16 MiB of
spare pixel rows alongside its verified history. Each compressed set
reserves up to 2 MiB of slack within its admitted PNG byte limit. Each
row uses its exact chunk extent through the CRC. Capacity and old tail
bytes never affect comparison, decoding or the verified history. Other PNG layouts
still use the full decoder and charge for copying into the destination.
Caller changes to either output never become decoder history.

For multiple pages, call `reader.Prepare(png,maxPixels,maxInputBytes,maxWork)`
on each page and check for an empty error. Verify the final commit marker,
then call `reader.CopyInto(destination)` with the exact RGBA extent. This
keeps displayed pixels intact during validation without another staging
frame. The next prepare or decode attempt invalidates the prior copy
authorization. The generic fallback retains a full page while prepared.

When the display keeps the exact, unmodified canvas last published by
this reader, use `reader.CopyChangesInto(destination)` for the next
commit. The reader accumulates pending rows across discarded candidates
and failed prepares. Each successful copy clears the pending rows.
Always use `CopyInto` for new, edited or borrowed canvases, including
ones populated by another reader. The spare pixel rows are shared
across row positions within this reader, up to 16 MiB. A single update
can still require more staging memory if many rows change together.

When reusing an input buffer, call
`reader.PreparePrefix(data,used,maxPixels,maxInputBytes,maxWork)`.
Set `used` to the actual file length. The prefix must contain exactly one
complete PNG and fit the input budget. Buffer capacity may exceed that
budget up to 32 MiB. Bytes beyond `used` are never part of the image.
Independent atlas rows read the prefix directly. The ordinary decoder
copies the prefix when needed and charges for that copy. Check for an
empty error before publishing with `CopyInto`.

For an optional in-memory 4096² round trip, build `tests/PngLargeProbe.wang`
with `CWANG=0 wang build tests/PngLargeProbe.wang -o build/page-check`
and run `CWANG=0 PATH=/nonexistent build/page-check/wang-image`.
The previous 1ad87a7 implementation on Apple ARM64 with Wang 1.1.0 compared all 67,108,864 RGBA bytes.
A separate run at 8192² with a 32 MiB encoded cap checked all 268,435,456
bytes. Peak process RSS was 356.04 MB and 1379.16 MB respectively for these
sparse synthetic fixtures, including the source, codec and comparison.
The optimized 4096² probe with Wang 1.1.0 completed in 1.11 s with
140.56 MB peak RSS and checked every RGBA byte on Apple ARM64. Detailed
images with distinct scanlines may have different compression and timing.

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

### Exact caller-framed V4 BMP row reader (development after v0.16.0)

`Image.NewBmpRowReader(header,declaredTotal,maxPixels,maxInputBytes)` needs a complete 122-byte top-down DIB108 V4 header with exact declared file extent and nonzero payload extent; the signed height, planes, RGBA masks, BI_BITFIELDS, sRGB and zero endpoint/gamma fields are validated through the same earlier BMP header authority. Caller cap and logical geometry match `PlanBmpRows`: width 1..7680, height 1..4320, pixel cap ≤33,177,600, exact `122+4*w*h≤132710522`. No bottom-up, RGB24, other headers, arbitrary fragmentation or whole-file fallback in this reader. Existing complete BMP decode keeps previous behavior, including accepted zero image-size field, original 4M pixel/16,777,338-byte cap and both directions.

After construction, `Read(rowIndex,bgra)` accepts only each exact `4*w` byte row in zero-based increasing order, returns detached straight RGBA8 including hidden RGB at alpha zero plus cumulative consumed count. Wrong order/length does not advance; retry the correct row. `Finish()` succeeds exactly once only for the complete declared count/extent and returns empty completion receipt. `Cancel()` retires the scalar owner even after finish, without revoking earlier detached bytes. No header/raw row history, image-sized allocation, read-ahead, physical file length check, I/O, provider or transaction guarantee. Caller owns chunk framing and must arrange its own publication/rollback. Same symmetric red/blue swap authority serves both old whole V4 read/write and sequential APIs.

Independent developer struct fixture (`scripts/BmpRowReaderReference.py`) reproduces exact previous v0.16 tiny wire SHA256 146B `01519d4660718df68f496f3ffe55f4872cd47f10dc3d4e95b0e5a2df3d6d7e26`, 126B `5c77be562f53268e8bbb3ea487a532468cf9790134ba5d7196119a5826242398`; virtual 4K/8K tests allocate only 122-byte headers, no raw large data. Previous independent Pillow/FFmpeg developer-only external alpha-policy discrepancy retained in prior writer section, not generalized here. Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict532 functions/25 modules zero diagnostics; four new + prior writer3/BMP3/Inspect2 each Source/WBC/native (36 executions, no failed/skipped/unsupported), exact raw receipt SHA256 `d64328a0c4a5e001815e855fdf5c1d9645d3ac0f251541f8bc31811eec0ede22`, independent fixture `2e27c7c867f8e43c93c4ab0dd2b91b9d431a1b95ef4fc9c31c8beb05482fcac5`. No large file/capture/hardware/FPS/throughput or external runtime dependency. Prior v0.16.0 immutable.

### v0.17.0 bounded source aggregate

Official Wang1.0.11 Apple ARM64 CWANG=0 strict532 functions/25 modules zero diagnostics; 41 test files221/221 each Source/WBC/native (663 actual, no failed/skipped/unsupported), exact raw aggregate receipt SHA256 `da2ba12438b46a55cd8fe71feca0f93d2f855159c759c1eacab1a5d16f0585f4`. Since immutable v0.16.0 only explicit caller-framed exact V4 BGRA32 sequential reader, prior whole decode and writer retained. Virtual4K/8K 122-byte headers only, no large allocation/file/provider/capture/sink/hardware or performance claim. Independent exact tagged consumer is separate release gate.

### Explicit grayscale8 TGA texture masks / heightmaps (development after v0.17.0)

`Image.EncodeTgaGray8(gray,w,h,topDown,rightToLeft,rle,maxPixels,maxOutputBytes)` accepts one caller-supplied tight unsigned byte per texel and emits raw type3 or RLE type11, eight bits with zero attribute bits and the existing canonical no-extension TGA2 footer. No implicit RGB-to-gray conversion, color-space transform, palette, 16-bit grayscale, alpha or interleave. Explicit disk direction supports the same four orientations as prior truecolor. `Image.DecodeTga` now admits precisely gray8 type3/11 and returns owned tight top-down RGBA8 equal R/G/B scalar and opaque alpha255. The old RGB24 matte and RGBA32 type2/10 exact code-value, caps and wire remain.

Same bounded header/offset/packet/footer/limits authority: width/height ≤16384 and pixels≤4,194,304, max file cap17,825,900, exact raw encoder bytes44+pixels; conservative RLE bound44+2*pixels checked with exact packet count before allocating output. Encoder deterministically splits per scanline and ≤128 pixels/packet, repeat≥2 and raw stops before next repeat; shared decoder preflights complete declared packet extent across the stream, including formerly admitted crossing semantics, before allocating RGBA. Legacy no-footer input and exact no-extension TGA2 footer only. No arbitrary metadata or full TGA profile.

Independent developer-only tiny reference generates literal raw/RLE packet wire and validates full decoded scalar→RGBA; external pinned FFmpeg and Pillow are development witnesses only. No large allocation, texture upload, hardware or typical throughput/quality claim, no external dependency at runtime.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict534 functions/25 modules zero diagnostics, new gray3+old truecolor3 each Source/WBC/native (18 executions, no failed/skipped/unsupported). Exact raw receipt SHA256 `9cde3594021110933445e4f8796c53351a51ab77d9f1d04dd918314f936a517c`. Independent five synthetic exact wires58/58/59/59/179 bytes; all five complete RGBA exact in pinned developer FFmpeg, four non-RTL complete RGBA exact in Pillow (RTL not tested there). Stress 129x2=258 pixels, packet counts128/1/128/1 across two rows. No typical compression ratio or real texture pipeline performance. Exact independent reference SHA256 `cc845442f01836eb65a772a45a19aeebf7654212fe4b65f7485a9c84022de6b0`. Prior v0.17.0 immutable.

### v0.18.0 bounded source aggregate

Official Wang1.0.11 Apple ARM64 CWANG=0 strict534 functions/25 modules zero diagnostics; 42 test files224/224 each Source/WBC/native (672 actual, no failed/skipped/unsupported), exact raw aggregate receipt SHA256 `bf89818e5a1d56d34d25c0789b8cb08982e16c0587a8d3531dfd75a4662ada1e`. Since immutable v0.17.0 only explicit caller gray8 TGA type3/11 raw/RLE export and strict additive gray8 decode. Prior truecolor bytes and caps retained; no implicit luminance, alpha16, palette or hardware/large texture/throughput claim. Independent exact tagged consumer is separate release gate.

### Explicit opaque RGB24 indexed TGA textures (development after v0.18.0)

`Image.EncodeTgaIndexed8(indices,paletteRgb,w,h,topDown,rightToLeft,rle,maxPixels,maxOutputBytes)` accepts one tight caller index byte per texel, caller RGB24 palette exactly 1..256 entries, origin0. Each index must be in range, including repeat runs; no implicit quantization, duplicate-color canonicalization, palette alpha, other map origins/entry depths, 16-bit indices or interleave. Raw type1/RLE type9, map type1 and 24-bit BGR table on wire, depth8 attribute0; same four directions and exact no-extension TGA2 footer. Palette entry identity is retained even when two RGB triples equal. `DecodeTga` now admits precisely this cohort and returns detached contiguous top-down RGBA8, alpha255.

Same scalar packet/offset/header/footer authority as gray8 and earlier truecolor. Checked ≤4,194,304 pixels, width/height≤16384, exact raw44+3*entries+pixels bytes and conservative RLE44+3*entries+2*pixels with exact packet preflight before output allocation. Complete index validation before any encode output or decode RGBA allocation, exact file/packet/palette/footer bounds, deterministic output packets per row≤128; shared decoder total-stream packet extent semantics unchanged. Existing full file cap17,825,900 and prior truecolor2/10 and gray3/11 bytes and limits unchanged. Caller data detached on output; no texture asset upload or provider, implicit color mapping or general TGA claim.

Independent developer-only tiny struct/palette/packet reference plus Pillow and explicitly pinned FFmpeg; no external runtime dependency or large actual allocation.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict536 functions/25 modules zero diagnostics; indexed3+prior gray3/truecolor3 each Source/WBC/native (27 executions, no failed/skipped/unsupported). Exact receipt SHA256 `16222dbb30b9666933f596d19c5e4248a6467dd2c83fa26f10f76c52551cf702`. Independent six tiny exact wire70/70/71/71/947/48 bytes, pinned developer FFmpeg complete RGBA all six, Pillow five non-RTL complete RGBA exact (RTL not attempted). Duplicate RGB retains index identity, 256 map/index255 and one-entry map exact; 129×2=258 pixel stress has packets128/1/128/1. Exact independent reference SHA256 `199bdec733c0c51d1a813f4bfe13326b4b383490dc84cd6f0ecf9290ac62dbfd`. Prior immutable v0.18.0 unchanged; no typical compression/performance.

### v0.19.0 bounded source aggregate

Official Wang1.0.11 Apple ARM64 CWANG=0 strict536 functions/25 modules zero diagnostics; 43 test files227/227 each Source/WBC/native (681 actual, no failed/skipped/unsupported), exact raw aggregate receipt SHA256 `91b6fa4e1d33c0865b2030f4f84d5011a1d68acb6b379279534969df4b41fef0`. Since immutable v0.18.0 only explicit opaque caller RGB24 indexed8 TGA type1/9 raw/RLE export and strict additive indexed decode, prior truecolor/gray bytes and caps retained; no implicit quantization/palette alpha/general TGA or texture upload/hardware/performance claim. Independent exact tagged consumer is separate release gate.

### TIFF6 compression5 LZW strict strips (development after v0.19.0)

`Image.DecodeTiffLzw(data,maxPixels,maxInputBytes,maxStrips,maxStripWork,maxTotalWork)` admits the existing classic single-IFD ordered nonoverlapping 8-bit chunky gray/RGB/unassociated RGBA geometry only, compression5, Predictor1 or row-reset horizontal same-channel modulo256 Predictor2. Same previously validated tags, orientation metadata unrotated, extent and row conversion. Limits ≤4,194,304 pixels/32MiB input/4096 strips, per-strip caller work≤500m and conservative aggregate≤2b. All directory/range/strip metadata and work reservation preflight before final RGBA allocation; one decoded strip (≤16MiB) and optional bounded row scratch, no retained strip history. No partial result on malformed later strip. Prior raw/PackBits/Deflate and predictor limits unchanged.

Canonical TIFF6 [Sections 13–14](https://www.itu.int/itudoc/itu-t/com16/tiff-fx/docs/tiff6.pdf): separate contiguous MSB-first strip code reader, clear256 then 9-bit codes, EOI257 and exact output/byte extent/zero final pad, early width grows after decoder entries510/1022/2046, exhausted table requires Clear or EOI before further data. No legacy LSB/reverse-bit variant, missing EOI, arbitrary trailing bytes, LZW encoder, tiles, associated alpha or general TIFF. Shared sole private bounded dictionary mechanics with original GIF decode: prefix/suffix/stack, KwKwK and descending-chain checks, code/output/chain work and explicit early/late policy. GIF retains original subblock LSB bit cursor, full-table freeze, palette/interlace/frame output, error/work semantics and old writer unchanged. No duplicated dictionary decoder or runtime external tool.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict550 functions/26 modules zero diagnostics; six LZW cases plus unchanged GIF20/TIFF57 each Source/WBC/native (249 actual, no failed/skipped/unsupported), exact receipt SHA256 `4bf04ce09e143a876cb320a6c29a52b082d5c239f9fca652f92269f9ed4e8183`. Independent developer four complete RGBA fixtures164/240/5859/9386 bytes, Pillow and pinned FFmpeg all exact; hand KwKwK work12, hidden alpha BE predictor2 short final strip, literal early9–12 reset, own synthetic Pillow/libtiff4.7.2 RGB predictor2 original9374B (one encoded strip repacked in strict IFD, original/strip SHA retained; widths9–12 and two clears). Maximum actual raw 6,789 sample bytes, no large file, hardware, compression ratio/performance or comprehensive TIFF claim. Nine malformed strip/code/extent controls and exact work limit, prior GIF/TIFF tests unchanged. Independent reference SHA256 `f0bf5c0ffa35f790d3ccf6af4dc23f542be43647f8dbd1d1a1d8b743b0089ef3`. Prior v0.19.0 immutable.

## v0.20.0 source qualification

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict550/26 zero diagnostics; 44 test files, 233 each Source/WBC/native (699 actual), no failures, skips or unsupported; exact aggregate SHA256 `69d37de163e3f727af616c68bd671469cdb2a6c851ff9238eeeaafe5bf89816e`. Only the bounded TIFF6 LZW compression5 decode profile above is added; prior GIF late-width and TIFF wire/profile regressions remain exact. No LZW TIFF encoder, general TIFF, runtime external codec, hardware or performance claim. Independent exact tagged consumer remains a separate release gate. Prior v0.19.0 immutable.

### Explicit compressed still VP8L (development after v0.20.0)

`Image.EncodeWebpCompressedRgba8(rgba,w,h,maxPixels,maxOutputBytes,maxWork)` is a separate lossless still RGBA8 encoder. Original literal-only still and animated VP8L APIs and wire bytes remain unchanged. One complete fixed green canonical tree (232 depth8, 48 depth9, including all24 lengths), existing RGB/A literal trees, complete distance tree (24 depth5,16 depth6), no image transforms/cache/adaptive trees. Deterministic one last position per 65536-entry hash table, verified full RGBA including hidden RGB, greedy matches of at least3 and at most4096 pixels, distance≤32768, direct standard VP8L distance code120+distance. No fallback, quantization, lossy/animation compression, or general encoder claim. Shared header/bit writer and one exact scalar prefix formula with existing decoder.

Exact two-pass bit extent calculation then one padded RIFF allocation, shared finite header; no retained tokens, one bounded 262144-byte table per pass, no whole-image scratch besides output, caller immutable borrowed input during call. Dimensions≤16384, pixels≤4,194,304, output≤32MiB and work cap≤2b, conservative required `300000 + 384*pixels` abstract units before any hash/output scan, no wall-time/RSS claim. Worst1298+33*pixels entropy bits; cap exact pre-output allocation. Hidden RGBA remains exact, no typical compression guarantee.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict562/27 zero diagnostics; new6+old43 WebP cases each Source/WBC/native (147 actual), no failure/skip/unsupported, receipt SHA256 `e90b07392be00a9ed2ed99cfd9b97ee5eb13c37bb927edafb7609d24474b33b8`. Independent developer Python canonical bit-list+Pillow/libwebp and pinned FFmpeg four tiny complete RGBA including hidden, exact wire: compressed vs literal 1×1 hidden192/182B, 8×6 repeated with deliberate collisions216/370B, 65×65 flat198/17078B with4096+128 overlap, 17×9 synthetic LCG802/790B (all literals and expansion). Maximum actual raw16,900 bytes; independent reference SHA256 `f79469920f164ef969162ef015c64c8be77a977eb90626ee779a6d74b07b7add`. No general compression ratio, performance, hardware or external runtime claim. Prior v0.20.0 immutable.

## v0.21.0 source qualification

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict562/27 zero diagnostics;45 test files,239 each Source/WBC/native (717 actual), no fail/skip/unsupported, exact aggregate SHA256 `0535dd1c742bf543608aaa38c37b1edb2849ad14924021e7a28fd8a164830c6c`. Separate explicit fixed-tree greedy lossless still VP8L as above, original literal/animation bytes retained. Four tiny measured compressed/literal sizes 192/182,216/370,198/17078,802/790 bytes; expansion in two fixtures, no typical ratio/quality/FPS claim. Independent exact tagged consumer separate gate. Prior v0.20.0 immutable.

### Opt-in compressed full-canvas lossless WebP animation (development after v0.21.0)

`Image.NewWebpCompressedAnimationWriter(w,h,frames,loop,backgroundRgba,maxPixels,maxOutputBytes,maxWork)` uses the existing explicit fixed-tree greedy still VP8L encoder independently per frame and shared sole animation mux. Same full-canvas SOURCE/no dispose, x/y zero, straight exact RGBA including hidden RGB, durations 0..16777215ms, loop0..65535, ANIM BGRA metadata, VP8X alpha OR of actual frame alpha (independent of background). Same container/nested VP8L identity checks, ANMF size=still+4, frame bytes=still+12, zero odd inner payload pad excluded from VP8L length but included in ANMF nested extent. Existing literal still/animation exact bytes and work behavior preserved; no transforms/cache/partial/OVER/lossy/fallback.

Caller cap≤32MiB, 1..256 frames and≤4M pixels, bounded preallocated output then detached used Slice only on complete Finish (patch RIFF actual extent). One compressed still scratch and fixed hash per pass, no all-frame raw history; optimistic minimum still192 plus12 frame overhead reserved for each future frame, exact output cap and future minimum work before encoder. Fixed still work `300000+384*pixels`, counter charges `fixedWork+2*actualStill+12`, reserve `2*callerOutputCap+44` for initialization/header/final detach. Abstract conservative units, not timing/RSS. Content/cap/work refusal retryable before frame or work advance; no partial output publication or sink claim.

Actual Wang1.0.11 Mac ARM64 CWANG=0 strict569/27 zero diagnostics; new4+old49 WebP test cases each Source/WBC/native (159 actual, no fail/skip/unsupported), receipt `374101a23d3d1ca652d5206d1ec3fd082ed65f6bdf8e630cfeb652cb1a8b5a2c`. Independent tiny Python prior pinned canonical still oracles + ANMF wire, 8×6 three frames compressed874B vs literal1190B, nested payload175/195/361 (all odd zero pad, padded still196/216/382), exact complete RGBA incl hidden and durations100/0/16777215 in developer Pillow/libwebp1.6.0; webpmux extracted sole inner chunks exact and pinned FFmpeg complete RGBA exact. Output/work one below exact refuses current frame before effect; accepted smaller retry yields688B; opaque1×1 248B, max raw per frame192 bytes. Reference SHA256 `1356cea16a7dc4387ecf79fc46ef29286986fc935839dda43b6b6c44c7899b9f`. No typical ratio/quality/performance or hardware/external runtime claim. Prior v0.21.0 immutable.

## v0.22.0 source qualification

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict569/27 zero diagnostics; 46 test files243 each Source/WBC/native (729 actual), no fail/skip/unsupported, exact aggregate `67f2f381006a810dfe23f08d0bbe5539bc56796082376e2509e09572ca242e54`. Only explicit compressed full-canvas SOURCE/no-dispose lossless VP8L animation above, old literal writer exact. Independent tiny animation874 vs1190 literal bytes, complete hidden RGBA and exact timing; no typical ratio, quality, playback/FPS or hardware claim. Separate independent exact tagged consumer required; prior v0.21.0 immutable.

### Explicit Exif-only centered baseline JPEG decode (development after v0.22.0)

`Image.DecodeJpegExifBaseline(data,maxPixels,maxInputBytes,maxMcus)` is a separate opt-in baseline camera-style JPEG entry: exactly one bounded Exif APP1 before SOS, no JFIF APP0, three components IDs1/2/3, centered YCbCr422/420 only, same existing one-scan SOF0 8-bit tables, bounded MCU/plane/entropy and DRI/RST, same fixed-point Compose. New IFD0 position tag531 absent defaults centered or exactly unique SHORT count1 value1; co-sited2, reserved, malformed and duplicate refuse. [CIPA Exif specification](https://www.cipa.jp/std/documents/e/DC-X008-Translation-2019-E.pdf#page=40) defines centered default. Same bounded orientation metadata1..8/absent0, raw unrotated dimensions/pixels; other IFD0 entries/offsets ignored never dereferenced, not a full Exif validator/metadata workflow. Existing JFIF and progressive entry behavior/errors/bytes unchanged (old mode continues to ignore tag531). No generic markerless, grayscale/444, progressive in this entry, Adobe/ICC/CMYK, arbitrary marker or automatic orientation/color profile. Existing ≤4M pixels/32MiB input/65536 MCUs and plane caps retained; no external runtime.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict572/27 zero; new6+old46 JPEG tests each Source/WBC/native (156 actual, no fail/skip/unsupported), exact receipt `d7a87ee821a51caedae95b952023fa371f22b4a0070de453472a2fcbd6e0bd48`. Five independently built own tiny fixtures Exif228/222/210/716/744B; three prior pinned analytic outcomes exact, two genuine cjpeg baseline422/420 with restart1B, identical compressed tails and exact same JFIF-vs-Exif raw RGBA in Wang each mode; independent djpeg/FFmpeg also same JFIF-vs-Exif raw. LE/BE, absent orientation/default positioning and malformed/co-sited/duplicate/type/count/unrelated marker/unsupported sampling negatives; no automatic rotation. Actual separate strict/source probe with exact golden analytic pixels, genuine RGB MAE/max against djpeg 0.08497/2 and0.11249/2; against FFmpeg 0.76471/4 and1.76367/10; analytic djpeg exact, FFmpeg MAE1.96078/max27 on these tiny chroma-boundary witnesses. Differences are fixture-specific decoder results, not blanket quality or pixel parity. Maximum actual17×19, synthesized—not user camera—data. Independent reference `634a919fd1d51a945d92bbb1de248553a5183a7cc697d10f6feb816633b7a6a5`, probe source `180f8195a1b5a3ec35fab4d5c56a1f43ba21b3b196116ac121871b216ba11d7e`, metric raw `a641a82189808c94d98aa66254840bdb4116e0a424479d698721f0508acfcd6d`. Prior v0.22.0 immutable; no physical camera, quality, performance/general JPEG or external runtime claim.

## v0.23.0 source qualification

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict572/27 zero diagnostics; 47 test files249 each Source/WBC/native (747 actual), no fail/skip/unsupported, aggregate `2bb462ab2adfbe48684ee3864777f1deb57cfe2994941f0e25a685f18b07c199`. Only explicit Exif-only centered baseline422/420 above, raw orientation unchanged and old JFIF/progressive profile exact. Own five tiny analytic/genuine DRI fixtures same JFIF-vs-Exif pixels, independent real decoder fixture metrics separately documented, no general parity/quality/camera/performance. Independent exact immutable tagged consumer separate; prior v0.22.0 immutable.

## Explicit TIFF6 raw/Deflate tiles (development source)

`Image.DecodeTiffRawTiles(data,maxPixels,maxInputBytes,maxTiles)` (compression1, Predictor1) and `Image.DecodeTiffDeflateTiles(data,maxPixels,maxInputBytes,maxTiles,maxTileWork,maxTotalWork)` (compression8, Predictor1/2) share the existing single classic IFD, sorted unique supported metadata/range validation, stock Zlib and row colour/predictor path. Chunky 8-bit black/white-is-zero gray, RGB or explicitly unassociated RGBA only. Tile width/length are multiples16 (16..16384), offsets LONG, byte counts SHORT/LONG, ascending nonoverlapping spans with no metadata overlap. Strip tags mixed with tiles are refused. Logical tile order left-to-right then top-to-bottom, exact full padded sample extent even for right/bottom edge tiles, cropped to visible pixels in stored orientation. Horizontal predictor resets at every padded row; orientation returned separately, no implicit transform. Visible pixels ≤4,194,304, full pixels per tile ≤4,194,304, total padded pixels ≤8,388,608, ≤4096 tiles and ≤32MiB input, conservative per/aggregate Deflate work ≤500m/2e9 before output allocation. Decode faults discard private pixels; detached RGBA preserves hidden RGB. No sparse/planar/palette/pyramid/multi-IFD/BigTIFF/general TIFF, JPEG/LZW/PackBits tiles, encoder or large/physical/throughput claim. Legacy strip APIs and error/extent behavior unchanged.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict576 functions/27 modules zero, five new plus 63 prior TIFF tests each Source/WBC/native (204 actual executions), no failure/skip/unsupported. Receipt SHA256 `a68d5894e589ba76d454fc1c5bf9cc717980412b05097457fcb54f132bd47b34`. Independent tiny Python struct/zlib and exact padded sample/predictor reference: four wire sizes 414/3260/605/1058 bytes (raw gray5×3, raw RGB17×19, Deflate RGBA17×19 Predictor2 and Deflate RGB17×19 Predictor1). Full visible RGBA equals independent expected and Pillow/libtiff for all four including hidden transparent RGB. Pinned developer FFmpeg returned expected byte lengths and exit0, but **none of the four pixel outputs matched**; raw and Deflate RGB gave the same FFmpeg digest. No FFmpeg parity claim or reason for its difference inferred. Reference SHA256 `156c30d6f70c150a1ff2c6caf94ef2c2aafb378ab8317d073b755bed86c89ab6`. Exact work and cap refusal, malformed mixed metadata/order/overlap/truncated compressed stream and short full-padded tile, old strip refusal and detached outputs checked. No runtime external tools, existing v0.23.0 immutable.

## WangImage v0.24.0 source qualification

Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict576/27 zero diagnostics; 48 files,254 each Source/WBC/native (762 actual), no failure/skip/unsupported. Aggregate receipt SHA256 `b3937edd182f871413c5ffd86c31054053cedfcaae165e5499440c37f62c59eb`. Adds only explicit classic TIFF6 raw/Deflate full-padded tiles (crop visible, existing strip decoder unchanged) with tiny independent pixel evidence above: Wang/Pillow/libtiff exact, pinned FFmpeg output differs. No general TIFF, physical, large data, performance, or external runtime claim. Separately installed exact immutable tag must pass before source-only stable release. Prior v0.23.0 immutable.

## Explicit modern Radiance RGBE texture import (development source)

`Image.DecodeRadianceRgbe(data,maxPixels,maxInputBytes)` admits only modern component-plane RLE Radiance RGBE, magic #?RADIANCE or #?RGBE, exact one FORMAT=32-bit_rle_rgbe, printable LF header ≤16KiB including resolution, ≤128 attribute lines of at most1024 bytes, comment-only ancillary, explicit -Y height +X width. Width8..16384, height1..16384, ≤4,194,304 pixels and 32MiB input. Exactly four separate modern RLE component planes per row, checked literal1..128/repeat1..127, exact width, extent and no trailing bytes. Preflight all packets before allocating the detached interleaved R,G,B,E bytes. Explicit reject alternate orientation, legacy/flat/old repeat, XYZE, exposure/colour correction/primaries/unknown attributes; no automatic orientation/photometric/gamut/display transform, alpha or GPU/device claim.

`Image.RadianceRgbeToRgbF32Le(rgbe,width,height,maxPixels,maxOutputBytes)` is separate explicit conversion of tight caller RGBE bytes into detached interleaved RGB float32 little-endian, ≤4,194,304 pixels and ≤50,331,648 output bytes checked before allocate. Radiance midpoint convention: E0 black, otherwise (M+0.5) × 2^(E−136). Exact integer IEEE binary32 construction, subnormal included, all admitted positive values exactly representable; largest finite unbiased exponent126, no overflow/rounding or implicit tone map, gamut/exposure transform or alpha. Reference: [Radiance Picture File Format](https://radsite.lbl.gov/radiance/refer/Notes/picture_format.html).

Official Wang1.0.11 Apple ARM64 CWANG=0 strict589 functions/28 modules zero; new4+prior5 Image/transform cases each Source/WBC/native (27 actual), zero failures/skips/unsupported. Receipt `2bef2eb8272fabaa07e10f98f6fee87874c15bef80021cf29a345c2826bb7d19`. Two tiny independent original Python packet and math.ldexp/struct witnesses, 155B 8×3 and 247B 128×1, complete exact RGBE and midpoint float words including E0 with nonzero mantissas, subnormal, high exponent and literal128/run127 boundaries. Pinned developer FFmpeg decoded both with exact independent **lower-edge** M×2^(E−136) for E>0, not midpoint, and E0 black. No numerical parity claim across conventions. Reference SHA256 `59b57f36bc37f3ebf1a8efb6aaaa0323194c07c3021726a8185d3e9dbea12c82`. No runtime external tools, physical texture upload, renderer/HDR display/lighting, large or performance claim. Prior v0.24.0 immutable.

## WangImage v0.25.0 source qualification

Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict589/28 zero diagnostics;49 files258 each Source/WBC/native (774 actual), no failure/skip/unsupported. Aggregate receipt SHA256 `c60967553840a1e60804a9cb440c00cb4bc668deeb9090ea8a252f16cc2eccdc`. Adds only explicit modern Radiance RGBE import and separately selected exact Radiance midpoint RGB binary32 LE conversion, tiny independent two original wire witnesses with lower-edge FFmpeg difference disclosed. No implicit color/exposure, legacy/general HDR, GPU/renderer/physical/large/performance or external runtime claim. Separately installed exact immutable tag must pass before source-only stable release. Prior v0.24.0 immutable.

## Explicit bounded QOI1.0 lossless RGB/RGBA interchange (development source)

`Image.DecodeQoiRgba8(data,maxPixels,maxInputBytes)` and `Image.EncodeQoiRgba8(rgba,width,height,channels,space,maxPixels,maxOutputBytes)` implement the [QOI 1.0 specification](https://qoiformat.org/qoi-specification.pdf) with explicit narrow admission. Tight detached straight RGBA8 pixels including hidden transparent RGB, descriptive channels3/4 and colorspace0/1 (no gamut/transfer/alpha conversion); channels3 requires actual opaque samples in both directions. Width/height1..16384, ≤4,194,304 pixels and 32MiB input/output, exact14-byte header and 8-byte end marker. All six opcodes, modulo256 differential arithmetic, zero-initialized 64-entry cache and opaque-black previous, run1..62. Decoder rejects repeated adjacent same index, invalid channels/opacity/extent/trailing and pixel count; complete preflight before allocation. Encoder deterministic RUN→INDEX→DIFF→LUMA→RGB/RGBA with shared hash/cache, two-pass exact byte plan≤22+5*pixels before final allocation, no fallback. Like the [reference encoder](https://github.com/phoboslab/qoi/blob/master/qoi.h), encoder does not warm the cache on RUN; decoder records every seen pixel, including initial opaque-black run. No general malformed compatibility, implicit quantization, runtime external dependency or performance/large/physical claim.

Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict609 functions/29 modules zero, new5+prior5 Image/transform tests each Source/WBC/native (30 actual), zero failure/skip/unsupported. Receipt SHA256 `f44fd850d3e62a8dc00b475ba71fc0f92e5a6cdf9715901cda84ef57c47b3f40`. Independent original tuple encoder/decoder plus handcrafted packets: full six opcodes/wrap/collision/initial RUN62+1 and hidden RGB; exact tiny 57B/564 raw RGBA and36B/276 raw RGBA (not representative ratios), manual39B and explicit initial-run cache25B. Pinned developer Pillow13 and FFmpeg complete RGBA exact for corrected encoder and manual39B. Separate normative initial RUN→zero-table INDEX→index53 witness is exact in Wang, independent tuple and FFmpeg: third pixel opaque black; Pillow13 leaves third alpha0 (its RUN branch skips cache update), exact expected mismatch recorded rather than waived. Initial developer oracle failed before any compiler/test and raw preserved; only encoder RUN cache policy corrected, decoder unchanged and witness added. Reference SHA256 `3cee1a54dadf983d3eb4d3119a507c10c70b25e7aee764ef4571423f7645874d`. Prior v0.25.0 immutable.

## WangImage v0.26.0 source qualification

Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict609/29 zero diagnostics;50 files263 each Source/WBC/native (789 actual), no failure/skip/unsupported. Aggregate receipt SHA256 `d25ea0ce93ec2533fc1e7f5b319b7289b696c966e35b1bfb74befd09b4796824`. Adds explicit bounded QOI1.0 lossless RGB/RGBA interchange with exact descriptor/extent, six opcodes, two-pass deterministic encoder and hidden RGB. Tiny corrected encoder and manual RGBA exact independent Pillow/FFmpeg, normative decoder run-cache witness exact Wang/FFmpeg and documented Pillow discrepancy. No broad parity, implicit gamut/alpha conversion, throughput/large/physical/external runtime claim. Separate exact tagged install before stable source-only release. Prior v0.25.0 immutable.

## Explicit multi-resolution ICO selected entry import (development source)

`Image.InspectIcoEntry(data,index,maxEntries,maxInputBytes)` validates classic ICONDIR type1, 1..64 entries, explicit zero-based directory index, width/height byte0 denotes256, full checked pairwise disjoint positive payload spans outside directory (physical order may differ), input≤32MiB. Returns count/index/dimensions/planes/bits/colors/range and only a signature-based Encoding (0 unknown,1 PNG,2 DIB40), not whole icon payload validation. Unknown unselected payload formats remain opaque directory metadata. No automatic best-size selection, cursor type2, icon-resource or OS loading.

`Image.DecodeIcoEntryRgba8(data,index,maxEntries,maxInputBytes,maxPixels,maxPngWork)` supports selected directory32bpp/colors0, ≤65536 pixels, PNG planes0/1 or DIB planes1. Embedded PNG uses sole existing intrinsic noninterlaced RGBA8 stock decoder and exact directory dimensions (selected detached compressed slice, no separate AND plane). DIB40 BI_RGB32 only, positive width and doubled stored height exactly matching directory, unassociated BGRA bottom-up DWORD XOR then MSB-first DWORD-padded 1bpp AND, exact full extents; biSizeImage zero or exact XOR bytes. Shared original BMP BGRA swap; prior BMP/PNG APIs/bytes unchanged. Nonzero stored alpha anywhere makes stored alpha authoritative including hidden RGB; exact AND plane still required but is not applied to these RGBA samples. All-zero stored alpha uses legacy mask 0 opaque /1 transparent; masked nonblack XOR refused because destination-dependent inversion cannot be represented by RGBA. No indexed/bitfields/top-down DIB/other PNG profiles/transforms/OS icon operation. Microsoft format discussion [directory](https://devblogs.microsoft.com/oldnewthing/20101018-00/?p=12513), [color XOR/AND](https://devblogs.microsoft.com/oldnewthing/20101019-00/?p=12503), [stored alpha](https://devblogs.microsoft.com/oldnewthing/20101021-00/?p=12483), [PNG](https://devblogs.microsoft.com/oldnewthing/20101022-00/?p=12473).

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict617 functions/30 modules zero, new5+prior26 BMP/PNG/Image each Source/WBC/native (93 actual), zero failure/skip/unsupported. Receipt `76007c54d4d33f361b2f23e4ce7e45755c3626d0dd72adbb73b0ad413c78386c`. Independent original struct/zlib/CRC 354B three-frame mixed directory in physical order2,0,1; PNG3×2, stored alpha DIB5×2 including conflicting AND bits and hidden bytes, legacy9×2 with AND crossing byte boundary. Selected full RGBA exact independent and Pillow13 for first two; legacy exact independent binary mask in Wang and Pillow13 instead returns all-zero alpha (documented decoder-specific difference). Separate 859B 256×1 PNG width sentinel full RGBA exact Pillow, unknown metadata-only sentinel, malformed/inversion/extent/directory/geometry/work/cap and detached controls. Reference SHA256 `fad8b98312620cbdcab278a3b05401413eebd0cea18007e2db942e1331f868b8`. No physical desktop icon, generic compatibility/codec/performance/large claim or runtime external tool. Prior v0.26.0 immutable.

## WangImage v0.27.0 source qualification

Exact official Wang1.0.11 Apple ARM64 CWANG=0 strict617/30 zero diagnostics;51 files268 each Source/WBC/native (804 actual), no failure/skip/unsupported. Aggregate receipt SHA256 `9fadf743b9084189ccbf27fc88bc1c9b1927734c5128e30b0b01fee700c289f4`. Adds only explicit selected ICONDIR type1 PNG/DIB32 entry import and exact directory ranges, existing BMP/PNG unchanged. Tiny independent hidden RGBA PNG/stored-alpha DIB equals Pillow13; separate legacy binary AND allzero-alpha exact independent/Wang, Pillow allzero alpha discrepancy. No broad parity, auto-selection, OS/provider, general/large/physical/performance/external runtime. Independent exact tagged consumer before stable source-only release. Prior v0.26.0 immutable.

## Stored merged Photoshop PSD v1 composite (development)

Explicit `Image.DecodePsdCompositeRgba8(data,maxPixels,maxInputBytes)` returns detached top-down RGBA8 with alpha255, stored composite width/height, descriptive Channels and Compression. Only PSD version1, reserved six zero, 8-bit RGB with exactly three channels or Gray with exactly one; no ambiguous merged alpha/auxiliary channels, PSB, CMYK, ZIP or layer compositing. Color mode section empty; resource and layer/mask sections skipped by checked BE32 outer extents only (their contents, metadata, layer consistency, and stored composite freshness are not validated). Compression0 exact planar raw extent or compression1 exact BE16 channel-major row count table; every row has positive declared byte extent and complete PackBits row consumption (literal/repeat/no-op), all checked before final output allocation. Sole existing TIFF PackBits packet grammar extracted unchanged except internal module export; old TIFF decode paths and refusal strings preserved. 1..16384 dimensions, maxPixels≤4,194,304 and input cap≤32MiB. No layer editing/composite recalculation/ICC/gamut conversion/file/device/large/performance claim.

Independent [Adobe PSD file format](https://www.adobe.com/devnet-apps/photoshop/fileformatashtml/) and original tiny struct/PackBits developer oracle `scripts/PsdCompositeReference.py`. Six tiny 80/92/48/53/179/50B PSD wires, all full RGBA Wang and Pillow13 exact (RGB/gray raw/RLE, literal128/repeat128 boundary, legal -128 no-op); pinned developer FFmpeg first five exact, no-op sixth explicitly refused exit69 “Invalid rle char.” No blanket decoder parity; no external runtime dependency. Exact malformed header/section/table/row/extent/cap and detached-result controls.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict622/32 zero, new8 + prior70 TIFF/Image cases each Source/WBC/native (234 actual, zero failed/skipped/unsupported). Receipt `4fee816dec993fbaf5c8c73bf25e6f72138b7a76f9580d1bec14d52333bdf854`, independent reference `a5cb09d0dacd422de01b39114430abaeee5a71a56c70e55215b6563d96d4f361`. Prior v0.27 immutable.

## WangImage v0.28.0 exact source qualification

Official Wang1.0.11 Apple ARM64 CWANG=0 strict622/32 zero diagnostics; 52 files276 each Source/WBC/native (828 actual, no failure/skip/unsupported), exact88 source/test closure and unchanged lock/toolchain. Aggregate `41fe1d6342cd05d9b5ea44fd4272fdcf601a9d2ffddc739ee86df37466cb0442`. Only explicit PSD1 stored merged RGB8 three-plane/Gray8 one-plane raw/PackBits import, alpha255 and opaque metadata extents; old sole TIFF PackBits grammar and regressions exact. Six tiny Pillow13 full RGBA exact, pinned developer FFmpeg first5 exact and legal -128 no-op refusal reported separately. No broad decoder parity/layer compositing/ICC/physical/large/performance/external runtime. Independent exact tagged consumer separate, prior v0.27 immutable.

## Static reusable RGBA8 composite canvas (development)

`Image.NewRgba8CompositeCanvas(w,h,initial,solid,zeroPolicy,colorSpace,maxPixels,maxPaintPixels,maxStamps)` creates a detached bounded top-down straight RGBA8 CPU owner. Explicit solid=true requires exactly one RGBA texel, solid=false requires the entire exact RGBA8 base. `Stamp(raw,w,h,x,y,blend)` admits exact caller overlay, signed placement clipped against canvas using checked 64-bit geometry, SOURCE=0 or OVER=1, and returns Ok/X/Y/Width/Height/Touched of the actual intersection; a fully offscreen successful stamp has all-zero rect/touch, but consumes one stamp count. `StampCount` and `PaintedPixels` report accepted counts. Each clipped pixel submitted to the sole existing FrameCanvas.PaintPixel counts, even if alpha makes it a visual no-op; exact remaining paint and stamp allowance checked before mutation. Per-image maxPixels≤4,194,304, dimensions1..16384, cumulative stamp pixels 0..2,000,000,000 and maxStamps1..65536. No retained overlay, no whole-canvas copy per stamp. `Snapshot(maxBytes)` separately caps detached copy ≤16MiB on demand, no state mutation; construction/snapshot are not charged as stamps. `Close` rejects further stamp/snapshot; prior detached snapshots remain independent. Explicit hidden alpha zeroPolicy0 retains destination hidden RGB for zero source alpha, 1 canonicalizes both-alpha-zero OVER; SOURCE copies exact hidden RGB. ColorSpace0 code-value,1 existing deterministic sRGB-linear via sole ImageColor transfer. Static-only and animation owner modes reject cross-operations; old APNG/WebP disposal/Apply rules exact.

Original independent Python Fraction [Porter-Duff source-over](https://www.w3.org/TR/compositing-1/) and Decimal sRGB reference `scripts/CompositeCanvasReference.py`; all256 Q16 table entries independently exact (`fdb7af3c01815a2118db8e50aac3c2304205ccc3f381f8976c588642c1aa60b6`). Five tiny staged pixel cases include repeated code-value pixel 05b565c0→02df74e0, explicit linear06d66dc0→03ef78e0, both zero-alpha policies, exact SOURCE hidden, clipped/all-offscreen int32 extrema, refusal retry/caps/close/detached input/result. No GPU render, atlas packing, performance, zero-copy, file or color management claim. Official Wang1.0.11 Mac ARM64 CWANG=0 strict630/32 zero, new7 public +1 internal mode isolation +78 prior APNG/WebP/Image/Transform each Source/WBC/native (258 actual); receipt `08b07c6e489ea48574ef4792547228ab8f95688b6f4243f56613f7bdf9a56bbf`, independent reference `c6f69966243983e65200aa5e024b4a5d10f2b7770c884ede7d02378fa946216b`. Prior v0.28 immutable.

## WangImage v0.29.0 exact source qualification

Official Wang1.0.11 Apple ARM64 CWANG=0 strict630/32 zero diagnostics; 54 files284 each Source/WBC/native (852 actual, no failures/skips/unsupported), exact90 source/test closure and unchanged lock/toolchain. Aggregate `5f099e4d3f07b4a58c38c7f84f0ceb1c90cbb7d38e7b1e90edc085925e4101de`. Only explicit reusable static clipped RGBA8 composite CPU canvas with cumulative touched/stamp caps, sole existing FrameCanvas.PaintPixel/ImageColor and separate static/animation mode; old animation disposal/Apply unchanged. Tiny Fraction/Decimal exact per-stamp code-value/linear and hidden alpha policy, all256 sRGB Q16 entries exact, detached on-demand snapshots and refusal retry. No atlas packing/GPU/performance/large/physical/zero-copy. Independent exact tagged consumer separate, prior v0.28 immutable.

## Bounded OpenEXR v2 scanline exact channel words (development)

`Image.DecodeOpenExrChannelBits(data,maxPixels,maxInputBytes,maxOutputBytes,maxChunks,maxChunkWork,maxTotalWork)` returns detached top-down RGB or RGBA interleaved little-endian original sample words, dimensions, Channels, SampleType (1 HALF16, 2 FLOAT32), Compression (0 raw,2 ZIPS,3 ZIP). No conversion, interpretation or normalization of IEEE754 values or stored alpha association. Explicit v2 flags0 single part increasing-Y, B/G/R or A/B/G/R single-letter canonical channel list, one uniform sample type and x/y sampling1, checked required attributes with identical zero-origin data/display windows and unit aspect/default screen. Unique bounded printable names≤31, max64 attributes and 64KiB header; optional other attributes checked/skipped as opaque extents, part/tiles/chunkCount/deep-layout attributes refused. No metadata/gamut/alpha transform or general file validation.

Exact ordered contiguous uint64 offsets (bounded high word0), one scanline for raw/ZIPS or16 for ZIP and short final block; complete scalar row/index/chunk/EOF and output/work cap preflight. Equal-sized ZIPS/ZIP payload is explicitly stored raw by format, smaller uses sole stock bounded `Zlib.decode_window` exact output then inverse byte predictor modulo256 and even/odd direct interleave, no hidden fallback; no duplicate inflater. 1..16384 each, ≤4M pixels/32MiB input/64MiB output and ≤16384 caller chunk cap. Abstract work charge includes input bytes plus per-chunk 2×raw+stored, with additional raw+maxChunkWork on compressed chunks; maxChunkWork≤500M/maxTotalWork≤2B, not time/performance. No multipart/deep/tile/mixed sample types/subsampling/PIZ/DWA/provider/GPU/large-image claim.

References: [OpenEXR file layout](https://openexr.com/en/latest/OpenEXRFileLayout.html), [technical introduction](https://openexr.com/en/latest/TechnicalIntroduction.html), [published ZIP byte transform](https://github.com/AcademySoftwareFoundation/openexr/blob/main/src/lib/OpenEXRCore/internal_zip.c). Original independent struct/zlib developer oracle `scripts/OpenExrReference.py`: five tiny 419/427/386/421/363B exact stored bits, includes HALF signed zero/subnormal/inf/NaN words without float conversion, ZIP full16 rows 23B vs288 raw and short stored18B, ZIPS two compressed32/26B vs512 raw each. Pinned developer FFmpeg finite FLOAT raw/ZIPS float planar exact. Initial HALF explicit float output differed; separate exact [finite HALF diagnostic](scripts/OpenExrHalfDiagnostic.json) `9a7abd1eaf1706d9bee6f7e46f440f0875ccf9a791afaa767d1d071e4ff7f453` independently parsed prior raw/ZIP wire/chunk coverage and all stored words, manual IEEE754 half-to-float bit widening equals Python struct. FFmpeg native gbrpf16le complete36/306B matches expected half GBR plane words exactly for both, while explicitly requesting gbrpf32le differs14/18 and105/153 samples (e.g. −0.25→0,4→1,0.5→0.49988556); exact original conversion SHA reproduced. This is a conversion-path difference in the pinned developer tool; no general cause or parity claim, and product does not convert. Special nonfinite raw bits deliberately no external numeric comparison. Diagnostic only two earlier finite files, no Wang/aggregate repeat. Developer reproduction: use original reference generator into a fresh scratch containing `reference.json` and `integration/tests/OpenExr.test.wang`; `scripts/OpenExrHalfDiagnostic.py --ffmpeg ABSOLUTE_PATH --root SCRATCH --out NEW_DIR` verifies the exact inputs before its native/float observation. No external dependency in runtime.

Actual official Wang1.0.11 Mac ARM64 CWANG=0 strict638/33 zero, new7+prior Image2 each Source/WBC/native (27 actual); 29 malformed controls and caps/refusal/retry/detachment. Receipt `01098203af702908e4578ec8b4b9acc4fadbba228bd224e4c4a4551ab8e0e9de`, independent original reference `c7262de89a301e16018e9f3c20134128aa5d5c2d27da676315c64a934d498a78`. Prior v0.29 immutable.

## WangImage v0.30.0 exact source qualification

Official Wang1.0.11 Apple ARM64 CWANG=0 strict638/33 zero diagnostics; 55 files291 each Source/WBC/native (873 actual, no failures/skips/unsupported), exact92 source/test closure and unchanged toolchain/lock. Aggregate `0dee6696fc8fced79a93a65df8ab6ee4b94514cde8756f9cd000ae428408b995`. Only explicit OpenEXR v2 single-part increasing-Y scanline raw/ZIPS/ZIP, uniform HALF/FLOAT RGB(A) exact channel bits, bounded attributes/offsets/chunks/work with sole stock Zlib. Five tiny independent exact bit wires; external pinned native HALF36/306B exact, finite FLOAT two exact, separate explicitly converted HALF float discrepancy14/18 and105/153 samples, no general cause or product conversion. No generalized EXR/colour/alpha/GPU/large/physical/performance or runtime external tool. Independent exact tagged consumer separate; prior v0.29 immutable.

## Bounded compressed DDS mip import (development)

`Image.InspectDds(data,index,maxInputBytes,maxMipLevels)` returns exact basic and selected mip metadata with empty Data; `Image.ReadDdsMip(data,index,maxInputBytes,maxMipLevels,maxOutputBytes)` returns the same metadata and detached original selected compressed block bytes. Index is zero-based; no automatic mip selection or retained input. The whole file and every level extent are validated first, even when selecting an earlier level. Width/Height and MipWidth/MipHeight, MipLevels, MipIndex, exact byte Offset/Length, FourCc, DxgiFormat, AlphaMode, BlockBytes are returned. FourCc is the actual little-endian numeric header value. Legacy DXT1/DXT3/DXT5 retain exact FourCc, DxgiFormat=0 and AlphaMode=-1 (not declared); DX10 retains typed DXGI codes 71/72 (BC1 UNORM/sRGB), 74/75 (BC2), 77/78 (BC3), 80/81 (BC4 UNORM/SNORM), 83/84 (BC5 UNORM/SNORM), 98/99 (BC7 UNORM/sRGB), exact alpha mode 0..4. No interpretation or conversion of blocks, transfer or alpha data.

Strict canonical little-endian 124+32 header sizes, reserved fields zero, explicit compressed linear-size flags and exact top extent, one 2D layer/face and no depth; one level count 0 or1 without mip flags, or 2..14 with canonical complex/mipmap flags. No typeless formats, undocumented FourCC, DXT2/4, arrays/cubes/volume, pitch/uncompressed/BC6H or trailing bytes. Each level has ceil(w/4)*ceil(h/4)*8 or16 bytes and dimensions floor-halved down to1; partial mip chains allowed, no repeated 1×1. Dimensions1..8192, caller input cap≤64MiB (header included), caller mip cap≤14 and selected output cap≤64MiB; actual complete file must fit. No large buffer test, GPU upload, block content validation, BC decode/re-encode or performance claim. No duplicate engine codecs. [Microsoft DDS programming guide](https://learn.microsoft.com/windows/win32/direct3ddds/dx-graphics-dds-pguide), [DX10 header](https://learn.microsoft.com/windows/win32/direct3ddds/dds-header-dxt10), [DXGI formats](https://learn.microsoft.com/windows/win32/api/dxgiformat/ne-dxgiformat-dxgi_format).

Independent original tiny struct oracle `scripts/DdsReference.py`: 15 containers, all exact selected block bytes, odd BC1 7×5→3×2→1×1 176B chain (offsets128/160/168 and lengths32/8/8), BC2/3 144B and BC7 164B. Pillow13 exact complete synthetic RGBA for four true BC1/2/3/7 fixtures; pinned developer FFmpeg first three exact, explicitly refuses BC7 DXGI98 (exit69, zero bytes). Other typed formats are opaque storage witnesses, not decoded pixels. 51 malformed controls incl virtual8192² header-only refusal (no fake payload), caps/refusal/retry and detached selected bytes. Actual official Wang1.0.11 Apple ARM64 CWANG=0 strict647/34 zero, 17 new+old Image2 each Source/WBC/native (57 actual), receipt `556af8650ce16b1b59b1491fcff2bc37bc691529bc9847b7122b4560dffcdd0b`, independent reference `a86aabbbdfc1f22112c90f9054397a4f0b9cec5d9b9d95568fea304ec4ff4d8c`. Developer tools not runtime dependencies. Prior v0.30 immutable.

## WangImage v0.31.0 exact source qualification

Official Wang1.0.11 Apple ARM64 CWANG=0 strict647/34 zero diagnostics; 56 files308 each Source/WBC/native (924 actual, no failure/skip/unsupported), exact94 source/test closure and unchanged toolchain/lock. Aggregate `6aa3a66b844987f22e0ebf67eea32485d4923d6371b08aafcbd8577e784c3509`. Explicit compressed DDS canonical single2D selected mip import, preserved legacy DXT1/3/5 or typed DX10 BC1/2/3/4/5/7 metadata and original blocks; full header/mip/extent preflight before detached selected bytes. Fifteen tiny exact container witnesses,51 negatives, Pillow13 four genuine previews exact, developer FFmpeg first3 exact and BC7 DXGI98 refusal. No BC content validation/decode, conversion, GPU, physical, large or performance claim, no external runtime. Independent exact tagged consumer separate; prior0.30 immutable.

## Bounded KTX1 selected mip import (development)

`Image.InspectKtx1(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes)` returns exact selected mip metadata with empty Data; `Image.ReadKtx1Mip(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes,maxOutputBytes)` returns the same metadata and detached original stored bytes. Zero-based explicit index; complete file and every mip extent checked before selected copy, no retained input. Width/Height, MipLevels/MipIndex/MipWidth/MipHeight, Offset/Length, GlType/GlTypeSize/GlFormat/GlInternalFormat/GlBaseInternalFormat, BlockBytes (0=raw), LittleEndian and Orientation retain exact admitted metadata. KTX 1.0 container uses KTX 1.1 identifier. Both header/imageSize byte orders accepted; all admitted typeSize1 data remains byte-identical.

Explicit 2D, one face, no array, depth, cube or generated mip count0. Compressed glType/glFormat=0 and glTypeSize1, exact base RGB or RGBA enum: BC1 RGB/RGBA and BC2/3, BC7 UNORM, ETC2 RGB8/RGB8 punchthrough and RGBA8 EAC, ASTC4×4 and exact corresponding sRGB enum variants. Uncompressed raw GL_UNSIGNED_BYTE/GL_RGBA with RGBA8 or SRGB8_ALPHA8 only, tight RGBA bytes incl hidden RGB and no alpha/colour conversion. Shared exact DDS scalar ceil-block/floor-halved geometry; previous DDS behavior regression-tested. 1..8192 dimensions, input incl header≤64MiB, selected output≤64MiB, 1..14 declared mips, no repeated terminal 1×1, exact per-level imageSize and EOF. All admitted layouts naturally four-byte aligned. Metadata caller cap≤64KiB, max64 unique bounded printable ASCII keys (1..63), zero value padding; opaque vendor values skipped by extent, reserved KTX/ktx keys refused except unique exact orientation S=r,T=d or S=r,T=u (optional terminal NUL). Orientation absent represented empty string, never flip. No KTX2/Basis/supercompression/transcode/GPU/block content validation or runtime external dependency. [Khronos KTX1 spec](https://registry.khronos.org/KTX/specs/1.0/ktxspec.v1.html), [S3TC](https://registry.khronos.org/webgl/extensions/WEBGL_compressed_texture_s3tc/), [sRGB S3TC](https://registry.khronos.org/webgl/extensions/WEBGL_compressed_texture_s3tc_srgb/), [ETC2](https://registry.khronos.org/webgl/extensions/WEBGL_compressed_texture_etc/), [ASTC](https://registry.khronos.org/webgl/extensions/WEBGL_compressed_texture_astc/), [BPTC](https://registry.khronos.org/webgl/extensions/EXT_texture_compression_bptc/).

Original independent Python struct oracle `scripts/KtxOneReference.py`: 20 tiny LE/BE direct containers (18 compressed opaque bytes +2 raw RGBA including alpha0 hidden colour), 40 malformed controls including virtual header only; odd 7×5→3×2→1×1 chain 152B with offsets96/132/144 and lengths32/8/8. Exact payloads, header/mip metadata, refusal/cap/detach. Independent fixture follows existing engine's non-NUL orientation value with key-and-value count22 (normative reader must accept) and standard optional NUL count23. Actual current public engine writer source c20a8831799ddf68ac43ce943484fc02fc2a92e8 / TexturePack blob3147a8cf31dfa7f0c932b83c05408554f32aefa6 was independently acquired with all12 exact source files; official Linux strict refused four lowercase aliases E_MODULE_ALIAS_CASE before any writer execution. Original refusal `4693d04e15eb69579266a2d70925407f5f8a4bb3b2e58c6bd662a085b5130ad1` and diagnostics `798bc4f5f27862b9232ad5dfbbf3fb647e23815c114f33d24dc1b0338d504865` retained. Five planned real writer cases explicitly held; no current engine writer output qualification or block decoding claim.

Actual official Wang1.0.11 Linux x64 stock musl CWANG=0 strict656/36 zero, independent new22+old DDS17/Image2 each Source/WBC/native (123 actual), exact affected receipt `c58eea42b3b23df4f8553d69ebf2dc59d4a57ebf517dbd216e9a3e76e1c48fc5`, independent reference `548c4ce390f4154ef149d00322260d286af4bab2a4dc6fe6ada7f326d35b7099`, combined Linux evidence `4e132cd406eb964d64d1ac2918b6a5ad953c07b32aa1784172ef7f6d06290b88`. No Mac/new all-platform/physical/large/performance claim; prior v0.31 immutable.

## WangImage v0.32.0 exact source qualification

Official Wang1.0.11 Linux x64 stock musl CWANG=0 strict656/36 zero diagnostics; 57 files330 each Source/WBC/native (990 actual, no failure/skip/unsupported), exact97 source/test closure and unchanged toolchain/lock. Aggregate `68049e7c82cf692aa54cb2a1648f23993caaa167aad31be32358d6b88f7fca9b`, Linux wrapper `bc96a42a6c93e5f99a6767963b65766680f7dbab29182fe0bb0730298b4c8800`. Explicit KTX1 bounded single2D selected compressed or raw RGBA8 mip with exact original bytes and typed metadata, LE/BE headers, optional NUL orientation unchanged/no flip. Twenty tiny independent containers and 40 negative controls; original exact current engine writer strict alias refusal retained, five writer cases held and not executed. No block decode/validation, transcode/KTX2/Basis/GPU/device/large/performance/all-platform claim or external runtime. Independent exact tagged consumer separate; prior v0.31 immutable.

## Bounded direct KTX2 selected mip import (development)

`Image.InspectKtx2(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes)` returns exact selected metadata with empty Data; `Image.ReadKtx2Mip(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes,maxOutputBytes)` additionally returns detached original selected bytes. Explicit zero-based level, one 2D layer/face, no depth or supercompression. Supported typed Vulkan format codes 37/43 (raw RGBA8 UNORM/sRGB), 131–138 (BC1 RGB/RGBA and BC2/3), 145/146 (BC7), 147–152 (ETC2 RGB/punchthrough/RGBA EAC), 157/158 (ASTC4×4), exact UNORM/sRGB pairs. TypeSize1, no implicit orientation/color/alpha conversion. BlockBytes0=raw, otherwise8/16; exact selected Width/Height, level extent and VkFormat.

Strict little-endian KTX2 80B header and 24B index entries with checked bounded unsigned64 offset/size fields (high words zero), complete canonical basic DFD version2 immediately after index. Exact BT709 primaries, linear/sRGB transfer and straight flags, dimensions/bytesPlane/sample descriptors/channel qualifiers/offsets/bounds for each typed format; noncanonical otherwise valid alternatives explicitly outside this profile. Optional KVD immediately after DFD, bounded≤64KiB and64 lexicographically ascending unique printable ASCII keys≤63, exact zero padding, vendor values opaque; reserved KTX/ktx keys refused except exact NUL-terminated KTXorientation `rd`/`ru`, absent empty, no flip. No KTXwriter or other reserved metadata admitted. No SGD or arbitrary gaps; exact smallest-first physical level storage, alignment4/8/16 and zero padding, largest-first level index and exact equal compressed/uncompressed length when supercompression is NONE; complete EOF preflight before selected copy. 1..8192 dimensions, ≤64MiB input/output, mip1..14 and no repeated terminal 1×1; same DDS/KTX1 scalar floor-halves/ceil4×4 authority unchanged. No Basis/supercompression/decode/transcode/engine/GPU/device/glTF completeness or runtime external dependency. References: [Khronos KTX2 spec](https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html), [Khronos DFD utility numeric mapping](https://github.com/KhronosGroup/dfdutils/tree/732cb782b496f0288f27e21ad2fe6cf42da817a1).

Original independent Python struct numeric DFD oracle `scripts/KtxTwoReference.py`, 20 tiny explicit formats (18 opaque block-storage witnesses and two raw incl hidden RGB), exact selected bytes and59 negative controls incl virtual header only. Odd BC1 7×5→3×2→1×1 actual248B with logical offsets216/208/200 and lengths32/8/8. Raw RGBA8 3×2→1×1 288B, offsets264/260 and lengths24/4. Independent numeric oracle, not actual dfdutils binary/third-party decoder or engine writer output. Official Wang1.0.11 stock musl Linux x64 CWANG=0 strict665/37 zero, new22 + old KTX1 22/DDS17/Image2 each Source/WBC/native (189 actual), exact99 source/test closure. Receipt `b017ec62b9aa2a383951504030a5117eb81a6f69b8d6f31ee76008ae3070c7b0`, reference `7097964c1ebda575d40280f8fd6e4559892e20de6a69601d1e9b15185fe2fb52`. Prior v0.32 immutable. No physical/large/performance/general claim.

## WangImage v0.33.0 exact affected qualification (source-release candidate)

Official Wang1.0.11 Linux x64 stock musl CWANG=0 strict665/37 zero diagnostics; 4 affected files63 each Source/WBC/native (189 actual, no failures/skips/unsupported), exact99 source/test closure and unchanged dependency lock/toolchain. Affected receipt `b017ec62b9aa2a383951504030a5117eb81a6f69b8d6f31ee76008ae3070c7b0`. Explicit canonical direct KTX2 typed 2D selected mip only: numeric basic DFD, exact sorted bounded metadata/orientation no flip, whole index/ordered physical mip alignment/extent before selected raw RGBA8 or original opaque 4×4 compressed blocks. Twenty tiny independent numeric fixtures and59 refusal controls; no actual engine writer, external dfdutils binary/block decoder, Basis/supercompression/transcode, GPU/device/physical/large/performance/general coverage claim. Old KTX1/DDS/Image affected regression cases unchanged and passed. Prior v0.32 separate full Linux x64 57 files330 each (990 actual), 96 of its97 source/test files unchanged, one Image facade changed and two new source/test files; nonaffected54 files289 tests exact unchanged inventory only, not rerun or represented as new aggregate. Current inventory58 files352 tests is not an all-pass count. Independent exact tag-installed marker separate; prior immutable v0.32 retained.

## Explicit flat Radiance RGBE texture import (development source)

`Image.DecodeRadianceRgbeFlat(data,maxPixels,maxInputBytes)` admits only a complete finite flat, uncompressed, interleaved RGBE raster. It shares the existing strict printable-LF header authority (magic/FORMAT/comment-only attributes, exact `-Y height +X width`, 16 KiB header, bounded lines). Explicit flat width 1..16384, height 1..16384, ≤4,194,304 pixels/32 MiB input, exactly width×height×4 bytes with no trailing data. Before allocating, reject any old `1,1,1,n` repeat marker and, for widths ≥8, any row-start modern RLE prefix `2,2,<128,...` even when the encoded width differs. No automatic modern/old-repeat fallback; the original `DecodeRadianceRgbe` remains modern RLE only, width ≥8 and the same header/error behavior. Success returns detached original RGBE bytes, including hidden mantissas at E=0; no tone map, exposure, orientation/color transform, generic HDR, GPU/device or external runtime claim. The existing explicit midpoint Float32 conversion is unchanged. Primary reference: [Radiance format notes](https://floyd.lbl.gov/radiance/refer/filefmts.pdf), [ra_rgbe flat format](https://www.radiance-online.org/learning/documentation/manual-pages/pdfs/ra_rgbe.pdf).

Actual scoped qualification: official Wang 1.1.0 Mac ARM64 compiler SHA256 `c91f029a0c06ccb59a06b695a1cb67923c8db8f04a6536876f4df45727f9c72c`, CWANG=0, empty PATH, one worker. Public Image.wang strict ownership 799 functions/40 modules/112 structs, zero diagnostics. Four new tiny original synthetic tests plus only three directly affected existing modern cases (Mixed, PacketBoundary, StrictRefusals) each Source/WBC/native 7/7, 21 actual passed, no failed/skipped/unsupported; all successful stderr empty. Exact 39-file 422,140-byte local closure with temporary path to pinned ByteCodec e5fda831, owned scratch cleaned. Exact binary payload detachment, width 1/7/8, old and ambiguous markers/extent/header/cap refusal and midpoint numeric witness. No unrelated old suite, installed-consumer, Kiri, other-platform, physical or measured performance claim; existing release refs and manifest/lock/toolchain unchanged.

## Repeated still PNGs

Use one `Image.NewPngCompressor()` per worker for repeated still images. Its
`Encode(rgba, width, height, maxPixels, maxOutputBytes, maxWork)` follows
`Image.EncodePngCompressedRgba8` exactly. Each successful PNG is independent
of later calls. The worker retains a 256 KiB dictionary and the largest
filtered and compressed buffers requested. A smaller limit still applies
on the next call. Avoid concurrent use of the same worker.
