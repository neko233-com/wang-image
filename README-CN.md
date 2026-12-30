# wang-image

[English](README.md) | 简体中文

图像容器与尺寸探测。

## API

- `Inspect` 解析 PNG/JPEG/GIF/BMP 头，返回宽高、位深与 alpha 标记
- 扫描 JPEG SOF 标记
- `FormatOf`/`Width`/`Height` 快捷函数

## 测试

```bash
wang test libraries/wang-image/tests/*.test.wang
wang test --native libraries/wang-image/tests/*.test.wang
```

Canonical Pascal entry `src/Image.wang`, current strict stock0 compiler 19f2689062bb ownership0 and focused VM/native 1/1 each. Prior source pins/receipts historical.
