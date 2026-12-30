# wang-image 0.3.0 scoped source qualification

Wang 1.0.11 Apple ARM64, CWANG=0. No attached executable, cross-platform,
unrestricted format, real-time performance, or general production claim.
Exact dependency lock unchanged, SHA256
`94fe4c30a81dac6bc4d8e22e3858f6cc3855a55abf1149d4724d519a9eeb36c3`.

Current version retains prior JPEG baseline 4:4:4 opaque matte encoding,
literal-only lossless VP8L encoding and PNG/JPEG/GIF/BMP header inspection.
Adds exact bounded BMP24/V4 RGBA32 encode/decode, stock PNG RGBA8
noninterlaced encode/decode, TGA truecolor raw/RLE encode/decode,
single-full-canvas GIF87a/89a palette/LZW decode. No GIF animation,
general JPEG/WebP decode, external runtime codec or hidden color inference.
Each codec documents independently verified subset and explicit rejection.

Actual integrated inventory: 7 files, 20 cases in each mode (BMP3, GIF6,
Image header2, JPEG3, PNG2, TGA3, WebP1). Initial aggregate executed
19 passed and one GIF capacity assertion failed in each mode: the capacity
fixture incorrectly compared SHA256 of ASCII hex rather than raw RGBA
bytes. Unchanged product returned the independent exact raw RGBA SHA256
`d1e01e6447cf6f0db7909c543a523363d22db2c06e6526924999546f75a4b534`.
Only expected digest and independent oracle hash semantics corrected;
the exact affected case then passed each VM/WBC/native. Combined exact
source qualification 20/20 each; not represented as a single rerun.
Retained initial aggregate VM/WBC/native stdout SHA256
`e58d936eb6e8d8760d42efb33aaa3c46831ea3b6402378fd95a1e5f870ff5c73`,
`031d700af7ee6b3f6593fd89b6a1d9ec1ab0123258e04c135f5bcb6f81e801f4`,
`d438f10f05a343aa9a69694e74178a9e0fc9b3094be5a2369cb0d2a37d7d93e5`.
Corrected single-case VM/WBC/native stdout SHA256
`1b3612b5728fe12a786eb48a54ea6cd9f51f55c00902e32570868d79fc786e41`,
`8d8091b7fb1918624b3bbd19e8b219598dca220e4091973c44bbf9a0f7cc545f`,
`2ad86ff09559b1a117edae413d2189f6a7eee0a9364475f5e491837bf848ea04`.
Actual GIF fixture independently verified using maintained Python standard
library and optional developer FFmpeg; exact alpha and visible RGB,
transparent hidden RGB explicitly differs between decoders. Previous
BMP, PNG and TGA interop receipts are in the root README. No FFmpeg
runtime or system C toolchain dependency.
