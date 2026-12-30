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
