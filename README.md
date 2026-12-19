# DaVinci Camera Raw DCTL

总觉得达芬奇的色轮和滑块不太顺手，更喜欢 PS 和 LR 里的调色手感。于是就做了这组 DCTL，把 PS 和 LR 里常用的调色模块搬到了达芬奇上。

这五个 DCTL 对应 **Photoshop 里的 Adobe Camera Raw（ACR）和 Lightroom（LR）** 中的基本、曲线、混色器、颜色分级和校准面板。它们基于 [RAWmakase](https://github.com/pch/rawmakase/tree/aad871d09cef1e3308afa733aee3f83b093701c0) 的开源算法和 Camera Raw 18.7 的实测数据，尽量让你在 **DaVinci Resolve** 里拉动滑块时，也能得到修照片时熟悉的曝光和色彩变化。

**[下载 macOS 安装包](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Camera-Raw-DCTL-2.0.0-macOS.pkg)** · **[下载手动安装 ZIP](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Camera-Raw-DCTL-2.0.0.zip)** · [v2.0.0 全部文件与校验值](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/tag/v2.0.0) · [English](#english)

想先看看效果？[下载离线对比页](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Resolve-Compare.html)，用浏览器打开，选择一个模块，拖动分界线对比调整前后的画面。也可以直接下载 [20 张 Resolve 导出静帧](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Resolve-verified-frames.zip)。

## 在达芬奇里选哪个 DCTL？

| PS / LR 面板 | Resolve 中的名称 | 可以调什么 |
|---|---|---|
| 基本 · Basic | **RM Camera Raw Basic** | 曝光、对比度、高光、阴影、白色、黑色、自然饱和度、饱和度 |
| 曲线 · Tone Curve | **RM Camera Raw Tone Curve** | 四个明暗区域、三个分界点、RGB 主曲线、分通道曲线、细化饱和度 |
| 混色器 · Color Mixer | **RM HSL Color Mixer** | 八个色段的色相、饱和度和明亮度，支持吸管取色和定向调整 |
| 颜色分级 · Color Grading | **RM Color Grading** | 阴影、中间调、高光、全局，以及混合与平衡 |
| 校准 · Calibration | **RM Camera Raw Calibration** | 阴影色调和红、绿、蓝三原色各自的色相与饱和度 |

每个模块都能单独使用。想组合使用时，每个模块放一个串行节点，方便随时开关对比。所有控件保持默认值时，画面不变。

## 安装与上手

已在 **DaVinci Resolve Studio 21、macOS、Apple Silicon M1 Pro、Metal** 上实测。Windows、Linux、其他 GPU 后端和 Resolve 免费版尚未验证。

- **macOS 安装包**　打开 PKG，按安装器提示操作。安装包未签名、未公证，也可以选择手动安装。
- **手动安装**　解压 ZIP，在 Resolve 的「项目设置 → 色彩管理」中打开 LUT 文件夹，将整个 `RM_Camera_Raw_v2` 文件夹复制进去。请保留所有 `.h` 数据文件和许可文件。

macOS 默认 LUT 目录为 `/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT/`。

安装后更新 LUT 列表。如果还看不到新文件，保存工程后重启 Resolve。旧工程用到的 `RAWmakase` 和 `RM_Basic_Tone_2` 可以保留。新版混色器和颜色分级与旧版同名，请从 **RM_Camera_Raw_v2** 目录里选择。

### 拿一段逆光人像试试

1. 在调色页新建串行节点，从效果库把 **DCTL** 拖到节点上。
2. 选择 **RM_Camera_Raw_v2 → RM Camera Raw Basic**，把 **Input and Output** 设成当前节点的实际输入格式。
3. 先把 **Shadows** 提到 **+25**，观察脸上的暗部。再把 **Highlights** 降到 **−30**，看看窗外的亮部。最后试试 **Vibrance +15**。
4. 在 Mac 上按 **⌘D** 开关当前节点，比较调整前后的人脸、窗外和肤色。

## 五个模块怎么用

### 01 · Basic 基本

**Exposure** 的范围是 −5 到 +5 EV，每 1 EV 代表一档曝光。其余七个滑块的范围都是 −100 到 +100。

| 想调整的部分 | 建议先试 |
|---|---|
| 整体明暗和反差 | Exposure 曝光、Contrast 对比度 |
| 窗外的亮部、背光的人脸 | Highlights 高光、Shadows 阴影 |
| 画面最亮和最暗的位置 | Whites 白色、Blacks 黑色 |
| 让偏淡的颜色更鲜明，或整体增减色彩 | Vibrance 自然饱和度、Saturation 饱和度 |

曝光会联动白点映射和默认黑位响应。高光与阴影还会参考周围像素和当前帧的亮度分布，所以同一组参数在不同镜头上可能有不同的效果。

### 02 · Tone Curve 曲线

- **参数曲线**　用 Highlights、Lights、Darks、Shadows 调整高光、亮调、暗调和阴影。三个 Split 控制区域分界，默认是 25、50、75，建议从小到大排列。
- **点曲线**　Point Curve 提供线性、中等对比度和强对比度三种预设。RGB Black、Low、Mid、High、White 分别调整主曲线在输入值 0、64、128、192、255 处的高度。输入值 32 处由预设控制。
- **分通道**　Red Mid、Green Mid、Blue Mid 分别调整红、绿、蓝通道的中点。Refine Saturation 只控制主曲线带来的饱和度变化。

目前使用固定控制点，暂时不能像在 LR 里那样自由加点和拖动。

### 03 · HSL Color Mixer 混色器

红、橙、黄、绿、青、蓝、紫、洋红八个色段都可以独立调整 Hue（色相）、Saturation（饱和度）和 Luminance（明亮度）。

比如想收一点肤色里的橙色，可以用 **Target Color** 吸管选取脸颊上的颜色，再降低 **Target Saturation**。插件会把调整分配给相关色段，画面中颜色相近的物体也会受影响。只想调人脸时，可以给节点加窗口或蒙版。

单独取色不会改变画面。三个 Target 滑块的效果会叠加到手动 HSL 调整上，原有滑块的数字保持不变。接近灰色的样本会被忽略。目前不支持 LR 在画面上直接拖动的手势。后面接了显示 LUT 时，建议先在转换到 Rec.709 后的节点上试取色。

### 04 · Color Grading 颜色分级

在 Shadows（阴影）、Midtones（中间调）、Highlights（高光）和 Global（全局）中分别设置色相、饱和度和明亮度。想试冷暖分离，可以先给阴影和高光各加一点饱和度，再把阴影偏向蓝色、高光偏向暖色。

**Blending** 控制不同明暗区域之间的过渡，**Balance** 调整阴影和高光各自影响的范围。

### 05 · Calibration 校准

这里有 Shadows Tint（阴影色调），以及 Red、Green、Blue Primary 三原色各自的 Hue 和 Saturation，共七个滑块。

想让天空的蓝色偏青，可以先试 HSL 里的 Blue Hue。想连同肤色、植物和天空一起改变整幅画面的配色，可以试试校准里的 Blue Primary Hue。两者影响的颜色范围不同。

## 色彩空间与节点顺序

**Input and Output 选的是当前节点收到和送出的格式。** 如果项目启用了色彩管理，请以该节点实际工作的色彩空间为准。CST 是 Resolve 的色彩空间转换效果。

### Sony S-Log3 → ARRI LogC3 → Rec.709

| 节点顺序 | 设置 |
|---|---|
| 1 · 输入 CST | 根据拍摄设置选择 Sony 输入色域和 S-Log3，转到 ARRI Wide Gamut 3 / LogC3 EI800，保留高光余量 |
| 2 · Calibration → Basic | 选择 AWG3 LogC3 EI800。Basic 对应的选项带有 Relative 字样，给后续显示转换保留高光空间 |
| 3 · 输出 CST 或显示 LUT | 转到 Rec.709 Gamma 2.4。若胶片 LUT 已经完成显示转换，避免再做一次相同转换 |
| 4 · Tone Curve → HSL Color Mixer → Color Grading | 三个节点都选 Rec709 Gamma 2.4 |

五个模块也可以全部放在 LogC3 转 709 之前。后面的 LUT 会影响最终观感。S-Log3 素材需要先转换到匹配的输入格式。

### 已经是 Rec.709 Gamma 2.4 的视频

所有节点都选 **Rec709 Gamma 2.4**，可以从这个顺序开始。

**Calibration → Basic → Tone Curve → HSL Color Mixer → Color Grading**

Basic 会估算默认渲染前的亮度关系。素材里已经剪白或压死的细节无法恢复。

除 Basic 外，其他四个模块还提供 DWG Intermediate 和 Linear ProPhoto D50。Basic 的 **Linear ProPhoto S3 Reference** 专供算法对照，日常视频调色建议选上面两种工作流之一。

## 还原度与实测

### 与 Camera Raw 18.7 的色卡对照

项目使用 RAWmakase 的实测表和插值算法。下表汇总了 167 组参数设置，每组比较 344 个色块。平均色差 ΔE00 越小，表示测试颜色越接近参考结果。

| 调整项目 | 测试组数 | 平均色差 ΔE00 |
|---|---:|---:|
| 自然饱和度与饱和度 | 9 | 0.478 |
| 参数曲线 | 24 | 0.267 |
| HSL 混色器 | 105 | 0.194 |
| 颜色分级 | 20 | 0.283 |
| 校准 | 9 | 0.707 |

Camera Raw 的参考结果来自 DNG，DCTL 的输入是默认渲染后的色卡。这个差别尤其会影响校准和自然饱和度。表中结果只代表这组色卡。曝光、高光与阴影另用场景数据验证，详见 [完整测试报告](REPORT.md)。

### 4K 播放性能

在 M1 Pro 上使用 3840 × 2160、25 fps 的 H.264 素材，关闭代理，在 Resolve Studio 21 的 Fusion 页面测量播放头速度。旁路约为 **19 fps**。两列使用同一段素材切换处理模式，未加入 CST 或胶片 LUT。

| 调整项目 | Rec.709 | LogC3 |
|---|---:|---:|
| Basic，仅白色 +60 | 18.69 fps | 19.02 fps |
| Basic，仅自然饱和度与饱和度 | 19.27 fps | 17.06 fps |
| Basic，高光和阴影归零，其余六项开启 | 15.93 fps | 14.05 fps |
| Basic，八项开启 | 6.30 fps | 7.52 fps |
| Tone Curve | 18.92 fps | 19.26 fps |
| HSL Color Mixer | 18.91 fps | 20.02 fps |
| Color Grading | 18.12 fps | 17.77 fps |
| Calibration | 19.09 fps | 18.82 fps |
| 五个节点串联，Basic 八项开启 | **4.29 fps** | **4.66 fps** |

**高光和阴影最吃性能。** 两项都为 0 时会跳过邻域计算。需要使用这两项时，建议开启节点缓存或代理预览，最后用原分辨率检查细节。

### 目前的限制

- 视频节点无法读取原始传感器数据。校准采用实测拟合，Basic 使用固定白点等参考值，大幅调整时可能与 RAW 显影有明显差异。
- 高光和阴影采用多尺度采样近似原算法。亮物体进出画面时，其他区域的亮度也可能随之变化。
- 定向取色已验证输入颜色后的调整效果。不同查看器和色彩管理设置下的鼠标取色结果尚未逐一验证。
- 当前主要面向 SDR 工作流，尚未验证 HDR 母版输出。

## 致谢与许可

感谢 [RAWmakase](https://github.com/pch/rawmakase) 提供的开源算法、Camera Raw 实测数据和研究文档。相关代码与数据保留 [MIT 许可](RM_Camera_Raw_v2/LICENSE.txt) 和 [Adobe DNG SDK 声明](RM_Camera_Raw_v2/Adobe-DNG-SDK.txt)。

本项目由个人独立开发，与 Adobe、Blackmagic Design 无官方关联。

---

## English

**DaVinci Camera Raw DCTL** brings five familiar tools from Adobe Camera Raw (ACR) in Photoshop and Adobe Lightroom to DaVinci Resolve Studio 21. Each DCTL runs on its own node, so you can use just one tool or build a complete color grade.

| Camera Raw / Lightroom panel | DCTL controls |
|---|---|
| Basic | Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Vibrance and Saturation |
| Tone Curve | Four parametric regions, three splits, fixed RGB and channel control points, and Refine Saturation |
| Color Mixer | Eight HSL ranges and targeted adjustments with a color picker |
| Color Grading | Shadows, Midtones, Highlights, Global, Blending and Balance |
| Camera Calibration | Shadows Tint and RGB primary hue and saturation |

**[Download for macOS](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Camera-Raw-DCTL-2.0.0-macOS.pkg)** · [Manual install ZIP](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Camera-Raw-DCTL-2.0.0.zip) · [Before and after comparison](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Resolve-Compare.html) · [Technical report in Chinese](REPORT.md)

The macOS installer is unsigned and unnotarized. For manual installation, copy the entire `RM_Camera_Raw_v2` folder into Resolve’s LUT directory, including all `.h` files. Refresh the LUT list, add the DCTL effect to a node and select a tool from that folder.

Match **Input and Output** to the signal at the node. All five tools support Rec.709 Gamma 2.4 and ARRI Wide Gamut 3 / LogC3 EI800. Convert Sony S-Log3 footage before using the LogC3 mode.

The tools use measured Camera Raw responses and algorithms from [RAWmakase](https://github.com/pch/rawmakase/tree/aad871d09cef1e3308afa733aee3f83b093701c0). Video calibration and local tone adjustments approximate RAW processing. Highlights and Shadows are the most demanding controls at 4K. Set both to zero to skip spatial processing, or cache the node when using them.
