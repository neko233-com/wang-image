# wang-image

English | [简体中文](README-CN.md)

Image container and dimension probing.

## APIs

- `Inspect` PNG/JPEG/GIF/BMP headers with width, height, bitDepth and alpha flag
- JPEG SOF marker scanning
- `FormatOf`/`Width`/`Height` shortcuts

## Test

```bash
wang test libraries/wang-image/tests/*.test.wang
wang test --native libraries/wang-image/tests/*.test.wang
```

Canonical Pascal entry `src/Image.wang`, current strict stock0 compiler 19f2689062bb ownership0 and focused VM/native 1/1 each. Prior source pins/receipts historical.

Header inspection only: complete PNG IHDR including CRC, legal depth/color/method/nonzero dimensions; bounded JPEG marker segment and SOF component length; GIF87a/GIF89a logical screen; BMP complete supported Windows DIB, signed top-down height, positive width and declared pixel offset. Malformed hex rejects. No complete image decode, JPEG entropy validation, PNG IDAT, GIF frame or BMP pixel validation; alpha flag only intrinsic PNG alpha channels. Tiny current stock0 header tests exercise valid and malformed forms.
