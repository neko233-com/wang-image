# wang-image

[English](README.md) | 简体中文

图像容器与尺寸探测，以及有限预算的不透明 JPEG 编码。
本包要求 Wang 1.0.11（`v1.0.11`），见 `wang-toolchain.toml`。

## API

- `Inspect` 解析 PNG/JPEG/GIF/BMP 头，返回宽高、位深与 alpha 标记
- 扫描 JPEG SOF 标记
- `FormatOf`/`Width`/`Height` 快捷函数

## 测试

```bash
CWANG=0 wang check . --ownership
CWANG=0 wang test . --strict -j 1
CWANG=0 wang test . --native --strict -j 1
```

规范入口：`src/Image.wang`。旧编译器与旧源码验收记录仅作历史资料。

## JPEG RGB24 编码

`Image.EncodeJpegRgb24(rgba, width, height, quality, matteRgb, maxOutputBytes, maxMcus)`
接收连续自顶向下的直通 RGBA8，明确指定 RGB 底色，返回 `JpegEncoded.Ok/Error/Data`。
分配前检查尺寸、帧字节长度、质量 1–100、MCU 工作量及输出上限。
生成 baseline JFIF 4:4:4、整数 Q14 DCT、标准量化/Huffman 表，尾块复制边界像素；
透明像素合成到指定底色，JPEG 不保留透明度。失败返回空数据，不写文件。
不是流式编码器，不解码 JPEG，不支持渐进式、EXIF、ICC，也不提前宣称性能或压缩率。
实际官方 Wang 1.0.11 Apple ARM64 CWANG=0 严格所有权检查通过（4 模块、90 函数），
Source、Native 各 5/5 个包测试通过。5 个独立小图 JPEG 流的 Source/Native 输出逐字节一致，
独立结构/Huffman 检查与 FFmpeg RGB 解码全部通过，10 个破损结构拒绝通过；质量100用例单通道
最大误差3，平均误差不超过0.67。此处未运行 ffprobe，元数据由独立结构检查验证。
不宣称 WBC、其他平台、大图吞吐/压缩率或全生产场景通过；FFmpeg/ffprobe 仅是维护者测试工具。

## 无损 WebP（仅字面量 VP8L）

`Image.EncodeWebpLosslessRgba8(rgba,width,height,maxPixels,maxOutputBytes)`
接受自顶向下、连续的直通 RGBA8，宽高各 1..16384，显式像素/工作量及输出预算。
返回 Ok/Error/Data/Width/Height/HasAlpha，保留 alpha=0 时的隐藏 RGB。
生成真实 RIFF/WEBP VP8L，固定输出大小 178 + 4×像素数。不含变换、色彩缓存、
LZ 回溯、动画或有损模式，不宣称高压缩率或性能。非法尺寸、长度或预算先拒绝，
Data 为空。运行时纯 Wang，无外部编解码器或文件读写；FFmpeg 仅作为维护者独立验证。
见 [验证记录](docs/WebpVerification.md)。
