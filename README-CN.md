# wang-image

[English](README.md) | 简体中文

有界 Wang 原生图像编解码与 RGBA8 变换；各格式支持范围明确，外部编解码器仅维护者验证使用。
当前源码要求 Wang 1.1.0（`v1.1.0`），见 `wang-toolchain.toml`。ByteCodec 锁定至 `090522f96fb8807257cd5109c7f921a60283caba`，请勿静默更新可变的 main 分支选择器。

当前限定验收（[运行 53209637719](https://github.com/neko233-com/wang-image/actions/runs/53209637719)）：官方 Wang 1.1.0 Linux x64，`CWANG=0`；通过真实公开 HTTPS 安装精确锁定的 ByteCodec 依赖，禁用 Git 传输后完成离线包根严格检查（40 模块、842 函数、116 结构体），并在 Source/WBC/native 三种模式通过一项 33 字节合成 PNG IHDR 元数据与错误 CRC 用例（3/3）。本次未验真实像素解码、第三方安装 Wang Image、编译器原生版本声明强制或其他平台；下文历史版本证据与原发布标签保持不变。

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

## BMP RGB24 / 显式 V4 RGBA32 编解码

`Image.DecodeBmp(data,maxPixels)` 返回独立拥有、连续自顶向下 RGBA8；失败 Data 为空。
`EncodeBmpRgb24` 需显式 RGB 底色（整数编码值合成），生成 DIB40 BI_RGB；
`EncodeBmpRgba32` 生成 DIB108 V4 BI_BITFIELDS、标准 RGBA 掩码和 sRGB，
完整保留透明度及 alpha=0 的隐藏 RGB。支持显式正/负高度、四字节行对齐。
宽高1..16384，最多4,194,304像素，严格检查文件长度、偏移、行跨度、掩码、
元数据及输出预算后才分配。拒绝索引色、RLE、ICC 和含义不明确的 BI_RGB32。
官方 Wang 1.0.11 Apple ARM64 CWANG=0 实际严格检查无诊断；旧头部2项 + BMP3项，
VM/WBC/Native 各5/5。4个7×5合成样本两种方向的完整字节与独立 Python 参考一致，
FFmpeg 实际解码出完全相同 RGBA；FFmpeg 仅维护者可选测试工具，绝非运行时依赖。
不宣称其他平台或吞吐率证据。

## PNG RGBA8（复用标准库）

`Image.EncodePngRgba8` 直接调用 Wang Png 的 stored 编码；
`Image.DecodePngRgba8` 直接复用 PngCompressed 的有界 zlib/DEFLATE、
PNG 块 CRC 和全部五种扫描行滤波。范围仅非隔行、本身为 RGBA8 的 PNG；
返回独立拥有的连续自顶向下 RGBA8 或编码数据，保留 alpha=0 的隐藏 RGB。
最大4,194,304像素、输入/输出各32MiB、解码工作量上限2,000,000,000。
不重复实现编解码器；不宣称索引色、灰度、RGB、隔行或 APNG 支持。
官方 Wang 1.0.11 Apple ARM64 CWANG=0 三个图严格检查无诊断，
PNG 两项在 VM/WBC/Native 各2/2。213字节 stored 和151字节独立压缩
7×5样本，经独立 zlib/CRC/滤波和维护者 FFmpeg 实际解码 RGBA 完全一致；
FFmpeg 绝非运行时依赖。不宣称其他平台或吞吐率。

## TGA 真彩色 raw/RLE

显式 `Image.DecodeTga`、`Image.EncodeTgaRgb24` 和
`Image.EncodeTgaRgba32` 支持类型2原始及类型10 RLE、24位显式底色
和32位恰好8个透明属性位。四种行/列方向均转换为连续自顶向下、
独立拥有的 RGBA8；保留 alpha=0 的隐藏 RGB。确定性 RLE 每包最多128像素、
不跨行；解码先检查完整包/尺寸后分配。拒绝含义不明的 alpha、索引色、
图像ID、非零原点、交错、扩展及开发者元数据。最多4,194,304像素、
17,825,900输入/输出字节，不根据无魔数图像猜测格式。
官方 Wang 1.0.11 Apple ARM64 CWANG=0 包/测试/样本严格检查无诊断；
TGA 三项在 VM/WBC/Native 各3/3。四个7×5样本覆盖全部方向、raw/RLE、
底色及透明度，独立 Python 与维护者 FFmpeg 实际解码 RGBA 完全一致。
无运行时外部依赖；不宣称其他平台或吞吐率。

## GIF87a/89a 单图调色板/LZW 解码

`Image.DecodeGif(data,maxPixels,maxInputBytes,maxWork)` 返回独立拥有、
连续自顶向下 RGBA8，以及尺寸、透明标识、隔行标识和 DelayCs。仅接受
完整画布单图、全局/局部调色板、可选透明索引、四遍隔行及有界注释。
LZW 直接读取子块，检查清除/结束码、最大12位字典、前缀链、重置和完整像素
及字节长度。拒绝局部画布、用户交互、非0/1处置方式、应用/纯文本/未知扩展、
额外压缩字节、多图动画和尾随元数据；绝不将拒绝的动画当首帧成功。
最多4,194,304像素、16MiB输入、100,000,000 LZW工作单位及有界输入预检。
透明像素保留原始调色板 RGB。官方 Wang 1.0.11 Apple ARM64 CWANG=0
包/测试/样本严格检查无诊断；GIF六项在三种模式全部通过。独立7×5两种样本和
65×65字典满/重置样本与参考像素一致。维护者 FFmpeg 实际解码透明度、可见RGB
全一致；透明 GIF 的隐藏RGB处理不同，Wang保留原始调色板RGB。无外部运行时
依赖、不宣称动画或其他平台支持。

## Baseline JPEG 解码（v0.3.0 后初始无重启检查点）

`Image.DecodeJpeg(data,maxPixels,maxInputBytes,maxMcus)` 返回独立拥有、自顶向下、不透明 RGBA8。支持有界 Baseline 8位灰度及 JFIF YCbCr 4:4:4、4:2:2、4:2:0 单交错扫描，校验 DQT/DHT、熵字节填充、完整 EOI，中心双线性色度重建。该初始阶段拒绝非 JFIF 彩色、渐进、重启标记、多扫描、EXIF/ICC/Adobe/CMYK 等未支持格式（后续DRI/EXIF见下文）；仅忽略有界注释。最多4,194,304像素及显式输入/MCU工作预算，无外部运行时程序。

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格零诊断，既有三项编码和新增五项解码在 VM/WBC/native 全部通过。四个人工数学参考样本逐像素一致。另两张实际 libjpeg-turbo 3.2.2 编码的 17×9 JFIF 样本在 Wang VM/native 完全一致；与独立 FFmpeg 比较 RGB MAE分别0.01961、2.77560，最大差2、9，透明度皆255、尺寸一致，不宣称不同色度内核逐位相同。维护者验证工具不是运行时依赖，不宣称完整 JPEG 或其他平台支持，旧 v0.3.0 不改动。

## VP8L 无损熵解码（早期无变换检查点）

`Image.DecodeWebpLossless(data,maxPixels,maxInputBytes,maxWork)` 返回独立拥有的连续自顶向下 RGBA8、尺寸和实际透明标识。严格单 RIFF VP8L 块、单空间组、无变换；支持简单/规范 Huffman、字面像素、LZ77 重叠回指及1–11位颜色缓存。RFC9649允许的重复简单码符号作为单有效叶处理。上限4,194,304像素、32MiB压缩输入、500,000,000工作单位和固定有界表，不返回部分结果，保留透明像素隐藏RGB。该阶段拒绝 VP8 有损、VP8X/动画、变换、多空间组（当前变换扩展见下文），不宣称完整格式及性能，无外部运行时程序。

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格零诊断（273函数16模块），既有码器1、新解码4在 VM/WBC/native 各全部通过。独立4×2 LZ/缓存样本68/70字节在 Wang VM/native 和维护者 FFmpeg 逐RGBA字节一致，包括隐藏RGB；RFC允许的重复简单码单像素实际 FFmpeg 也精确为 `00010000`。发布前已修正早期草稿对此合法码的拒绝，旧tag不变。

## 自有 RGBA8 图像变换（开发检查点）

`Image.CropRgba8`、`OrientRgba8`、`ResizeRgba8` 返回独立拥有的紧密自顶向下直通 RGBA8。裁剪限定原图内；方向为顺时针0–3个90度旋转，再按目标轴翻转。缩放支持目标像素中心最近邻（0）、预乘 alpha 的编码值双线性（1）、或 Q16 线性 sRGB 双线性（2）；原尺寸保留隐藏 RGB，滤波后 alpha=0 时 RGB 归零。分配前检查像素/字节预算，最多4,194,304像素/16 MiB。不支持 ICC、任意仿射或通用抗锯齿，不依赖外部程序。官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格检查无诊断（288函数/17模块），受影响3项测试 VM/WBC/Native 各3/3；独立数学参考对比精确合成数据。不宣称大图吞吐或其他平台；旧v0.3.0标签不变。

## VP8L 四种逆变换（先前单组检查点）

`Image.DecodeWebpLossless` 当前支持单空间熵组及全部四种逆变换：预测器0–13与边界规则、带符号颜色变换、减绿及调色板差分/1、2、4、8像素打包。唯一变换类型、反序应用、内嵌熵图共享有界读取和工作量；保留透明像素隐藏RGB，越界调色板索引依照RFC9649为透明黑。上限4,194,304像素、32MiB输入和500,000,000工作单位；该单组检查点拒绝多空间组、VP8有损、VP8X/动画及未支持容器；空间组扩展见下文。官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格检查零（295函数17模块），原有及减绿5项、变换19项及真实cwebp无损精确编码3项，各VM/WBC/Native 27/27，共81次。18个独立正向变换样本和3个真实cwebp样本（78/74/56字节）的独立FFmpeg RGBA逐字节一致（含隐藏RGB）。维护者验证工具不是运行时依赖，不宣称完整WebP、其他平台或吞吐；旧v0.3.0不变。

## VP8L 有界空间熵分组（当前开发检查点）

`DecodeWebpLossless` 增加空间元熵组图（块4–512像素），R×256+G 组编号，最多128组；非递归内嵌熵及统一位/工作读取器，每组五棵完整规范 Huffman 树。先检查组图和表工作预算，单图共享颜色缓存，LZ令牌使用起始像素所在组，即使回指复制跨块。超限组或预算明确拒绝，既有四种逆变换不变。官方 Wang1.0.11 Mac ARM64 CWANG=0 严格297函数17模块零诊断，受影响旧27及新3项，VM/WBC/Native 各30/30；独立8×1两组及跨块LZ样本198/234字节实际FFmpeg逐RGBA字节相同。无外部运行时，不宣称VP8有损、VP8X/动画、完整格式、吞吐或其他平台，旧v0.3.0不改动。

## GIF 有界动画游标（当前开发范围）

`Image.NewGifAnimation(data,maxPixels,maxInputBytes,maxWork,maxFrames,backgroundMode)` 拥有独立有界GIF源；Ready/Next/Close 逐帧返回独立完整画布RGBA、零起索引、精确厘秒延时及开始时间、Netscape循环元数据（-1无、0无限、正数次数），不自动播放/循环或改延迟。复用唯一静态LZW/调色板/隔行解码；原DecodeGif仍仅静态全画布。支持局部帧、透明像素保留原画布、处置0/1保留、2背景恢复、3此前矩形恢复；调用者明确选择背景0透明黑或1全局调色板不透明背景，不猜测。损坏或未知扩展等明确拒绝，错误终止游标，先前独立帧仍有效。最多4,194,304画布像素、16MiB输入、100,000,000累计工作及4096帧，不累积全帧；不承诺进程RSS。实际官方Wang1.0.11 Mac ARM64 CWANG=0 独立源码和最终公共包旧6及新增3项各VM/WBC/Native全部通过（9×3），最终包严格306函数17模块零诊断。126字节7×5三帧合成参考两个背景模式逐RGBA精确，延时3/7/11厘秒、循环2；维护者独立FFmpeg透明模式3帧所有alpha及可见RGB一致，隐藏RGB不同且不采用明确不透明策略。无GIF编码、任意元数据、播放器/实时或外部运行时，不改旧v0.3.0。

## Baseline JPEG 重启间隔及 EXIF 方向（当前开发阶段）

`Image.DecodeJpeg` 增加严格单DRI间隔、实际MCU边界循环RST0–7、全一填充检查和DC预测重置；错误/顺序/填充拒绝，不做损坏恢复、任意重复标记填充、渐进或多扫描。新增有界EXIF IFD0方向 `ExifOrientationPresent`/`ExifOrientation`（SHORT count1 1–8，缺失为0），TIFF大小端/范围/最多128项，重复或非法方向、未知APP1拒绝；不解引用其他条目，无隐式旋转、ICC/Adobe/CMYK或色彩配置支持，输出原始宽高及像素。官方Wang1.0.11 Mac ARM64 CWANG=0 包严格310函数17模块零诊断，旧编码3/解码5、重启4、方向4各VM/WBC/Native 16/16，共48。独立灰度73×9二十MCU循环及17×9采样444/420数学参考；实际libjpeg-turbo3.2.2 `-restart 1B` 444/420 710/689字节，独立同源码VM/native逐RGBA一致，FFmpeg独立RGB MAE0.01961/最大2、2.77560/最大9，透明度255。维护者工具非运行时依赖，不宣称完整JPEG、其他元数据/平台或吞吐，旧v0.3.0不变。

## v0.4.0 源码验证

官方 Wang1.0.11 Apple ARM64 CWANG=0，严格310函数17模块零诊断；16个测试文件，VM/WBC/Native 各69/69（实际207项，无跳过或不支持），原始汇总凭据SHA256 `ee19e819a0ea94c3bce6a476a3a4fad9b39b43335f09ae5228f7c380c933a65a`。源码范围：明确BMP24/V4 RGBA32、非隔行本身RGBA8 PNG、真彩TGA type2/10编解码；GIF静态及有界动画游标解码；Baseline JPEG灰度/JFIF解码（精确DRI/RST及显式方向元数据）和RGB24 444编码；VP8L字面编码及有界四种逆变换/最多128空间组解码；自有紧密RGBA8裁剪、方向和alpha正确缩放。旧v0.3.0不改；不宣称完整JPEG/WebP/GIF、渐进JPEG、VP8有损/VP8X/动画、GIF编码、PNG调色板/其他颜色/APNG/隔行、ICC、大图吞吐或其他平台。独立维护者验证见各节，运行时无外部依赖；标签安装独立消费者是单独发布关卡。

## TIFF6 Classic 初始无压缩条带（历史开发阶段）

`DecodeTiff(data,maxPixels,maxInputBytes,maxStrips)` 支持单IFD、严格已知标签顺序、大小端、8位 chunky 黑/白灰度、RGB及明确非预乘RGBA、无压缩且物理条带顺序递增不重叠。像素上限4,194,304、输入32MiB、条带4096，输出分配前完整范围/元数据重叠验证。方向1–8仅元数据不隐式旋转；原始顺序RGBA8独立输出保存透明隐藏RGB。拒绝其他压缩、调色板/平面/瓦片、预乘Alpha、BigTIFF/多IFD、ICC/未知标签及任意物理条带顺序，不宣称完整TIFF或自动格式识别。依据TIFF6.0公开规范。实际官方Wang1.0.11 Mac ARM64 CWANG=0 strict零诊断25函数2模块，独立17项各Source/WBC/native共51，独立合成FFmpeg维护者工具5个完整RGBA逐字节一致，无运行时外部依赖、其他平台或吞吐承诺；旧v0.4.0不变。

实际公开入口 `Image.DecodeTiff` 包严格319函数18模块零诊断，两项公开方向/RGBA测试各Source/WBC/native共6，无跳过或不支持。

## JPEG SOF2 初始频谱选择（历史开发阶段）

`DecodeJpegProgressive` 是明确有界Ah=Al=0 Huffman渐进频谱选择，8位灰度或JFIF 444/422/420；旧`DecodeJpeg` baseline接口不改变。共享唯一标记/Huffman/量化/IDCT/居中色度重建；完整不重叠频带、DC先于AC、交错DC及单分量AC、EOB run/全一填充/EOI、单预扫描DRI循环重启和DC重置检查。系数最多32MiB、调用方扫描工作最多67,108,864、标记128，不宣称逐次逼近、完整渐进、预览、超出JPEG配置、ICC或吞吐。实际官方Wang1.0.11 Mac ARM64 CWANG=0 strict330/18零诊断，新12及旧JPEG16各VM/WBC/native共84无跳过。真实cjpeg 3.2.2三个299/626/528字节频谱样例灰/444/420重启，Wang baseline/渐进逐字节相同；独立djpeg与FFmpeg各自baseline/渐进完全相同。Wang对居中djpeg RGB MAE0.0131/0.0566/0.0937、最大误差1/2/2；初始高频420对FFmpeg MAE14.0131/最大76，FFmpeg内部两种流一致，独立djpeg近似重建对应原有居中色度政策，未修改产品或放宽适配的界限。独立手工EOB及无效/边界/旧回归；维护者工具非运行时依赖，v0.4.0不变。

## APNG 默认图像入动画的RGBA8游标（开发源码）

`NewApngAnimation` 仅支持默认IDAT为完整首帧、固有RGBA8非交错、有界连续acTL/fcTL/fdAT顺序/CRC/尺寸/帧数及精确IEND；不支持排除默认图像、其他色彩/附加元数据或ICC。单源/画布/可选PREVIOUS矩形备份、逐帧重建最小PNG并调用唯一PngCodec/stock Zlib，不重复实现解码，不累计全部帧。完整结构与保守抽象工作量预检，逐帧解压验证后再修改画布；失败终止且无部分新帧，旧返回独立数据保留。SOURCE逐通道替换，OVER明确码值直通Alpha，透明源保持目标；NONE/BACKGROUND透明黑/PREVIOUS（首帧PREVIOUS按BACKGROUND）；延时保持整数分数（分母0按100）、循环数元数据，不宣称播放调度、色彩管理、编码或完整APNG。像素4,194,304、输入32MiB、256帧/4096块及总工作2e9上限。实际官方Wang1.0.11 Mac ARM64 CWANG=0 strict146/8零诊断，独立11项各VM/WBC/native共33；独立合成412字节3×2四帧的完整RGBA包括透明隐藏色与维护者FFmpeg完全逐字节一致。仅调整无效帧数用例预算到达IEND预期拒绝，旧工作拒绝保留。无运行时外部依赖、其他平台、物理或吞吐承诺；v0.4.0不变。

实际公开入口 `Image.NewApngAnimation` 包strict341函数19模块零诊断，两项公开时间线/帧数用例各Source/WBC/native共6，无跳过或不支持。

## JPEG SOF2 逐次逼近（开发源码）

同一`DecodeJpegProgressive`现支持受限8位Huffman灰度/JFIF444/422/420的Ah/Al初始与逐位逼近；每分量完整不重叠初始频带、相邻精度直到Al=0，缺失/重排/未初始化逼近拒绝，无部分预览。共享有符号16位系数、DC差分与低位、AC已有幅值修正/新符号/ZRL/EOBRUN、重启/标记/表边界及原有IDCT/色度重建；原32MiB系数与67,108,864扫描工作限额，逼近工作加倍计费，单固定DRI以及保守表/布局。无算术/12位/CMYK/ICC或完整通用JPEG、其他平台和吞吐承诺。实际Wang1.0.11 Mac ARM64 CWANG=0 strict343/19零诊断，新10+频谱12+旧baseline16各Source/WBC/native共114，无跳过或不支持。三个历史上拒绝合法默认逐次逼近的用例明确改为非法Ah/Al关系拒绝，新的合法默认三项独立正测试。实际cjpeg3.2.2默认376字节灰度6扫描、791字节444/773字节420重启各10扫描，Wang baseline/渐进逐字节一致，独立djpeg及FFmpeg各自两种流完全一致；对居中djpeg RGB MAE0.0131/0.0566/0.0937最大1/2/2，之前高频420对FFmpeg重建差异保留。独立手工174/175/163字节负DC/新AC符号、16零ZRL与两块EOBRUN逼近，三个完整RGBA对djpeg逐字节一致，FFmpeg自身baseline/渐进一致；无效EOB越界、精度/顺序与缺失逼近拒绝。无外部运行时，旧v0.4.0不变。

## TIFF6 PackBits 条带（开发源码）

同一`DecodeTiff`增加压缩32773，仍为Classic单IFD、顺序条带、8位chunky灰/RGB/明确非预乘RGBA。有界按行literal1–128/repeat2–128/-128空操作，同一解析器预检与解码，输出不跨行、行长度与条带输入精确消费（允许末尾仅空操作）。全部元数据/条带范围不重叠及压缩行预检后分配输出，单行复用缓冲最多65,536字节；原压缩1与32773共享唯一颜色转换，保持像素4,194,304/输入32MiB/条带4096及不旋转方向元数据。无LZW/Deflate/瓦片/调色板/预乘Alpha/BigTIFF/ICC或通用TIFF和吞吐承诺。实际Wang1.0.11 Mac ARM64 CWANG=0 package strict350/19零诊断，新9公开PackBits+旧直接17及公开2，各Source/WBC/native共84无跳过。独立合成310/440/489字节大小端灰/RGB/非预乘RGBA含重复/字面/空操作及末尾短条带，维护者FFmpeg三例完整RGBA含Alpha逐字节一致。非法跨行/截断/无输出/多余输出明确拒绝，旧无压缩回归不变；无运行时外部依赖，旧v0.4.0不变。

## v0.5.0 源码资格

在保留v0.4.0各有界图像/变换配置基础上，新增支持范围内SOF2完整频谱与有序逐次逼近至Al=0、默认图像入动画的固有RGBA8 APNG游标、Classic TIFF6无压缩/PackBits灰/RGB/非预乘RGBA顺序条带。实际官方Wang1.0.11 Apple ARM64 CWANG=0 strict350函数19模块零诊断，最终版本关联23个测试文件，各Source/WBC/native严格模式132，共396实际通过，无失败/跳过/不支持。原始聚合凭据SHA256 `1e450c5a87c1652d05aac9625bd879d4781e4d6a8061761a95eb9f5d3345c17c`。独立合成/真实维护者编码解码证据及重建差异见上文；无外部运行时、其他平台、硬件、通用完整格式或吞吐承诺。正式仅源码发布记录还需独立安装精确v0.5.0标签并验证消费者；旧v0.4.0不变。


## 无损动画 WebP（开发源码）

`Image.NewWebpAnimation` 明确受限RFC9649 VP8X/ANIM/ANMF，每帧仅一个无损VP8L块，复用唯一现有VP8L解码器；完整RIFF/块长度填充/标志/顺序/偶数偏移/矩形及帧数与保守工作预算预检，逐帧解码尺寸及实际Alpha确认后合成。单独源/画布/当前帧及独立返回快照，不累计全部历史帧。共享FrameCanvas及精确sRGB表，原APNG合成及图像缩放政策保留。SOURCE精确保留隐藏RGB，OVER色彩空间0码值就近舍入、1线性sRGB Q16；双透明OVER归零，APNG保持原目标隐藏色。显式ANIM BGRA作为初始及清除背景（查看器选择政策），其余不清除；毫秒起点/时长/循环数仅元数据。像素4,194,304/输入32MiB/256帧/每帧抽象工作500m/总2e9。无有损VP8/ALPH/ICC/未知块、编码、完整通用WebP、播放调度/其他平台/吞吐承诺。

实际Wang1.0.11 Mac ARM64 CWANG=0 strict366函数22模块零诊断，新9公开WebP游标+3共享合成+旧APNG13及图像变换3各Source/WBC/native共84无失败/跳过/不支持。维护者cwebp/webpmux真实334字节5×3四帧合成动画，独立码值/线性/显式非透明背景共12张完整RGBA参考。Pillow/libwebp在第1号帧混合红蓝各低1（127/126对128/127），双透明保留07132b而非归零，清除两像素用透明黑而非显式ANIM 11223340；这些外部不同政策的全部精确输出单独固定，保留初次外部相等比较失败，未改变产品或Wang期望。无外部运行时，稳定v0.5.0不变。


## TIFF compression8 Deflate 条带（开发源码）

`Image.DecodeTiffDeflate` 明确支持Classic单IFD顺序条带、8位灰/RGB/明确非预乘RGBA的compression8与Predictor1，旧`DecodeTiff`仍为原压缩1/32773。共享目录检查、行颜色转换与唯一stock `Zlib.decode_window`，每条带精确有界zlib流及样本长度；拒绝拼接、字典、多余输入输出。分配前检查所有目录/范围/不重叠与保守工作预算，逐条带解码验证后写入私有输出，失败无部分图像。单个当前解码条带，像素4,194,304/输入32MiB/4096条带、每条带抽象工作500m及合计2e9。无Predictor2/LZW/32946/瓦片/调色板/预乘Alpha/BigTIFF/ICC或通用TIFF、吞吐/其他平台承诺。实际Wang1.0.11 Mac ARM64 CWANG=0 strict369/22零诊断，新13+旧28各Source/WBC/native共123无失败/跳过/不支持。独立zlib合成333/432/485字节大小端灰/RGB/RGBA三例7×5完整RGBA对维护者FFmpeg逐字节一致；后续条带Adler损坏、截断/多余/拼接/字典/输出过短过长、其他压缩、重叠、预算与旧API拒绝测试。无运行时外部依赖，稳定v0.5.0不变。


## TIFF8 水平 Predictor2（开发源码）

明确的`Image.DecodeTiffDeflate`仅新增8位chunky compression8条带的水平差分Predictor2，原Predictor1不变；旧`DecodeTiff`仍拒绝Predictor2。每行首像素重置，各分量从同一行上一像素对应通道模256恢复，覆盖单像素行及最后短条带。复用最多65,536字节单行缓冲与原唯一行颜色转换；分配前精确额外样本工作预算。无其他预测器/32946/LZW/16位/瓦片/平面/预乘Alpha/通用TIFF与吞吐承诺。实际Wang1.0.11 Mac ARM64 CWANG=0 strict369/22零诊断，新5+旧TIFF41各Source/WBC/native共138无失败/跳过/不支持。独立221/248/268/222字节合成大小端灰/RGB/RGBA及1×3单像素行RGBA四份完整RGBA与维护者FFmpeg逐字节一致；精确工作量界限、原API拒绝、Predictor1和非法预测器验证。无运行时外部工具，稳定v0.5.0不变。


## v0.6.0 源码资格

保留v0.5.0已验证配置，新增有界无损动画WebP与共享画布/sRGB表（旧APNG及变换政策保持）、明确TIFF compression8 Predictor1及8位水平Predictor2。实际官方Wang1.0.11 Apple ARM64 CWANG=0 strict369函数22模块零诊断，最终版本关联27个测试文件，各Source/WBC/native严格模式162，共486实际执行无失败/跳过/不支持。原始聚合凭据SHA256 `b2ab2f7a88eab5182a86560219c8250fdb5fb8f9c6707e019369fb44e7a4d281`。独立维护者WebP真实编码与精确政策参考（外部舍入/隐藏色及背景区别明确披露），TIFF zlib/Deflate/Predictor2完整像素独立验证。无外部运行时、其他平台、硬件、完整通用编解码或吞吐承诺。仅源码稳定发布记录需独立精确标签安装及消费者验证，稳定v0.5.0保持不变。


## 原生全画布 APNG 写入器（开发源码）

`Image.NewApngWriter(width,height,frames,loop,maxPixels,maxOutputBytes,maxWork)` 预先声明1–256帧数，`Append(rgba,delayNumerator,delayDenominator)`逐帧传紧密全画布RGBA8，延时分子0–65535、分母1–65535。仅SOURCE/NONE及默认图像为首帧；acTL/fcTL/IDAT/fdAT/IEND顺序与stock CRC，逐帧复用唯一stock PNG stored-DEFLATE编码及检查IDAT容器，不重复图像算法。分配前精确输出及保守抽象工作预算，像素4,194,304/输出32MiB/工作2e9。一个精确大小私有编码缓冲、当前stock PNG，Finish时完整独立Slice临时副本，不积累所有原始帧、不宣称零拷贝。无效帧/延时无副作用可重试，未完成Finish不暴露部分数据，取消关闭，完成后返回独立输出且不能重复Finish。无文件I/O、任意部分帧/OVER/其他处置编码、码率压缩比、播放/GIF/通用动画或硬件承诺。实际Wang1.0.11 Mac ARM64 CWANG=0 strict382/22零诊断，新4+旧APNG13及PNG2，各Source/WBC/native共57无失败/跳过/不支持。独立334字节3×2三帧完整wire各模式逐字节一致，维护者FFmpeg完整RGBA含隐藏透明色完全一致；4228字节1024×1存储块边界(4096+1样本)独立摘要及旧解码回程准确。精确输出/工作边界、非法延时/帧、未完成/取消/独立结果与旧测试保留。无运行时外部工具，稳定v0.6.0不变。


## 原生不透明索引 GIF89a 写入器（开发源码）

`Image.NewGifIndexedWriter(width,height,frames,loop,palette,maxOutputBytes,maxWork)` 显式提供2–256个二次幂RGB全局调色板、1–256全画布帧数及循环0–65535；`Append(indices,delayCs)`每像素一个严格有效索引、百分之一秒延时0–65535。仅不透明GIF89a全画布处置1，无隐式Alpha、局部表、RGBA量化或隐藏有损转换。现有GIF模块唯一DecodeRaster不变，新增逆向LZW编码（4096码、8192有界开放寻址槽及代际重置）与解码器精确匹配3–12位宽、255字节子块、EOI，不是仅字面清码。单个调用方上限16MiB私有输出缓冲、当前私有压缩帧及有界字典缓冲，Finish独立Slice，无原始帧历史/零拷贝承诺。像素4,194,304/抽象工作≤100m；每次私有压缩受剩余已提交帧工作预算约束（拒绝不推进且无部分输出），提交前检查精确输出与工作量。未完成Finish无部分数据，取消关闭，完成仅返回一次独立结果。无文件I/O、透明/量化、其他编码配置、吞吐/实时及外部运行时承诺。实际Wang1.0.11 Mac ARM64 CWANG=0 strict401/22零诊断，新4+旧GIF9各Source/WBC/native共39无失败/跳过/不支持。独立字节串字典及独立解码状态位宽参考，三帧117字节精确wire、1000像素双色运行138字节（LZW78字节）、8192像素256色压力12,035字节（LZW11,170，9/10/11/12位各766/1076/2048/4098码，清码3含初始）独立摘要各模式一致，Pillow/FFmpeg维护者解码完整RGBA一致；旧解码回程、精确上限少1、非法表/索引/延时、未完成/取消及独立结果测试。无外部运行时，稳定v0.6.0保持不变。


## v0.7.0 源码资格

保留v0.6.0已验证配置，新增有界原生全画布APNG写入器（明确RGBA8 SOURCE/NONE，stock PNG/CRC）及不透明索引GIF89a写入器（调用方精确全局RGB调色板，有界原生LZW）。实际官方Wang1.0.11 Apple ARM64 CWANG=0，Git-only PATH且Git传输禁用，strict401函数22模块零诊断。最终版本关联29个测试文件，各Source/WBC/native严格模式170，共510实际执行无失败/跳过/不支持；源码测试、版本清单/工具链/锁前后一致。原始聚合凭据SHA256 `10fc520b294387e913ec9c79cb452b97e2059565c561b3892164cf5405e15b68`。独立编码wire/像素/解码回程，FFmpeg/Pillow仅维护者验证。无隐式GIF RGBA量化/透明、任意APNG配置、压缩比/吞吐、硬件/其他平台或外部运行时。仅源码稳定发布记录需独立精确标签安装及消费者验证，稳定v0.6.0保持不变。


## 原生全画布无损 WebP 写入器（开发源码）

`Image.NewWebpAnimationWriter` 预先声明1–256帧、紧密全画布RGBA8、循环0–65535及4字节RGBA背景写为ANIM BGRA，`Append(rgba,durationMs)`明确0–16,777,215毫秒。仅全SOURCE不处置（ANMF flag2），完成时真实帧Alpha OR设置VP8X标志，背景元数据独立。复用原唯一字面VP8L静态编码器及共享精确长度，复制前确认唯一嵌套VP8L标识/尺寸/长度、精确偶数RIFF/ANMF。像素4,194,304/输出32MiB/抽象工作2e9分配前检查，单个精确私有编码缓冲+当前编码静态图+最终独立Slice，不累计原始帧、不宣称零拷贝或压缩比。无效帧无输出副作用可重试，未完成Finish无部分发布，取消关闭，完成仅返回一次独立输出。无任意部分帧/OVER/其他处置、有损VP8、ICC、文件I/O、播放/吞吐或外部运行时。实际Wang1.0.11 Mac ARM64 CWANG=0 strict414/22零诊断，新3+旧静态1及动画游标9各Source/WBC/native共39无失败/跳过/不支持。独立规范字面位序及RIFF参考686字节3×2三帧完整wire及每帧202字节静态图，各模式精确；Pillow完整动画及webpmux精确取出VP8L后FFmpeg解码，完整RGBA含透明隐藏色逐字节一致。238字节不透明帧配非不透明背景、最大24位延时/16位循环及无帧Alpha标志回程精确；边界、非法重试取消、旧解码/编码回归保留。稳定v0.7.0保持不变。


## 明确二值透明索引 GIF89a 写入器（开发源码）

`Image.NewGifTransparentIndexedWriter` 复用同一有界索引所有者及唯一逆向LZW编码器；显式透明全局调色板索引必须有效且RGB000000，只有该索引（非颜色相等）透明并作为全局背景索引。仅全画布帧，处置2及透明标志/索引；原游标backgroundMode0每帧前清除上一画布为透明黑，隐藏RGB规范零；调用方另选backgroundMode1明确不透明。无任意透明色/半透明/RGBA量化/抖动/部分帧/OVER/新编解码实现；旧不透明构造及wire不变。同样16MiB编码/像素/帧/工作界限，无效帧可无副作用重试且仅Finish返回独立结果。实际Wang1.0.11 Mac ARM64 CWANG=0 strict417/22零诊断，新3+旧GIF13各Source/WBC/native共48无失败/跳过/不支持。独立118字节3×2三帧完整wire，0号不透明黑及2号透明黑区分，上一帧清除及最终全透明，完整wire及自有RGBA逐字节一致。维护者Pillow完整RGBA完全匹配；FFmpeg可见RGB及Alpha准确但33个透明隐藏RGB分量不同，明确解码政策差异。mode1不透明政策、双色/最大延时循环、非法表/索引/尺寸/延时/输出上限少1、重试取消和全部旧不透明wire回归。无外部运行时，稳定v0.7.0不变。


## v0.8.0 源码资格

保留v0.7.0已验证配置，新增有界原生全画布无损动画WebP写入器（唯一字面VP8L与共享长度，明确SOURCE不处置及Alpha/背景/时间）和明确规范二值透明索引GIF写入器（同一逆向LZW，旧不透明方式保留）。实际官方Wang1.0.11 Apple ARM64 CWANG=0，Git-only PATH且传输禁用，strict417函数22模块零诊断；最终版本关联31个测试文件，各Source/WBC/native严格模式176，共528次实际执行无失败/跳过/不支持，源测试、清单、工具链及锁前后精确一致。原始聚合凭据SHA256 `83443531c345d44cdb936314724e53bb16b16dea18db3886fa3ce2e5140d1acd`。独立完整wire/像素，维护者Pillow/webpmux/FFmpeg非运行时；GIF外部透明隐藏RGB 33分量差异明确保留、可见RGB及Alpha精确。无隐式量化/半透明、任意编码配置、码率/吞吐/物理硬件/其他平台或外部运行时承诺。仅源码稳定发布需独立精确标签安装及消费者验证，旧v0.7.0保持不变。

### 显式有损 GIF 全局调色板和 RGBA8 索引映射（开发源码）

`Image.NewGifPaletteBuilder(entries,threshold,matte,maxSamples,maxWork)` 通过 Add 采样调用方指定的紧密 RGBA8 帧，Build 一次生成独立的 2–256（2 的幂）全局调色板。累计采样最多4,194,304像素（含透明），每轴≤16384，不保留源帧。threshold=0 对全部像素按调用方 RGB matte 做码值整数混合；1–255 将 alpha 严格小于阈值的样本设为透明黑索引0，其余半透明像素仍显式 matte。不抖动、不自动量化或转换色彩配置。固定 512KiB RGB5 直方图含计数与实际 RGB 累加，另6144B box/128B轴计数/3B matte，共530,563B标量字节负载，不含对象及结果。箱优先级人口×最大轴跨度，稳定箱顺序/RGB轴选择，最低均衡切点，RGB 加权半向上取整；空余调色板项重复最后颜色，全透明时黑。预检抽象工作预算，不代表实际时间或 RSS。

`Image.MapGifPalette` 使用同一显式 alpha/matte 策略，对每个保留像素按精确最小平方 RGB 码值距离映射（平局取最小索引，排除透明索引），每像素一字节独立输出；预检像素×候选比较上限，统计 matte 后保留 RGB 平方/绝对误差及最大单通道误差，不是原 RGBA 保真度。可只采样部分帧并逐帧映射，再交由已有不透明/透明索引 GIF writer；旧 writer/LZW 不变。无自动量化、抖动、通用画质/码率/吞吐保证。官方 Wang1.0.11 Apple ARM64 CWANG=0 严格435/23零诊断，4新+16旧 GIF 测试源/WBC/原生各20（60实际全过）；独立小样本全调色板、索引、误差与 GIF 两帧 RGBA 回读，256个不同 RGB5 单元零平方误差；混合两帧 SSE12671/4996，matte 小样本 SSE29/max3。实际只限合成样本，原始回执 SHA256 `2c46b9cd3d793b1a327c3b253a678902901c8920dc432cf8c97b4055ccae3716`。v0.8.0稳定标签保持不变。

### v0.9.0 资格验证

仅新增显式调用有损 GIF 全局调色板及最近 RGB 索引映射，旧 indexed writer 不变，保留 v0.8.0 范围。RGB5 直方图和确定性加权切分，显式 matte/二值阈值/透明黑预留、调用方工作限额及保留像素误差统计；无隐式量化、保留源帧、抖动、通用画质/码率/吞吐承诺。官方 Wang1.0.11 Apple ARM64 CWANG=0，Git-only PATH 禁止传输，严格435/23零诊断，32测试文件源/WBC/原生各180（540次实际全过，无失败、跳过或不支持）。源码测试闭包/manifest/toolchain/lock前后一致，原始回执 SHA256 `e94f201c42fa5af0fa74c43286c132907fa1d98822a2d90f8a5019952047e79a`。独立小样本精确调色板、索引、误差、两帧 GIF 回读及256色零平方误差；无其他平台/真实设备或外部运行时依赖。独立不可变 tag 安装消费通过后才发布，原 v0.8.0 不变。

### 显式固定 Huffman 压缩 RGBA8 PNG（开发源码）

`Image.EncodePngCompressedRgba8(rgba,width,height,maxPixels,maxOutputBytes,maxWork)` 单独选择压缩编码，原 stock stored PNG 和 APNG writer 字节不变。原生 RFC1950/1951 单 final fixed-Huffman DEFLATE 块、65536槽最后位置三字节哈希，精确比较碰撞，距离1–32768、长度3–258及重叠；不自动回退、不做动态树或链式搜索。逐行选择0–4 filter，按有符号字节绝对残差最小、编号小优先，保留全部 RGBA（含透明隐藏 RGB）。复用 stock Adler32/CRC32/解码，APNG 独立帧与压缩 PNG 共用一个本地 owner 构建器；无额外整帧复制、重复解码或 runtime 外部工具。≤4M像素/每轴16384，输出≤32MiB，过滤缓冲+256KiB哈希+858B固定码表+受限 bitstream/独立 zlib 结果/最终 PNG，抽象预算≤2e9，不等于真实时间或RSS。显式选择：噪声可能比stored更大，无隐藏回退。

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格459/24零诊断；8新+19旧 PNG/APNG 各3模式，81实际全过；回执 `35e594b4806ded30b5bd7a17a65e570b4e452b6b038ea7545b964263c05459d8`。独立 Python bit-string、zlib/Pillow 完整 RGBA；五种 filter、258重叠、哈希碰撞、长度距离边界32768与精确cap验证。首次调用语法与第二次独占借用失败保留，修正仅共享本地 owner，不放宽检查。合成图压缩/旧 stored 完整字节：平色94/2132、渐变193/2132、噪声1160/1108（更大）、透明隐藏颜色98/107、4×4 filter样本136/136。极小实际原生暖机交错各3次，中位 stored/fixed 微秒443/933、379/901、181/982，回执 `8152196ff39035e174cf85cf1ae355b4fc172740b7f7b4cb9c7bfe7998f1d90b`；开发 bench 在独立普通 package 中运行，不代表截图普遍比率、FPS、吞吐或大图性能。v0.9.0稳定不变。

### 显式可变压缩 APNG writer（开发源码）

`Image.NewApngCompressedWriter` 单独选择现有 full-canvas SOURCE/NONE APNG owner，复用唯一 fixed-Huffman PNG 编码器、stock PNG 单 IDAT/尺寸/CRC 检查及原 fcTL/IDAT/fdAT/sequence/CRC 逻辑；旧 stored writer 字节不变，无隐藏存储回退。1–256已知帧、显式 rational delay/loop、RGBA8含透明隐藏 RGB、≤4M像素/每轴16384，单私有输出 cap≤32MiB及当前帧 PNG/filtered/zlib 工作空间，不累计原始帧；Finish 仅满帧后返回独立有效范围 Slice，不宣称零复制或RSS。最小输出61+62×frames；预留2×cap+65和后续每帧至少62及IEND12，复用 still 工作限额并增加每帧检查/复制/CRC预算，成功帧累计≤2e9。失败重试不提前推进帧序/状态/字节，不发布部分结果；每次尝试受剩余预算约束，非无限重试总成本上限。

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格465/24零诊断，3新+27旧 PNG/APNG 各3模式90实际全过，回执 `a8d845833e8009c0480de8320fe07a1f6e01761e03a8f34bd1fa22341a81eac4`。独立开发参考复用精确 PNG bit-string 生成器并经 Pillow 完整 RGBA 含隐藏验证，三16×16合成平色/渐变/噪声帧1500B（zlib 31/140/1106），旧 stored3376B；cap−1最后噪声拒绝后换平色精确425B（31/140/31）。独立 reference `a5098e4c39ee9b80d1dabe0069312fe9bde2737b639ff90e43c44e25bc7f438b`。仅样本字节，不宣称通用动图码率、吞吐或真实屏幕捕获、外部运行时。v0.9.0不变。

### v0.10.0 资格验证

新增显式 fixed-Huffman 压缩 RGBA8 PNG/可变 full-canvas SOURCE/NONE APNG writer；确定性 filter、受限验证 LZ77、stock checksum/decoder 和共享帧构建，旧 stored 字节不变，无自动回退，保留 v0.9.0 已验证范围。官方 Wang1.0.11 Apple ARM64 CWANG=0，Git-only PATH 禁止传输，严格465/24零诊断，34测试文件源/WBC/原生各191（573次实际全过，无失败、跳过或不支持）。62源码测试闭包与 manifest/toolchain/lock 前后一致；原始回执 `1bb535756c83f63c83c95b674a308778b80264a8740bf6e150dab28901d6813e`。独立 zlib/Pillow 合成 RGBA 精确，平色/渐变/噪声/透明隐藏 PNG 和三帧 APNG 仅限样本比率（噪声可更大），极小实际原生耗时压缩较慢；无通用吞吐/画质/真实设备/其他平台或 runtime 外部依赖承诺。独立不可变 tag 安装消费通过后才稳定发布，原 v0.9.0 不变。

### 大尺寸 PNG 图集

`Image.PlanPngLargeCompressedRgba8(w,h,maxPixels,maxOutputBytes,maxWork)`
只计算预算。用 `Image.EncodePngLargeCompressedRgba8(rgba,w,h,maxPixels,maxOutputBytes,maxWork)`
压缩连续排列的直通 RGBA8，用 `Image.DecodePngLargeRgba8(png,maxPixels,maxInputBytes,maxWork)`
读回。透明像素保留原始 RGB。大图编码按行采样选择 None、Sub 或 Up，
以 16 字节为一组比较匹配区段，连续相同的过滤行可复用压缩结果。
各区段中与上一行完全相同的像素行可共用已压缩的零差值块。宽度达到 256 像素后，
编码器复用 132,248 字节的固定码表和 65,536 个字典槽。每行独立匹配，历史不跨行。
写入器复用位流状态，使用 64 位缓冲，每次写出完整的 32 位字。读取器按输入的实际有效长度检查向量读取范围，尾部逐字节读取。

用 `Image.VerifyPngLargeRgba8(png,rgba,w,h,maxPixels,maxInputBytes,maxWork)`
完整核对原图，成功返回空字符串。独立固定码行按行验证，不另分配整张解码图。
检查容器、CRC、行长度、每个通道和 Adler。其他有效布局在剩余预算内走内置解码器。

每边最高 8192，最多 67,108,864 像素，编码文件上限 32 MiB，工作量上限
160 亿抽象单位。预算通过后仍可能因噪声过多超出编码字节上限，失败时不返回
部分图像。8192 方页仅解码后的像素就占 256 MiB，另需预留解码临时内存与其他
常驻图集的空间。移动端建议选择更小的页。原 PNG、APNG、顺序行流接口的限制保持不变。

在独立的暂存画布中写入图块可用
`Image.DecodePngLargeRgba8Into(data,width,height,destination,offset,stride,maxPixels,maxInputBytes,maxWork)`。
偏移与行距都按字节计算。行距至少容纳一行 RGBA8，最后一行不能越界，画布上限为
256 MiB。独立压缩行直接恢复到目标区域，普通 PNG 回退路径可能分配完整临时图像。
输入与画布必须分开。只在错误字符串为空时提交。末尾校验失败时，区域中可能已有
临时像素，应丢弃或完整覆盖该图块。

#### 只更新变化的扫描行

每张图集页创建独立的 `Image.NewPngAtlasRgba8(w,h,w*h,33554432,16000000000)`，
由单个写入方调用。先用 `page.Encode(rgba)` 建立基线，再用
`page.Update(rgba,rows)` 局部合图。调用方维护完整的 RGBA 画布和长度等于
图高的字节数组。将所有修改行及挤出边缘对应的行标记为 1，其余为 0。
编码器同时重新过滤各区间的下一行。紧邻的未标记行必须与上次像素一致，
其余未标记行直接保留原内容。若无法确定所有修改行，请重新调用 `Encode`。

`EncodedRows` 和 `ReusedRows` 分别统计编码和复用的行数。新压缩行逐行回读，
包括透明像素下的 RGB。复用行保留已验证的 DEFLATE 块，重新组合全图校验。
成功返回独立、完整的 PNG，写盘仍需写整页。失败时 Data 为空，上次有效图像保留。
`Snapshot()` 可读取该图的独立副本，`EncodedBytes()` 返回长度。编码器常驻
压缩块、行索引和最多 2 MiB 的检查点，单个边缘校验最多回放 128 行。
首次编码后，建议每页另留约 1 MiB 给复用的字典空间、固定码表、校验表和回读行。
每行从空字典开始，拒绝修改后重试也不会继承旧的匹配位置。待提交的记录仅含
替换行和末行校验尾。全零行标记直接返回上次结果的独立副本。另计画布、本次待替换
的块和完整输出。工作量预算要为回读留足余量。

连续发布可传入 `page.UpdateInto(rgba,rows,spare)`。备用缓冲最多 32 MiB，
必须与正在使用的页面、画布和行标记分离。非空缓冲与任一输入内容相同也会拒绝。
先检查 `Ok`。成功且 `Data` 为空表示复用了 `spare`，否则使用 `Data` 中的新缓冲。
新增容量最多预留 256 KiB，并受页面输出上限约束。只有前 `page.EncodedBytes()`
字节可用于摘要和发布。消费者确认更新之前保留活动页。原有 `Encode`、`Update`
和 `Snapshot` 仍返回独立、长度精确的字节。

单写入者可以调用 `page.UpdateBorrowed(rgba,rows,spare)`，随后立即读取
`page.Report`。输出选择和验证规则与 `UpdateInto` 一致。报告只读，下次调用
`UpdateBorrowed` 就会覆盖报告，调用前应保存所需计数以及替换缓冲的 `Data`
引用。更新失败时报告的宽高、行数和数据全部清零，已经提交的 PNG 不变。
宽度至少 1,024 像素时，长度达到 RGBA 行字节数 1/128 且小于 2 KiB 的
IDAT 从首次编码起即可使用 2 KiB 槽位。移动编辑区域时，换下来的槽位
可以为下一条带暂存新行。短条带中的其他行扩容时最多预留 1,536 字节。
所有活动行预留量仍受 2 MiB 总上限约束。

读取频繁刷新的图集时，为每一页创建独立的 `Image.NewPngAtlasReader()`。
将完整 PNG 传给 `reader.Decode(png,maxPixels,maxInputBytes,maxWork)`。
预算与大图解码相同。读取器仅在压缩块及预测所需像素匹配时复用已验证行，
仍校验全图。其他布局采用完整解码。成功后用 `DecodedRows()` 和
`ReusedRows()` 查看计数。失败保留上次有效缓存。除了独立返回的像素，
读取器还保存压缩块和原始行，8192 方页另需 256 MiB 缓存像素，
更新过程还需暂存变更。换页时释放读取器，单次读取可用无状态接口。

连续刷新时，可以调用 `reader.DecodeInto(png,maxPixels,maxInputBytes,maxWork,destination)`。
传入独立的暂存区，长度须等于 `4 * 宽 * 高`。返回空字符串才表示整页解码成功。
提交前始终保留当前显示帧。读取器复用两组压缩行缓冲，在已验证的像素之外最多保留
16 MiB 备用像素行。其他 PNG 布局仍会完整解码，复制到暂存区的开销也计入工作量。

多页联动时，先逐页调用 `reader.Prepare(png,maxPixels,maxInputBytes,maxWork)`，
全部返回空错误并复核提交版本后，再调用 `reader.CopyInto(destination)`。
目标长度须与对应页的 RGBA 字节数一致。下一次准备或解码会使前一次的结果
失效。普通 PNG 回退解码在等待复制时会保留一张完整页面。

复用输入缓冲区时可调用 `reader.PreparePrefix(data,used,maxPixels,maxInputBytes,maxWork)`。
`used` 必须与实际 PNG 文件长度一致，在输入预算内，不允许前缀中多出字节。
整个缓冲区最多 32 MiB。读取器只检查前 `used` 字节，独立图集行直接从该范围读取。
其他布局需要时会复制这段有效数据，并计入工作量。确认返回空错误再调用 `CopyInto`。

需要验证 4096 方页时，运行 `CWANG=0 wang build tests/PngLargeProbe.wang -o build/page-check`
和 `CWANG=0 PATH=/nonexistent build/page-check/wang-image`。探针在内存中逐字节核对 RGBA。
上一版 1ad87a7 在 Apple ARM64 上用 Wang 1.1.0 实测 4096 方页和 32 MiB 编码预算的 8192 方页，
分别核对 67,108,864 和 268,435,456 字节。两组稀疏合成图的进程峰值 RSS
为 356.04 MB 和 1379.16 MB，含源图、编解码和比较开销。
同一平台和 Wang 1.1.0 下，新路径完成 4096 方页探针需 1.11 秒，
峰值 RSS 为 140.56 MB。逐字节验证全部 RGBA。包含大量细节和不同扫描行的
图像可能有不同的压缩率和耗时。

### 显式顺序 PNG 行流（开发源码）

`Image.PlanPngRows` 只计算虚拟界限，`Image.NewPngRowWriter` 依次 Header、Append 精确零基行号及紧密 RGBA8、全部行后 Finish 返回 IEND/Complete=true；每步独立 chunk 由调用方持有，失败不推进、可重试、Cancel 已输出片段仍不构成完整 PNG，调用方必须完整成功后另行事务提交。不缓存整图/整输出、不做文件或屏幕采集操作。复用相同 fixed-Huffman/LZ77 Body、filter0–4及 stock Adler/CRC，逐行独立 fixed block，非末行空 stored 块仅字节对齐（无像素 stored 回退），首行一次 zlib header，末行 global Adler/BFINAL1。前一 RGBA 行≤30,720B、过滤行30,721B、临时256KiB哈希/858B码表/≤34,567B bitstream与独立 block、chunk≤34,581B。无整图内存、零复制/RSS、吞吐或设备声明。

纯数学上限 landscape 7680×4320、33,177,600像素，160MiB逻辑输出、8e9抽象工作；4K worst37,365,887B/单chunk17,301B/工作1,583,033,793；8K worst149,381,327B/单chunk34,581B/工作6,044,224,353。仅虚拟计算，无实际4K/8K大图/磁盘/硬件。原整图 PNG 4M/32MiB限制与 old stored/compressed PNG/APNG 字节不变。官方 Wang1.0.11 文件系统 held writer 仅 Linux x64 且预先知道精确总长度，Mac/Win Unsupported；旧 atomic-new 整 bytes 8MiB。本 API 不声称桌面一次性高分辨率文件提交或采集。可重放双遍/独立未知长度事务 sink 另行验证。

官方 Wang1.0.11 Apple ARM64 CWANG=0严格490/25零诊断，4新+30旧各3模式102实际全过，回执 `733ced4b1b87c2c92fb6ff702f4b75ea2240de54158347832dfa708f15d94e79`。独立 Python zlib/Pillow 确认完整合成 RGBA incl 隐藏 alpha；8×3三行完整153B，cap−1末行拒绝后重试121B，单行76B；序号、独立输出、预算、Cancel/Finish及虚拟边界。参考 `bd97a4595f23061e29e460e5cd1b204e64db4635e0171158fc24fdf8642e5e68`。无外部 runtime，v0.10.0稳定版本不变。

### v0.11.0 资格验证

新增显式顺序 intrinsic RGBA8 PNG 行流与纯虚拟最高8K landscape plan；共享 fixed compressor/filter/checksum/header，空 stored 仅对齐，受限前一行/工作空间、独立 chunks/预算/序号/Finish，调用方完整 IEND 后另行事务提交，无文件或采集动作。4K/8K仅抽象数学，无大图/磁盘/真机；官方1.0.11 Linux held writer 要求预知精确总长度，Mac/Win unsupported，旧整图限制/字节及 v0.10.0范围保留。官方 Wang1.0.11 Apple ARM64 CWANG=0 Git-only PATH 禁止传输，严格490/25零诊断，35测试文件源/WBC/原生各195（585次实际全过，无失败、跳过或不支持）。64源码测试闭包及 manifest/toolchain/lock前后一致，原始回执 `feff7fbd9fb9331d98ae43a94a75f8e543a1d1dfed7ee9db5ff59949158263a4`。独立 zlib/Pillow 合成完整 RGBA，小样本153/121/76字节，无通用压缩比、性能、设备、其他平台或外部运行时声明。独立不可变tag安装消费后才 stable，原 v0.10.0不变。

## 显式经典 TIFF RGBA8 导出（开发源码）
`Image.EncodeTiffRgba8` 显式指定大小端、每 strip 行数及像素/输出/strip 上限；仅经典 TIFF6.0 单 IFD、未压缩紧密 RGBA8、独立 alpha (ExtraSamples=2)、Orientation=1，保留透明像素隐藏 RGB，不自动旋转。12 个排序标签，单条 strip 内联偏移和长度，多条使用两个独立 LONG 数组，最后短 strip 长度严格检查。输出大小单 strip 为 166+4*w*h，多 strip 为 166+8*strips+4*w*h。最多 4,194,304 像素、32MiB 输出、4096 strips，预检失败无部分结果。复用 stock Binary 和现有 TIFF 解码权威；不含 BigTIFF、ICC、压缩、文件发布、捕获或吞吐承诺。
独立 Python struct + Pillow + 开发机 FFmpeg 四个完整 RGBA 样本（218/218/202/170 字节），原 image2pipe 工具调用 rc234 保留，只修正开发用临时路径调用。官方 Wang1.0.11 Mac ARM64 strict493/25，5 新用例+46 旧用例各 Source/WBC/native 全过（153），无跳过或不支持。原始记录 `0d754f0cd027ed38afe7ca2ebab13323f947909f4ba3087dd6347ceed21dbc99`，独立参考 `554b67cf2e682adabef973688e30dd9695156a33f0406230dbfe0e5855f97ceb`。稳定 v0.11.0 不变。

## v0.12.0 源码验证
新增上文明确的经典 TIFF RGBA8 导出，v0.11.0 既有能力范围不变。官方 Wang1.0.11 Apple ARM64 CWANG=0 strict493/25 零诊断，36 个文件各 Source/WBC/native 共200用例（600 次实际执行），无失败、跳过、不支持。源码/测试闭包、manifest/toolchain/lock 前后一致，实际记录 SHA256 `b8afd5fe182cca049931edf671787fcec548ca4741a3e047a86c14ae6c3b8023`。仅限独立合成样本，不宣称广义 TIFF、平台、实时、文件或设备支持。v0.11.0 不变，独立 tag 安装消费者通过后才发布。

## 显式 Deflate TIFF RGBA8 导出（开发源码）
`Image.EncodeTiffDeflateRgba8` 显式 compression8，独立每 strip 固定 Huffman zlib，Predictor1 原样或 Predictor2 同通道水平模256差分、每行重置；复用唯一固定压缩器、同一 IFD owner/stock Binary。旧未压缩 API 12 tag 字节不变，新排序加入 Predictor317。大小端、独立alpha、Orientation1、inline 单条或 LONG 数组、最后短 strip。奇数末端只在下一个 strip 前补1个零（不计入 StripByteCounts），无尾部补齐。边界≤4,194,304像素、32MiB、4096 strips、抽象work≤2b，预检累计上界/工作量/未来至少8字节每strip，当前 strip 暂存+私有输出，全部完成后返回独立精确切片。无隐藏回退、其他TIFF格式、ICC/元数据转换、文件/捕获、一般压缩率或吞吐承诺。
独立5个合成线格式246/246/193/190/221字节，最后两条13字节 strip 偏移194/208，207补零，完整 RGBA（隐藏颜色）Pillow/开发用 FFmpeg 一致。官方1.0.11 Mac ARM64 strict496/25，5新+51旧TIFF+34 PNG/APNG 每三模式270次，随后新增奇数对齐用例，原5个测试字节未变，6个用例每三模式18次含5重复，无失败/跳过/不支持。记录 `6a052a784332fc0bb226db122828222830ea3c018d657e9622e51a5891cf29dd`、`03dbcb8c876048048c3ab9df168ebd8f5549a4cb2a7fc9b3a10697c5581264e9`，独立参考 `05829092c82d9a225663c2192e7da98a795828a275c4be60fa3ec824ed9d6ce2`。稳定0.12不变。

## v0.13.0 源码验证
新增以上显式固定 Deflate TIFF RGBA8 writer，v0.12.0 所有既有范围不变。官方 Wang1.0.11 Apple ARM64 CWANG=0 strict496/25 零诊断，37文件206用例各 Source/WBC/native（618 次实际执行），无失败、跳过、不支持，闭包及 manifest/toolchain/lock 前后一致，实际记录 `b495bdf067eff69c1ca524403ac8817cd56f21907f2cd8c3c564c92b2478dfeb`。五个独立小型线格式及完整 RGBA（含奇数 strip 补齐），不宣称一般 TIFF、压缩率、实时、文件/捕获或外部运行依赖。v0.12.0 不变，独立 tag 安装通过后才发布。

## 显式基线 JPEG 4:2:0 导出（开发源码）
`Image.EncodeJpeg420Rgb24` 显式 JFIF Y0x22、Cb/Cr0x11，旧 `EncodeJpegRgb24` 保留4:4:4原始字节/拒绝行为。同一 matte/YCbCr整数转换、标准量化/Huffman、Q14 变换及编码器；16×16 MCU 四个行序Y块+Cb/Cr块，边缘复制，2×2裁剪后色度码值平均四舍五入，再中心化。384样本固定暂存；≤4,194,304像素/32MiB、调用者maxMCU，完成后独立结果，无自动抽样/alpha/ICC/渐进编码或吞吐宣称。独立直接整数DCT/IDCT+比特流 oracle 验证两种抽样完全相同的预期线格式以及 Wang 解码RGBA。三个合成样本4:4:4→4:2:0：1×1 q100 617→619字节、MAE0.667不变；17×9 q90 924→820字节、5.431→17.649；19×17 q85 1018→871字节、4.684→48.748（基于明确 matte 合成RGB）。不泛化压缩率/品质；中心化开发用 djpeg max≤2/MAE≤0.108，FFmpeg 色度重建不同，两奇数样本 max55/115、MAE9.601/27.064，如实非像素相等。官方1.0.11 Mac ARM64 strict499/25，4新+38 旧 JPEG 用例每三模式通过126次，无跳过/失败/不支持，记录 `5a1f58d613dd1a88d03a206dda0039334447afb5ffd3bf7798748af8daa2da3f`，参考 `a9f838b1a2f8b9621766a1f49b034be8281067aeebacc0bbcf12e46f1554e3d2`；稳定0.13不变，无外部运行依赖。

## v0.14.0 源码验证
新增上述显式基线 JPEG 4:2:0 matte 导出，旧4:4:4字节及 v0.13.0 所有既有范围不变。官方 Wang1.0.11 Apple ARM64 CWANG=0 strict499/25 零诊断，38文件210用例各 Source/WBC/native（630 次实际执行），无失败、跳过、不支持，闭包/manifest/toolchain/lock 前后一致，实际 `6e04659556a020828fd219594af0572f36da6d1abe30c720809e5f6a77441a98`。独立三组小型线格式/自研解码摘要两种抽样精确，大小、误差和外部色度策略差异明确，无一般JPEG、质量、压缩率、实时/设备或外部运行依赖承诺。稳定0.13不变，独立 tag 安装通过后才发布。

## 显式基线 JPEG 4:2:2 导出（开发源码）
`Image.EncodeJpeg422Rgb24` 显式 JFIF Y0x21/色度0x11，16×8 MCU 两个 Y 块+Cb/Cr，水平2样本裁剪后半入平均、边缘复制，复用唯一 matte/YCbCr、Q14、量化/Huffman 和 DC/熵编码。旧444/420字节及拒绝行为不变。固定256样本暂存，≤4,194,304像素/32MiB、调用者maxMCU，精确输出、无隐式采样切换/alpha/ICC/渐进编码/性能承诺。
同一独立 oracle 扩展采样对，默认旧测试及参考逐字节一致；新增 --422。三个合成 444/422/420 大小617/617/619、924/851/820、1018/943/871；显式matte MAE 0.667均相同、5.431/15.771/17.649、4.684/31.927/48.748。422 中心化 djpeg 比自研 max3/2、MAE0.233/0.226；FFmpeg 另一色度策略 max60/109、MAE7.436/30.665，不宣称像素相同/普遍品质、压缩率或吞吐。官方1.0.11 Mac ARM64 strict502/25，4新+42旧各三模式138次全过，记录 `0b94ee9410100c463e0fefc5948b4d8d5f7bb5613457eb344a1af8174cfa9771`，新参考 `0c2e1423cfd9aa9bb383d3db6aeb27e38724313d31439b21509e0cda37019106`，旧参考 `a9f838b1a2f8b9621766a1f49b034be8281067aeebacc0bbcf12e46f1554e3d2`；无外部运行依赖，稳定0.14不变。

## v0.15.0 源码验证
新增上述显式基线 JPEG 4:2:2 matte 导出，旧444/420字节/拒绝及原独立 oracle 默认结果完全一致。官方 Wang1.0.11 Apple ARM64 CWANG=0 strict502/25 零诊断，39文件214用例各 Source/WBC/native（642次实际执行），无失败/跳过/不支持，源闭包/manifest/toolchain/lock 前后不变，记录 `8d28a57b0aaa6accaa70cf60e2630a1103877e6c381b9c51a6184a3998ef1fd4`。三组独立小型新线格式/解码摘要及三种采样的大小误差、外部色度策略对比；无一般压缩率、品质、实时、设备、外部运行依赖。稳定0.14不变，独立 tag 安装通过后才发布。

### 已知总量、自顶向下 V4 BMP 逐行输出（v0.15.0 后开发）

`Image.PlanBmpRows` 仅做虚拟算术：宽1..7680，高1..4320，像素上限33,177,600、输出上限132,710,522字节，精确文件长 `122+4*w*h`；每行 `4*w` 字节，单块最大 `max(122,4*w)`。虚拟4K/8K分别33,177,722/132,710,522字节，不实际分配大图。

`NewBmpRowWriter` 按相同上限创建独立状态：`Header()` 一次输出122字节的负高度 DIB108 V4 sRGB RGBA 掩码头；按从0开始的行号 `Append(index,rgba)` 传入紧密直通RGBA8，返回独立BGRA行（保留alpha0隐藏颜色）、累计字节。错序/长度失败不前进，可重试；全部声明行及字节完成后 `Finish()` 一次返回空数据完成凭据。`Cancel()` 终止状态，不回收已返回字节，即使完成后调用也不回滚。调用方须自行保留或事务提交完整输出；没有文件写入、实际采集、全图缓冲或原始行历史。

旧全图 BMP 编解码及 RGB24 底色、V4 自顶/底方向字节与4,194,304像素/16,777,338字节上限保留。新旧编码共享头与像素逻辑；不暗示高分辨率解码、实际4K/8K文件、硬件、零复制、吞吐或帧率。开发者独立微型 Pillow/固定 FFmpeg 验证不构成运行时依赖。

官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格517函数25模块零诊断；新增3项+旧BMP3项/Inspect2项，Source/WBC/native各8项（24次，无失败跳过或不支持）。微型独立线结构146B/126B、Pillow两者完整RGBA精确；固定FFmpeg混合alpha完整精确，但1×1全透明返回deadbeff而非规范/Pillow的deadbe00，明确外部策略差异，不宣称全等。最初开发者脚本语法和外部比较失败原始记录保留，此两次均未执行产品Wang测试。最终凭据SHA256 `f6d818c3a2e1b7a60c36d2449b2cd10d3c7a4532f92e8f1cf75273d5d649df50`；旧v0.15.0不改。

### v0.16.0 有界源码汇总

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格517函数25模块零诊断；40个测试文件，每种 Source/WBC/native 217项，共651次实际无失败跳过或不支持。原始汇总SHA256 `2bdd74b4ef3fb46fd2088c2ef473513e05a1de7499c316dec273b087227c6b01`。相对旧不变v0.15.0，仅新增显式已知总量 V4 BGRA32 逐行输出、虚拟4K/8K算术，不宣称实际大图文件/采集/硬件/性能；独立标签安装消费者是单独发布关卡。

### 明确调用方分块的 V4 BMP 逐行读取（v0.16.0 后开发）

`Image.NewBmpRowReader(header,declaredTotal,maxPixels,maxInputBytes)` 仅接收122字节自顶向下 DIB108 V4头：使用原唯一BMP解析权威验证文件声明长、非零精确像素区、负高度、平面、BI_BITFIELDS、RGBA掩码、sRGB与零端点/gamma；复用 PlanBmpRows，同样宽≤7680、高≤4320、像素≤33,177,600、精确总长122+4*w*h≤132,710,522。逐行读取不接收底向上/RGB24/其他头、任意分块或隐式全图回退；旧完整解码的方向、零image-size允许及4M像素/16,777,338字节限制不变。

`Read(rowIndex,bgra)` 只接收严格顺序的4*w字节BGRA行，返回独立直通RGBA8（保留alpha0隐藏颜色）及累计消费字节；错序或错长度不前进，可重试。精确全部行/字节后 `Finish()` 一次返回空完成凭据；`Cancel()` 停止状态，不撤回已返回数据。无原头/原行历史、全图分配、文件长度真实性验证、I/O或提供器；调用方负责分块与事务。新旧V4编解码共用同一红蓝互换逻辑。

独立开发者结构体参考复现旧已实测146B/126B微型字节，虚拟4K/8K只创建122字节头；不重新宣称旧外部alpha策略全等。官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格532函数25模块零诊断，新增4+旧writer3/BMP3/Inspect2，各 Source/WBC/native 12项，共36次无失败/跳过/不支持；凭据 `d64328a0c4a5e001815e855fdf5c1d9645d3ac0f251541f8bc31811eec0ede22`。不宣称实际大图/文件/硬件采集/吞吐或帧率，运行时无外部工具依赖；旧v0.16.0不改。

### v0.17.0 有界源码汇总

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格532函数25模块零诊断；41个测试文件，每种 Source/WBC/native 221项，共663次实际无失败跳过或不支持。原始汇总SHA256 `da2ba12438b46a55cd8fe71feca0f93d2f855159c759c1eacab1a5d16f0585f4`。相对旧不变v0.16.0，仅新增明确调用方分块 V4 BGRA32 逐行读取，旧全图解码与writer保留。虚拟4K/8K仅122字节头，不宣称实际大图文件/采集/硬件/性能或文件事务；独立标签安装消费者是单独发布关卡。

### 显式8位灰度 TGA 纹理遮罩 / 高度图（v0.17.0 后开发）

`Image.EncodeTgaGray8(gray,w,h,topDown,rightToLeft,rle,maxPixels,maxOutputBytes)` 每像素输入调用方显式1字节，输出 type3 原始 / type11 RLE，8位零属性，原标准无扩展TGA2尾；不隐式RGB转灰、色彩变换、调色板、16位灰度、alpha或交织。四种明确磁盘方向，`DecodeTga` 新增该精确灰度范围，返回独立自顶向下RGBA8（R=G=B=原值、A255）。旧RGB24底色与RGBA32 type2/10字节/限制保留。

同一头/方向/包/尾/限制权威：宽高≤16384，像素≤4,194,304，文件上限17,825,900，raw精确44+像素字节，RLE保守44+2*像素并在输出分配前计算精确包长。编码每扫描行≤128像素/包、连续≥2重复，否则raw在下一重复前停止；解码沿用先检查整个声明包范围（沿用此前跨扫描行的总范围检查），再分配RGBA。仅无尾旧格式或精确无扩展TGA2尾，无一般TGA范围。独立微型原始/包参考和开发者专用Pillow、固定FFmpeg，无运行时外部工具；不宣称实际大图、纹理上传、硬件、典型质量/性能。

官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格534函数25模块零诊断；新增灰度3+旧真彩3项，每种 Source/WBC/native 6项，共18次无失败/跳过/不支持。独立5份微型字节58/58/59/59/179B；固定开发者FFmpeg全部完整RGBA精确，Pillow四份非RTL完整RGBA精确（未测RTL）。129×2=258像素见证跨两行128/1/128/1包，不宣称典型压缩率或真实资产性能。实际凭据 `9cde3594021110933445e4f8796c53351a51ab77d9f1d04dd918314f936a517c`，旧v0.17.0不改。

### v0.18.0 有界源码汇总

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格534函数25模块零诊断；42个测试文件，每种 Source/WBC/native 224项，共672次实际无失败跳过或不支持。原始汇总SHA256 `bf89818e5a1d56d34d25c0789b8cb08982e16c0587a8d3531dfd75a4662ada1e`。相对旧不变v0.17.0，仅新增显式灰度8位 TGA type3/11 原始/RLE编码及精确灰度解码，旧真彩字节/限制保留；不宣称隐式亮度/alpha16/调色板、硬件、实际大纹理或吞吐。独立标签安装消费者是单独发布关卡。

### 显式不透明RGB24索引 TGA 纹理（v0.18.0 后开发）

`Image.EncodeTgaIndexed8(indices,paletteRgb,w,h,topDown,rightToLeft,rle,maxPixels,maxOutputBytes)` 使用调用方紧密每像素1字节索引与1..256项RGB24调色板，起始0，所有索引必须有效。type1原始/type9 RLE，文件map1、24位BGR表、depth8、属性0，原四种方向、无扩展TGA2尾；重复RGB条目仍保持索引身份。不隐式量化、合并重复颜色、调色板alpha、其他起点/位深、16位索引或交织。`DecodeTga` 新增该严格范围，返回独立自顶向下RGBA8（A255）。

与gray8和旧真彩共用标量包、方向、头尾权威。宽高≤16384，像素≤4,194,304；原始精确44+3*条目+像素，RLE保守44+3*条目+2*像素并先精确计算。编码/解码在输出分配前验证全部索引和包/调色板/文件/尾边界，逐行每包≤128像素；解码原总流包范围语义不变。旧完整文件上限17,825,900、真彩2/10和灰度3/11字节/限制保留。开发者独立微型结构/包/像素参考及Pillow、固定FFmpeg；无运行时外部依赖、真实大图、纹理上传或一般格式/性能宣称。

官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格536函数25模块零诊断；新增索引3+旧灰度3/真彩3，各 Source/WBC/native 9项，共27次实际无失败/跳过/不支持，凭据 `16222dbb30b9666933f596d19c5e4248a6467dd2c83fa26f10f76c52551cf702`。独立6份微型字节70/70/71/71/947/48B，固定开发者FFmpeg全部RGBA精确，Pillow五份非RTL精确（未测RTL）。重复RGB索引身份、256项/index255与单项调色板，129×2=258像素包边界128/1/128/1；无典型压缩/性能宣称，旧v0.18.0不改。

### v0.19.0 有界源码汇总

官方 Wang1.0.11 Apple ARM64 CWANG=0 严格536函数25模块零诊断；43个测试文件，每种 Source/WBC/native 227项，共681次实际无失败跳过或不支持。原始汇总SHA256 `91b6fa4e1d33c0865b2030f4f84d5011a1d68acb6b379279534969df4b41fef0`。相对旧不变v0.18.0，仅新增显式调用方不透明RGB24调色板索引8位TGA type1/9 原始/RLE编码及精确解码，旧真彩/灰度字节/限制保留；不宣称隐式量化、调色板alpha、一般格式、硬件、实际纹理上传或吞吐。独立标签安装消费者是单独发布关卡。

### TIFF6 compression5 LZW 严格条带解码（v0.19.0 后开发）

`Image.DecodeTiffLzw` 仅复用旧 classic 单IFD、排序不重叠条带、8位 chunky 灰度/RGB/非关联RGBA，compression5、Predictor1或逐行重置同通道模256 Predictor2。仍用原标签、原向不旋转元数据、边界及颜色行权威。≤4,194,304像素/32MiB输入/4096条带，单条带调用方工作≤500m、保守总预算≤2b；最终RGBA分配前检查目录/条带/元数据重叠与预算，一个≤16MiB条带样本及有界行暂存，不保留全部条带，不暴露部分失败结果。原raw/PackBits/Deflate路径与限制保留。

按TIFF6第13–14节，独立连续MSB码流、clear256/EOI257、9–12位 early-change、解码条目510/1022/2046后增长、表耗尽须Clear或EOI，精确输出/字节边界/末尾零位填充；拒绝旧反向位序、缺EOI、尾随字节，不含LZW编码或通用TIFF。与现有GIF共享唯一有界字典（prefix/suffix/stack、KwKwK、下降链、工作及early/late策略），GIF原子块LSB、满表冻结、调色板/交织/动画输出与错误/工作语义及旧writer保留。无重复字典解码。

官方 Wang1.0.11 Apple ARM64 CWANG=0 实际严格550函数26模块零诊断，新增6+旧GIF20/TIFF57，每种 Source/WBC/native 83项，共249次无失败跳过或不支持；凭据 `4bf04ce09e143a876cb320a6c29a52b082d5c239f9fca652f92269f9ed4e8183`。独立4份微型164/240/5859/9386B完整RGBA均与开发者Pillow和固定FFmpeg精确；KwKwK工作12、BE隐藏alpha预测2/短尾条带、early全位宽与重置、实际自有合成libtiff4.7.2 RGB预测2原9374B后重封严格式，精确条带SHA。最大实际6789样本字节，无大型文件/硬件/典型压缩率/性能或完整格式宣称；九类坏码/边界及旧测试，旧v0.19.0不改。

## v0.20.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0，strict550/26 零诊断；44 个测试文件，Source/WBC/native 各233（实际699次），无失败、跳过或不支持。精确聚合 SHA256 `69d37de163e3f727af616c68bd671469cdb2a6c851ff9238eeeaafe5bf89816e`。仅新增上述有界 TIFF6 LZW compression5 解码，保留 GIF late-width 和既有 TIFF 线格式及范围；不含 TIFF LZW 编码、通用 TIFF、外部运行时编解码器、硬件或性能承诺。独立精确标签安装是单独发布门槛，历史 v0.19.0 不变。

### 显式压缩静态 VP8L（v0.20.0 后开发）

`Image.EncodeWebpCompressedRgba8` 独立无损静态 RGBA8：固定完整 canonical G 和 distance 树、既有 RGB/A 树，65536 槽最近位置哈希并核对完整 RGBA，贪心3..4096像素、距离≤32768，标准直接距离120+distance。保留隐藏RGB及原 literal/动画精确线格式；不隐式量化、不使用变换/缓存/自适应树、不回退。先精确计数再分配有填充的 RIFF，逐遍262144字节哈希表、无 token 历史；像素≤4M、输出≤32MiB、工作量上限2b，预检查300000+384*pixels 为抽象单位而非耗时/RSS。调用期间借用输入不修改。

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict562/27 零诊断，新增6+旧43各 Source/WBC/native（147次）实际全通过。收据 `e90b07392be00a9ed2ed99cfd9b97ee5eb13c37bb927edafb7609d24474b33b8`。独立开发 Python bitwire 与 Pillow/libwebp、固定 FFmpeg 四份完整 RGBA（含隐藏值）精确；压缩/原 literal 192/182、216/370、198/17078、802/790 字节，仅小样本，最后一例反而增大；4096重叠及哈希碰撞控制。实际最大原始输入16900字节，参考哈希 `f79469920f164ef969162ef015c64c8be77a977eb90626ee779a6d74b07b7add`。无通用编解码、性能/硬件或外部运行时承诺，历史 v0.20.0 不变。

## v0.21.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict562/27 零诊断，45个测试文件，Source/WBC/native 各239（实际717），无失败、跳过、不支持，聚合 SHA256 `0535dd1c742bf543608aaa38c37b1edb2849ad14924021e7a28fd8a164830c6c`。只新增上述显式固定树贪心无损静态 VP8L，旧 literal/动画字节不变；四个极小样本压缩/原始 literal 为192/182、216/370、198/17078、802/790字节，其中两个反而增大。不承诺典型比例、质量或物理性能。独立标签安装单独验证，历史 v0.20.0 不变。

### 显式压缩全画幅无损 WebP 动画（v0.21.0 后开发）

`Image.NewWebpCompressedAnimationWriter` 每帧复用既有固定树贪心 VP8L 静态编码和唯一 ANMF 封装，完整画幅 SOURCE/不处置，延时0..16777215ms、循环0..65535、ANIM BGRA 及实际帧 alpha OR；保留隐藏RGB及既有 literal 字节/工作量行为。VP8L/RIFF/ANMF 精确长度与奇数内嵌 payload 零填充。1..256帧、像素≤4M、输出≤32MiB，预留未来每帧至少204字节及最低工作量，实际每帧费用 `300000+384*pixels+2*actualStill+12`，另预留 `2*输出上限+44`，仅抽象工作单位。内容/预算拒绝可重试、不推进帧；完成才按使用长度脱离输出，无全帧原始历史、不回退、不承诺文件落盘/性能/零拷贝。

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict569/27 零诊断，新增4+旧49各 Source/WBC/native（159次）全部通过。收据 `374101a23d3d1ca652d5206d1ec3fd082ed65f6bdf8e630cfeb652cb1a8b5a2c`。独立极小8×6三帧压缩874B/原 literal1190B，奇数内嵌175/195/361填充准确；Pillow/libwebp1.6.0 完整隐藏 RGBA 及延时100/0/16777215精确，webpmux 提取内嵌与固定 FFmpeg 完整像素精确；输出/工作少1拒绝、较小重试688B，单不透明1×1 248B，实际每帧最大192原始字节。参考 `1356cea16a7dc4387ecf79fc46ef29286986fc935839dda43b6b6c44c7899b9f`。无典型压缩率/质量/性能/物理或外部运行时承诺，历史 v0.21.0 不变。

## v0.22.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict569/27 零诊断，46 文件243项各 Source/WBC/native（实际729次）全部通过，聚合 `67f2f381006a810dfe23f08d0bbe5539bc56796082376e2509e09572ca242e54`。仅新增显式压缩全画幅 SOURCE/不处置的无损 VP8L 动画，旧 literal 精确不变；独立极小样本874/1190字节、完整隐藏 RGBA 与精确延时，不宣称典型比率、质量、播放性能或硬件。独立精确标签安装另验，历史 v0.21.0 不变。

### 显式 Exif-only 中心定位 baseline JPEG 解码（v0.22.0 后开发）

`Image.DecodeJpegExifBaseline` 独立 opt-in：SOS 前唯一有界 Exif APP1，不接收 JFIF/Adobe/ICC；3 分量 ID1/2/3，中心定位 YCbCr422/420，复用既有 SOF0/单扫描/熵/DRI/RST、平面与颜色逻辑。IFD0 tag531 缺省为中心，或唯一 SHORT count1 value1；co-sited2、保留值、畸形及重复拒绝。原样尺寸/像素及 orientation1..8/缺省0，不自动旋转；其余条目/偏移忽略不解引用，不是通用 Exif 校验器。旧 JFIF/渐进入口及错误/字节不变，旧 tag531 仍忽略。保留4M像素/32MiB/65536 MCU及平面上限，不含444/灰度/渐进/任意无标记JPEG解码或外部运行时。

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict572/27 零诊断，新增6+旧46各 Source/WBC/native（156实际），收据 `d7a87ee821a51caedae95b952023fa371f22b4a0070de453472a2fcbd6e0bd48`。五份极小自造图228/222/210/716/744字节；三个独立解析像素精确，真实 cjpeg 422/420 DRI/RST 替换APP1 后压缩尾部相同，Wang 与原 JFIF 完整 RGBA 相同，各自 djpeg/FFmpeg 也相同。独立实际源探针对 djpeg 真实两样本 RGB MAE/max 0.08497/2、0.11249/2；FFmpeg 0.76471/4、1.76367/10；解析样本 djpeg 精确、FFmpeg 1.96078/27。仅本样本差异，最大17×19，不声明照片质量/普遍像素一致/真机或性能。参考 `634a919fd1d51a945d92bbb1de248553a5183a7cc697d10f6feb816633b7a6a5`，探针 `180f8195a1b5a3ec35fab4d5c56a1f43ba21b3b196116ac121871b216ba11d7e`，指标 `a641a82189808c94d98aa66254840bdb4116e0a424479d698721f0508acfcd6d`。历史 v0.22.0 不变。

## v0.23.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict572/27 零诊断，47 个文件249项各 Source/WBC/native（实际747），无失败/跳过/不支持。聚合 `2bb462ab2adfbe48684ee3864777f1deb57cfe2994941f0e25a685f18b07c199`。仅新增显式 Exif-only 中心 baseline422/420，原始方向不变，旧 JFIF/渐进范围精确。五个极小独立解析/真实合成 DRI 夹具自身 JFIF-vs-Exif 相同，外部真实解码指标具体见上，不承诺普遍像素一致、质量、真机或性能。独立标签安装另验，历史 v0.22.0 不变。

## 显式 TIFF6 原始 / Deflate tile 解码（开发源码）

`Image.DecodeTiffRawTiles`（compression1、Predictor1）与 `Image.DecodeTiffDeflateTiles`（compression8、Predictor1/2）复用既有单 classic IFD、元数据范围校验、stock Zlib、行像素及 predictor 权威。仅 chunky 8-bit 灰度/RGB/显式非预乘 RGBA，tile 宽高为16倍数、16..16384、物理块严格升序不重叠，禁止混合 strip 标签。右/下边缘仍须完整填充解码，随后裁到实际像素；orientation 独立返回，不自动旋转。可见像素及单完整 tile ≤4,194,304，累计填充≤8,388,608，最多4096 tiles/32MiB输入，Deflate每块/累计保守工作上限500m/2e9，分配前检查。无稀疏/平面/金字塔/通用TIFF、JPEG/LZW/PackBits tiles、编码器、实际大文件或设备性能承诺。旧strip保持不变。

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict576/27零诊断，新增5+旧63个TIFF测试每种Source/WBC/native（204次真实运行）；凭证 `a68d5894e589ba76d454fc1c5bf9cc717980412b05097457fcb54f132bd47b34`。四个独立极小struct/zlib样本414/3260/605/1058B，完整可见RGBA（含透明隐藏RGB）与独立预期及Pillow/libtiff一致；锁定开发者FFmpeg四例均exit0且长度正确，但像素全部不一致，不声称FFmpeg等价性、原因未知。参考 `156c30d6f70c150a1ff2c6caf94ef2c2aafb378ab8317d073b755bed86c89ab6`。无运行时外部工具，旧v0.23.0不可变。

## WangImage v0.24.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict576/27零诊断；48测试文件、Source/WBC/native各254（762次真实运行），零失败/跳过/unsupported。汇总凭证 `b3937edd182f871413c5ffd86c31054053cedfcaae165e5499440c37f62c59eb`。仅新增 classic TIFF6 raw/Deflate完整填充tile及可见裁剪，旧strip不变；小样本 Wang/Pillow/libtiff一致，锁定FFmpeg像素不同。无通用TIFF、大文件/设备/性能/外部运行时承诺。稳定源码发行前需独立精确tag安装验证，旧v0.23.0不可变。

## 显式现代 Radiance RGBE 纹理导入（开发源码）

`Image.DecodeRadianceRgbe` 只支持现代分量平面RLE，#?RADIANCE/#?RGBE、单一 FORMAT=32-bit_rle_rgbe、仅注释辅助行和固定 -Y height +X width；可打印LF头含分辨率≤16KiB，最多128行属性，每行≤1024B。宽8..16384、高1..16384，≤4,194,304像素/32MiB输入，逐行四平面精确包长度，分配前校验全部有效负载和尾部，无隐式变换。返回独立紧密交错RGBE8；不支持旧RLE/平直/XYZE/其他方向/曝光、色彩校正、未知属性。

`Image.RadianceRgbeToRgbF32Le` 单独显式转换紧密RGBE至交错RGB float32 LE，≤4,194,304像素/50,331,648B输出。Radiance中点约定 E=0黑，否则(M+0.5)×2^(E−136)，整数精确IEEE位构造，包括次正规数，所有值可精确表示，最高指数126无溢出或舍入。不做tone map、色域、曝光、透明或GPU操作。

官方 Wang1.0.11 Apple ARM64 CWANG=0 strict589/28零诊断，新增4+旧5个Image/transform，每种Source/WBC/native（27次真实运行），凭证 `2bef2eb8272fabaa07e10f98f6fee87874c15bef80021cf29a345c2826bb7d19`。独立155B 8×3和247B 128×1两极小样本，RGBE完整及中点float精确，锁定开发者FFmpeg两例恰好符合独立下端点 M×2^(E−136) 而非中点，约定不同，不声称数值一致。参考 `59b57f36bc37f3ebf1a8efb6aaaa0323194c07c3021726a8185d3e9dbea12c82`。无运行时外部工具/实际纹理上传/渲染器/大文件或性能承诺，旧v0.24不变。

## WangImage v0.25.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict589/28零诊断；49文件，Source/WBC/native各258（774次真实运行），零失败/跳过/unsupported。汇总凭证 `c60967553840a1e60804a9cb440c00cb4bc668deeb9090ea8a252f16cc2eccdc`。仅新增显式现代Radiance RGBE导入和单独选择的精确Radiance中点RGB binary32 LE转换；两个独立极小样本，开发者FFmpeg下端点约定差异已披露。无隐式色彩/曝光、旧版本/通用HDR、GPU/渲染器/设备/大文件/性能/外部运行时承诺。稳定源码发行前需独立精确tag安装验证，旧v0.24.0不可变。

## 显式有界 QOI1.0 无损RGB/RGBA交换（开发源码）

`Image.DecodeQoiRgba8` 与 `Image.EncodeQoiRgba8` 支持六种opcode、mod256差分、64项零初始化cache、初始不透明黑、run1..62，严格14B头/8B尾/像素数/无额外尾部。独立紧密straight RGBA8保留隐藏RGB；channels3/4、colorspace0/1仅描述，channels3输入/输出必须实际不透明；无隐式转换。宽高1..16384，≤4,194,304像素/32MiB输入输出。解码预检后分配；编码确定性RUN→INDEX→DIFF→LUMA→RGB/RGBA，精确双遍规划≤22+5*像素，无回退。严格拒绝相邻同index。参考编码器不以RUN填充cache，解码器记录每个看到的像素，含初始不透明黑run。

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict609/29零诊断，新增5+旧5个Image/transform每种Source/WBC/native（30次真实运行），凭证 `f44fd850d3e62a8dc00b475ba71fc0f92e5a6cdf9715901cda84ef57c47b3f40`。独立tuple/手写包全六opcode、小样本57B/564RGBA、36B/276RGBA、手写39B和初始run cache25B。修正编码器及39B手写包Pillow13/FFmpeg全RGBA一致；独立初始RUN→零表INDEX→index53规范样本Wang/FFmpeg精确第三像素不透明黑，Pillow13第三alpha0（RUN未更新cache），明确记录单例差异，不声称通用等价性。首次开发oracle在编译/测试前失败、原日志保留，只修正编码RUN cache策略，解码不变并添加样本；参考 `3cee1a54dadf983d3eb4d3119a507c10c70b25e7aee764ef4571423f7645874d`。无色域/透明转换、通用损坏兼容、性能/大文件/设备或运行时外部工具承诺。旧v0.25不可变。

## WangImage v0.26.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict609/29零诊断；50文件，Source/WBC/native各263（789次真实运行），零失败/跳过/unsupported。汇总凭证 `d25ea0ce93ec2533fc1e7f5b319b7289b696c966e35b1bfb74befd09b4796824`。仅新增有界QOI1.0无损RGB/RGBA，精确范围、六opcode、确定性双遍、隐藏RGB；极小修正编码与手写包Pillow/FFmpeg全RGBA一致，规范RUN-cache解码样本Wang/FFmpeg一致、Pillow差异明确记录。无通用等价性、隐式色彩/透明转换、性能/大文件/设备/外部运行时承诺。稳定发布前需独立精确tag安装，旧v0.25不可变。

## 显式多分辨率 ICO 指定图像导入（开发源码）

`Image.InspectIcoEntry` 校验 classic ICONDIR type1、1–64项、显式从0起目录index、宽高byte0代表256、≤32MiB、所有payload正长度且目录外两两不重叠（物理排列可不同），只返回目录元数据/PNG或DIB40签名字样，不声称图像校验。未选择未知编码保持opaque；无自动选尺寸/光标/系统图标。

`Image.DecodeIcoEntryRgba8` 只支持选定32bpp/colors0、≤65536像素；嵌入PNG复用唯一既有stock非交错RGBA8解码、目录尺寸精确；DIB40 BI_RGB32正宽/双倍高度、bottom-up BGRA XOR加DWORD-padded MSB-first1bit AND，完整范围精确，biSizeImage为0或精确XOR长度，复用BMP行交换。任何非零存储alpha意味着alpha权威（隐藏RGB保留，仍需完整AND但不应用）；全零alpha按旧AND二值，mask1非黑XOR因依赖目标像素而拒绝。无其他DIB/索引/bitfields/系统绘制或隐式转换。旧BMP/PNG不变。

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict617/30零诊断，新增5+旧26 BMP/PNG/Image每种Source/WBC/native（93次真实运行），凭证 `76007c54d4d33f361b2f23e4ce7e45755c3626d0dd72adbb73b0ad413c78386c`。独立354B三项物理重排，PNG3×2、存储alpha DIB5×2和旧mask9×2，前两完整RGBA Pillow13一致（含隐藏RGB），旧mask Wang与独立规范二值一致而Pillow13全零alpha，明确差异。另859B 256×1 PNG sentinel完整RGBA一致；目录/掩码反转/范围/工作量/尺寸限制检查。参考 `fad8b98312620cbdcab278a3b05401413eebd0cea18007e2db942e1331f868b8`。无实际系统图标、通用兼容、大文件或性能/运行时外部工具承诺，旧0.26不可变。

## WangImage v0.27.0 源码验证

官方 Wang1.0.11 Mac ARM64 CWANG=0 strict617/30零诊断；51文件Source/WBC/native各268（804次真实运行），零失败/跳过/unsupported。汇总凭证 `9fadf743b9084189ccbf27fc88bc1c9b1927734c5128e30b0b01fee700c289f4`。仅新增显式选定ICONDIR type1 PNG/DIB32目录范围和导入，旧BMP/PNG不变；极小独立PNG/存储alpha DIB隐藏RGBA与Pillow13一致，分开的旧二值AND样本Wang与独立精确、Pillow全零alpha差异明确。无通用等价、自动选择、OS/大数据/实际设备/性能/外部运行时承诺。独立tag安装验证后稳定发版，旧v0.26不可变。

## Photoshop PSD v1 存储合成图导入（开发）

显式 `Image.DecodePsdCompositeRgba8(data,maxPixels,maxInputBytes)`，返回独立 top-down RGBA8、alpha255、尺寸及 Channels/Compression。仅PSD1保留6字节为零、8位RGB恰好3通道或灰度恰好1通道；不猜测alpha/辅助通道，无PSB/CMYK/ZIP。颜色模式段必须为空，资源及图层/蒙版段仅校验BE32外部范围后跳过，不解析内容或验证图层一致性/合成图新鲜度。压缩0为精确平面原始数据，压缩1为精确BE16逐通道逐行表，正长度且每行PackBits完整语法（字面/重复/空操作）在最终分配前验证。抽取原有TIFF唯一PackBits包解析权威，仅模块公开修饰改变，旧TIFF路径及拒绝码不变。尺寸1..16384，≤4,194,304像素、32MiB输入。无图层编辑/重算/ICC/色域/文件/设备/大数据或性能承诺。

Adobe规范和独立原创微型struct/PackBits开发验证器 `scripts/PsdCompositeReference.py`。六个80/92/48/53/179/50B样本完整RGBA Wang与Pillow13均一致，固定开发FFmpeg前五一致，第六合法-128空操作特例明确拒绝exit69 “Invalid rle char”，不声称通用等价；无运行时外部依赖。官方Wang1.0.11 Mac ARM64 CWANG=0 strict622/32零诊断，新增8+旧TIFF/Image70项每种Source/WBC/native（234次真实运行），零失败/跳过/unsupported。凭证 `4fee816dec993fbaf5c8c73bf25e6f72138b7a76f9580d1bec14d52333bdf854`，独立参考 `a5cb09d0dacd422de01b39114430abaeee5a71a56c70e55215b6563d96d4f361`。旧v0.27不可变。

## WangImage v0.28.0 源码验证

官方Wang1.0.11 Mac ARM64 CWANG=0 strict622/32零诊断，52文件Source/WBC/native各276（828次真实运行），零失败/跳过/unsupported；88个源码/测试文件及lock/toolchain不变。汇总凭证 `41fe1d6342cd05d9b5ea44fd4272fdcf601a9d2ffddc739ee86df37466cb0442`。仅新增显式PSD1存储合成RGB8三平面/Gray8单平面raw/PackBits导入，alpha255，元数据仅范围校验；共享唯一旧TIFF PackBits语法和回归精确。六微型样本Pillow13完整RGBA一致，固定开发FFmpeg前五一致，合法-128空操作特例拒绝单列。无通用等价/图层重算/ICC/设备/大数据/性能/外部运行时承诺。独立tag安装验证后发版，旧v0.27不可变。

## 可复用静态 RGBA8 CPU 合成画布（开发）

`Image.NewRgba8CompositeCanvas(w,h,initial,solid,zeroPolicy,colorSpace,maxPixels,maxPaintPixels,maxStamps)` 独立拥有top-down straight RGBA8，solid=true精确单色4字节，否则精确完整RGBA8底图。`Stamp(raw,w,h,x,y,blend)` 精确叠图、signed位置通过64位安全裁剪，SOURCE=0/OVER=1，返回实际交集与Touched；完全离屏成功仅计一次stamp，交集和触及像素为0。StampCount/PaintedPixels为已接受计数，调用原唯一PaintPixel之前检查剩余触及像素预算及次数，即使透明无视觉变化也计入触及像素。每图≤4,194,304像素，每边1..16384，累计触及0..2,000,000,000、次数1..65536；不保留叠图、不逐次全图复制。Snapshot(maxBytes)按需独立复制≤16MiB，不改变状态；构造/快照不计入stamp预算。Close后拒绝新操作，旧快照仍独立。显式zeroPolicy0保留目标隐藏RGB、1双零alpha OVER清零，SOURCE原样；色彩0码值、1共享ImageColor确定性sRGB-linear。静态与动画模式互斥，原APNG/WebP Apply/处置规则不变。

独立原创Python Fraction公式及Decimal sRGB数值参考，全部256个Q16表项一致；五组极小逐步像素样本含隐藏alpha、signed极值/离屏裁剪、重复合成码值05b565c0→02df74e0 vs linear06d66dc0→03ef78e0、上限拒绝重试/关闭/独立所有权。无GPU渲染、图集排版、性能、零拷贝、文件或色彩管理承诺。官方Wang1.0.11 Mac ARM64 CWANG=0 strict630/32零诊断，新增公开7+内部模式互斥1+旧APNG/WebP/Image/Transform78，每种Source/WBC/native（258次真实运行）。凭证 `08b07c6e489ea48574ef4792547228ab8f95688b6f4243f56613f7bdf9a56bbf`；参考 `c6f69966243983e65200aa5e024b4a5d10f2b7770c884ede7d02378fa946216b`。旧v0.28不可变。

## WangImage v0.29.0 源码验证

官方Wang1.0.11 Mac ARM64 CWANG=0 strict630/32零诊断，54文件Source/WBC/native各284（852次真实运行），零失败/跳过/unsupported；90源码/测试文件及lock/toolchain不变。汇总凭证 `5f099e4d3f07b4a58c38c7f84f0ceb1c90cbb7d38e7b1e90edc085925e4101de`。仅新增显式可复用静态裁剪RGBA8合成画布，累计触及/次数上限，复用唯一PaintPixel/ImageColor，静态与动画互斥且原Apply/处置保持。极小Fraction/Decimal逐次精确码值/linear和隐藏alpha，256项sRGB Q16一致，按需独立快照及拒绝重试。无图集排版/GPU/性能/大数据/设备/零拷贝。独立tag安装验证后发版，旧v0.28不可变。

## OpenEXR v2 有界扫描线原始样本导入（开发）

`Image.DecodeOpenExrChannelBits(data,maxPixels,maxInputBytes,maxOutputBytes,maxChunks,maxChunkWork,maxTotalWork)` 返回独立top-down RGB或RGBA交错小端原始样本位、尺寸/Channels/SampleType（1 HALF16、2 FLOAT32）/Compression（0 raw、2 ZIPS、3 ZIP），不转换IEEE754或解释alpha关联、色彩、显示。明确v2 flags0单part increasing-Y、B/G/R或A/B/G/R排序、统一类型和采样1、零起点相同data/displayWindow、默认屏幕/纵横比。名称≤31、最多64属性/64KiB头，重复拒绝，额外属性仅校验外部范围而非解析，part/tile等拒绝。精确有序连续64位偏移（有限输入高32为0）、行块1或16及最后短块，完整范围/输出/工作量在分配前检查。ZIPS/ZIP等长按规范为原始数据，小于则唯一既有stock Zlib精确解码、字节预测模256及奇偶直接交错，无隐式fallback。每边1..16384、≤4M像素/32MiB输入/64MiB输出/最多16384块，工作量保守计数非时间。无multipart/deep/tile/混合样本类型/子采样/PIZ/DWA/色彩/GPU/物理大图承诺。

独立struct/zlib五个419/427/386/421/363B微型样本原始位完全一致，HALF有符号零、亚正常、Inf/NaN位不转换；ZIP16完整块23B对原始288及最后存储18B，ZIPS两块32/26B对原始512各。固定开发FFmpeg两个有限FLOAT32样本原生转换平面完全一致；HALF明确float输出差异，另对两个旧有限样本做独立位/行/ZIP诊断（`9a7abd1eaf1706d9bee6f7e46f440f0875ccf9a791afaa767d1d071e4ff7f453`）：手工IEEE754 widening与Python struct一致，FFmpeg原生gbrpf16le完整36/306B均精确，显式请求gbrpf32le则14/18及105/153样本不同，例如−0.25→0、4→1、0.5→0.49988556，原先输出SHA复现。仅开发工具转换路径差异，不声称一般原因/广泛等价，产品不转换；非有限位样本不作外部数值比较。官方Wang1.0.11 Mac ARM64 CWANG=0 strict638/33零诊断，新增7+旧Image2每种Source/WBC/native（27次真实运行），29错误控制及预算/重试/独立所有权。凭证 `01098203af702908e4578ec8b4b9acc4fadbba228bd224e4c4a4551ab8e0e9de`，独立参考 `c7262de89a301e16018e9f3c20134128aa5d5c2d27da676315c64a934d498a78`；诊断未重复Wang运行。无外部运行时依赖，旧v0.29不可变。

## WangImage v0.30.0 源码验证

官方Wang1.0.11 Mac ARM64 CWANG=0 strict638/33零诊断，55文件Source/WBC/native各291（873次真实运行），零失败/跳过/unsupported；92源码/测试、toolchain/lock不变。汇总凭证 `0dee6696fc8fced79a93a65df8ab6ee4b94514cde8756f9cd000ae428408b995`。仅显式OpenEXR2单part increasing-Y扫描线raw/ZIPS/ZIP，统一HALF/FLOAT RGB(A)原始位，属性/偏移/块/工作量与唯一stock Zlib有界。五微型独立位样本完全一致；固定开发FFmpeg原生HALF36/306B精确、两个有限FLOAT精确，显式HALF float转换14/18及105/153差异单列。不声称一般原因或产品转换。无通用EXR/色彩/alpha/GPU/大数据/设备/性能/外部运行时。独立tag安装验证后正式发版，旧v0.29不可变。

## 有界 DDS 压缩纹理 mip 导入（开发）

`Image.InspectDds(data,index,maxInputBytes,maxMipLevels)` 返回精确文件与指定 mip 元数据，Data 为空；`Image.ReadDdsMip(data,index,maxInputBytes,maxMipLevels,maxOutputBytes)` 返回同一元数据及独立复制的原始压缩块。显式零起始索引，完整文件及每级范围先检查，不自动选级或保留输入。原始 FourCc 为小端数字；旧 DXT1/3/5 保留原码、DxgiFormat=0、AlphaMode=-1（未声明）。DX10 保留准确 DXGI 71/72 BC1、74/75 BC2、77/78 BC3、80/81 BC4 UNORM/SNORM、83/84 BC5 UNORM/SNORM、98/99 BC7 UNORM/sRGB 和 alpha mode0..4。无格式、色彩或 alpha 转换。

严格规范化小端 124+32 header、保留字段为0、压缩线性长度准确、单层单面2D 无深度；单级无 mip flag 且 count0/1，多级2..14 使用规范化 flags/caps，每级 ceil(w/4)*ceil(h/4)*块8/16B，向下取整减半至1，不重复1×1。允许不完整 mip chain 但文件精确结束；拒绝数组/立方体/体积/typeless/未知 FourCC/DXT2/4/BC6H/非压缩。尺寸1..8192、输入含头≤64MiB、mip≤14、选定输出≤64MiB。无块解码/验证、GPU 上传、性能、大数据实测。复用游戏已有 BC 编解码职责，不重复实现。

独立原创 Python struct 15 个微型容器、51 拒绝（含8192²仅头，未分配假数据）、精确块、7×5→3×2→1×1偏移128/160/168及长度32/8/8。四个真实合成 BC1/2/3/7 fixture 的 Pillow13 完整 RGBA 一致；开发 FFmpeg 前3一致，BC7 DXGI98 显式不支持（exit69，0字节）；其余 typed 格式仅不透明块存储见证。官方 Wang1.0.11 Apple ARM64 CWANG=0 strict647/34 零诊断，新增17+原 Image2 各 Source/WBC/native（57实际），receipt `556af8650ce16b1b59b1491fcff2bc37bc691529bc9847b7122b4560dffcdd0b`，独立参考 `a86aabbbdfc1f22112c90f9054397a4f0b9cec5d9b9d95568fea304ec4ff4d8c`。无外部运行时依赖；旧 v0.30 不变。

## WangImage v0.31.0 精确源码验证

官方 Wang1.0.11 Apple ARM64 CWANG=0 strict647/34 零诊断；56文件各308 Source/WBC/native（924实际），94源码测试闭包、lock/toolchain不变，aggregate `6aa3a66b844987f22e0ebf67eea32485d4923d6371b08aafcbd8577e784c3509`。仅显式 DDS 单层2D 压缩纹理 mip 导入，原始元数据/压缩块、全文件范围先验检查再独立选级复制。15微型容器、51负例，Pillow13四真实合成块预览精确，开发FFmpeg前三精确、BC7 DXGI98拒绝。无块解码/验证/GPU/物理/大数据/性能/外部运行时依赖。独立精确标签安装验证另计；原0.30不变。

## 有界 KTX1 指定 mip 直接导入（开发）

`Image.InspectKtx1(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes)` 返回指定 mip 精确元数据（Data为空），`ReadKtx1Mip(data,index,maxInputBytes,maxMipLevels,maxMetadataBytes,maxOutputBytes)` 返回同一元数据及独立原始字节。显式零起始索引，全文件所有级 extent 先验检查，不自动选级。兼容 KTX1 大小端头部/每级 imageSize；支持单面单层2D，明确 mip1..14，不支持 array/cube/depth/mip0 自动生成。精确 GL compressed BC1 RGB/RGBA、BC2/3、BC7、ETC2 RGB8/ punchthrough/RGBA8 EAC、ASTC4×4 及相应 sRGB，或 tight RGBA8/SRGB8_ALPHA8 GL_UNSIGNED_BYTE，typeSize1 原字节保留含透明像素隐藏 RGB，无色彩/alpha 转换。共享 DDS 相同 ceil4×4/floor-halved 几何，旧 DDS 实际回归不变；每级精确 imageSize/EOF，尺寸≤8192、输入/选定输出≤64MiB，metadata≤64KiB/64个不同 ASCII key（1..63），零填充、未知 vendor value 仅按 extent 跳过，保留 KTX/ktx keys 除唯一精确 orientation S=r,T=d/u（可无末尾NUL）均拒绝。未声明 orientation 返回空字符串，不翻转。无 KTX2/Basis/转码/块内容验证/GPU/设备/运行时外部程序。

独立 Python struct 20微型 LE/BE 容器（18个压缩块存储不透明见证+2个原始 RGBA）、40拒绝（含虚拟仅头）；7×5→3×2→1×1 共152B 偏移96/132/144、长度32/8/8。已有引擎 writer 采用 orientation count22 且末尾无NUL，规范明确不得要求 value NUL，亦测试标准23。实际当前公开 writer c20a8831 / TexturePack3147a8cf 的12文件精确独立获取，官方 Linux strict 在四个小写 import alias 处 E_MODULE_ALIAS_CASE，未运行 writer；5个拟定真实 writer 见证明确暂停，保留原拒绝 `4693d04e15eb69579266a2d70925407f5f8a4bb3b2e58c6bd662a085b5130ad1`、诊断 `798bc4f5f27862b9232ad5dfbbf3fb647e23815c114f33d24dc1b0338d504865`，不声称引擎实际输出通过或已解码块。

实际官方 Wang1.0.11 Linux x64 stock musl CWANG=0 strict656/36 零诊断，新增22+原 DDS17/Image2 各 Source/WBC/native（123实际），affected `c58eea42b3b23df4f8553d69ebf2dc59d4a57ebf517dbd216e9a3e76e1c48fc5`，独立 `548c4ce390f4154ef149d00322260d286af4bab2a4dc6fe6ada7f326d35b7099`，综合证据 `4e132cd406eb964d64d1ac2918b6a5ad953c07b32aa1784172ef7f6d06290b88`。不声称 Mac/全平台/物理/大数据/性能。旧 v0.31 不变。

## WangImage v0.32.0 精确源码验证

官方 Wang1.0.11 Linux x64 stock musl CWANG=0 strict656/36 零诊断，57文件各330 Source/WBC/native（实际990，无失败/跳过/不支持），97源码/测试文件精确及工具链/lock不变。aggregate `68049e7c82cf692aa54cb2a1648f23993caaa167aad31be32358d6b88f7fca9b`，Linux wrapper `bc96a42a6c93e5f99a6767963b65766680f7dbab29182fe0bb0730298b4c8800`。仅明确 KTX1 单2D选定压缩块/原始RGBA8 mip、精确原始字节与类型元数据、大小端头部及 orientation 不翻转；20微型独立容器与40拒绝。保留当前准确引擎 writer 的严格 alias 拒绝，5个拟定 writer 见证暂停且未运行。不声称块解码/验证、转码/KTX2/Basis/GPU/设备/大数据/性能/全平台或运行时外部工具。独立精确tag consumer另验；旧v0.31不变。

## 有界 KTX2 直接选定 mip 导入（开发）

`Image.InspectKtx2` / `Image.ReadKtx2Mip` 显式零起始 mip 索引，单2D面/层、无depth/supercompression、typeSize1，返回精确 VkFormat/尺寸/偏移/长度/BlockBytes（raw=0）与 orientation；读接口返回独立原始选定字节，检查完整文件才复制，不翻转/色彩/alpha 转换。仅 Vulkan 37/43 raw RGBA8、131–138 BC1 RGB/RGBA/BC2/3、145/146 BC7、147–152 ETC2 RGB/punchthrough/RGBA EAC、157/158 ASTC4×4 UNORM/sRGB 精确枚举。80B LE header +24B index，uint64 受限高字为零，规范明确 canonical DFD basic v2（BT709、linear/sRGB、straight、精确 sample/block/plane 字段），不支持其他有效变体。KVD≤64KiB/64个有序不同 ASCII key≤63、值 opaque、严格零填充；保留 KTX/ktx key 仅接受唯一 NUL 结尾 `KTXorientation` rd/ru，未声明返回空字符串，不支持其他保留 key 包括 KTXwriter。无 SGD，index 最大级在前、物理最小级在前、对齐4/8/16和零pad、NONE 下长度与未压缩长度相同、精确 EOF；尺寸≤8192/输入输出≤64MiB/mip1..14，旧 DDS/KTX1 共享几何不变。无 Basis/超压缩/解码/转码/引擎/GPU/设备/glTF完整/运行时外部程序。

独立 Python struct 数值 DFD oracle `scripts/KtxTwoReference.py`，20微型格式（18个不透明存储块+2原始RGBA含隐藏色）及59拒绝含虚拟仅头；BC1 7×5→3×2→1×1 共248B，逻辑偏移216/208/200、长度32/8/8。raw3×2→1×1 共288B 偏移264/260、长度24/4。非实际 dfdutils 二进制/第三方解码或引擎 writer。官方 Wang1.0.11 Linux x64 stock musl CWANG=0 strict665/37 零诊断，新22+旧KTX1 22/DDS17/Image2 各 Source/WBC/native（实际189），99源码/测试精确。receipt `b017ec62b9aa2a383951504030a5117eb81a6f69b8d6f31ee76008ae3070c7b0`，reference `7097964c1ebda575d40280f8fd6e4559892e20de6a69601d1e9b15185fe2fb52`。旧v0.32不变，不声称大数据/物理/性能/广泛兼容。

## WangImage v0.33.0 精确受影响范围验证（源码发布候选）

官方 Wang1.0.11 Linux x64 stock musl CWANG=0 strict665/37 零诊断；4个受影响文件63各 Source/WBC/native（实际189，无失败/跳过/不支持），99源码/测试精确，依赖lock/工具链不变。affected receipt `b017ec62b9aa2a383951504030a5117eb81a6f69b8d6f31ee76008ae3070c7b0`。仅 canonical 直接 KTX2 typed 2D选定 mip、数值 basic DFD、有界有序metadata/orientation不翻转、完整index与物理mip对齐/extent检查后取原始RGBA8或不透明4×4压缩块；20微型独立数值见证、59拒绝。无实际引擎writer、外部dfdutils二进制/块解码、Basis/超压缩/转码/GPU/设备/物理/大数据/性能/通用覆盖主张。旧KTX1/DDS/Image受影响用例不变并实际通过。先前v0.32另行完整Linux x64 57文件330各3（990实际），原97源码/测试96不变，一个Image facade变动及2新文件；未受影响54文件289测试仅精确不变库存，不重跑、不表示新全量。当前58文件352测试为库存非全通过数量。独立精确tag marker另验，旧v0.32不变。

## 显式平坦 Radiance RGBE 纹理导入（开发源码）

`Image.DecodeRadianceRgbeFlat(data,maxPixels,maxInputBytes)` 仅处理完整、有限、无压缩交错 RGBE 栅格，复用原严格可打印 LF 头、FORMAT、注释、`-Y height +X width` 及16 KiB头部限制；宽高1..16384，最多4,194,304像素/32 MiB输入，精确 width×height×4 字节且无尾随数据。输出分配前拒绝任意旧式 `1,1,1,n` 重复标记；宽度≥8时拒绝任意行首 `2,2,<128,...` 现代RLE前缀（即使编码宽度不符）。不自动回退或解码旧重复；原 `DecodeRadianceRgbe` 仍为宽度≥8 的现代RLE原接口和错误行为。保留原RGBE字节，含 E=0 隐藏分量，返回独立数据；不声称色调映射、曝光、朝向/色彩变换、GPU/设备、通用HDR或外部运行时。原显式 Float32中点转换不变。

实际限定验收：正式Wang 1.1.0 Mac ARM64，CWANG=0、空 PATH、单worker，入口严格所有权通过799函数/40模块/112结构体，零诊断。4个新增合成用例 + 3个直接受共享头影响的原现代用例（Mixed、PacketBoundary、StrictRefusals），Source/WBC/native各7/7，共21次实际通过，无失败、跳过或不支持，成功步骤stderr全空。精确39文件/422,140字节本地闭包，临时路径引用锁定ByteCodec e5fda831，自有临时目录已清理。未重复其他历史测试、未验安装消费者/Kiri/其他平台/设备或吞吐；现有发布引用及manifest/lock/toolchain不变。

## 连续压缩静态 PNG

每个工作线程创建一个 `Image.NewPngCompressor()`，按顺序调用
`Encode(rgba, width, height, maxPixels, maxOutputBytes, maxWork)`。参数、
预算和输出与 `Image.EncodePngCompressedRgba8` 一致。每份结果独立保存，
后续调用不会覆盖。工作区保留 256 KiB 字典以及已申请的最大过滤和压缩缓冲区，
下次传入较小预算时仍按新预算检查。同一个工作区不能并发调用。
