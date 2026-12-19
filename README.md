# DaVinci Resolve · Camera Raw DCTL

## 创作初心

我在达芬奇里调视频时，经常会冒出一个念头：“要是能像在 PS 里修照片那样调这段画面就好了。”

达芬奇的高光、阴影和几组色轮，我一直用得不太顺手。比如拍了一段逆光的人像，窗外的亮度刚刚好，我只想把脸再提亮一点。来回调了几次，脸是亮了，窗外那点好看的光也跟着变了。

换到 Photoshop 的 Camera Raw 里，我就很喜欢那几根滑块的手感。提一点阴影，压一点高光，再到混色器里把肤色里的橙色收一点。每拉一下，画面的变化都和我心里想的很接近。

后来我就想，既然修照片时用得这么顺手，为什么不把这套操作搬到达芬奇里？于是有了这三个 DCTL。我想把自己在 Photoshop 和 Lightroom 里用惯的曝光、混色和色彩分级方式，也带到视频调色里。

## 下载与安装包

适用于 **DaVinci Resolve Studio 21**。三个 DCTL 可以单独使用，也可以串联在不同节点上。无需安装 Python、Rust 或其他插件。

**[下载 macOS 安装包](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v1.0.1/Camera-Raw-DCTL-1.0.1-macOS.pkg)** · **[下载手动安装 ZIP](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v1.0.1/Camera-Raw-DCTL-1.0.1.zip)** · [版本说明与 SHA-256 校验值](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/tag/v1.0.1)

已在 macOS、Apple Silicon M1 Pro、Metal 和 Resolve Studio 21.1.1 上测试。其他平台及 Resolve 免费版尚未验证。

| 在 Resolve 中选择 | 能做什么 | 所在目录 |
|---|---|---|
| **RM Camera Raw Basic Tone 2** | 曝光、对比度、高光、阴影、白色、黑色 | [RM_Basic_Tone_2](RM_Basic_Tone_2/) |
| **RM HSL Color Mixer** | 分别调整红、橙、黄、绿、青、蓝、紫、洋红的色相、饱和度和明亮度 | [RAWmakase](RAWmakase/) |
| **RM Color Grading** | 为阴影、中间调、高光和全局染色，调整区域混合与平衡 | [RAWmakase](RAWmakase/) |

## 安装

两种方式任选一种。ZIP 根目录附有 `README.md`，macOS 安装器的“自述”页面也可以阅读这份说明。更新前请先备份 LUT 目录里的同名文件夹，尤其是自己修改过的文件。安装包会更新同路径的文件。

### macOS 安装包

1. 保存项目并退出 Resolve。双击下载的 `.pkg`，按系统提示完成安装。写入系统 LUT 文件夹需要管理员授权。
2. 重新打开 Resolve，到调色页加载工具。若列表未刷新，按下方手动安装的第 3 步操作。

本版本的安装包未经 Apple 签名和公证。若 macOS 阻止打开，请使用 ZIP 手动安装。

### 手动安装 ZIP

1. 解压 ZIP。在 Resolve 的 **项目设置 → 色彩管理 → 查找表** 中点击 **打开 LUT 文件夹**。
2. 把解压出的 **RAWmakase** 和 **RM_Basic_Tone_2** 两个文件夹整个复制进去。保留各自的 `.h` 数据文件与许可声明。只使用基础影调时，复制第二个文件夹即可。
3. 回到项目设置，点击 **更新列表**。若仍未出现，保存项目并重启 Resolve。

安装后的 macOS 默认目录结构如下。

```text
/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT/
├── RAWmakase/
│   ├── RM HSL Color Mixer.dctl
│   ├── RM Color Grading.dctl
│   ├── RMColor.h
│   ├── RMMixerData.h
│   ├── RMGradeData.h
│   └── LICENSE.txt
└── RM_Basic_Tone_2/
    ├── RM Camera Raw Basic Tone 2.dctl
    ├── RMColor.h
    ├── RMBasicData.h
    ├── RMGuide.h
    ├── RMLocalData.h
    ├── RMPeaks.h
    ├── LICENSE.txt
    └── Adobe-DNG-SDK.txt
```

## 第一次使用

在调色页新建串行节点，从 **效果** 面板搜索 **DCTL**，把 Resolve FX 的 DCTL 效果拖到节点上，再在效果设置里选择上表中的工具。每个工具使用一个节点，这样可以独立调整和旁路。

**先选 Input and Output。** 这个菜单应与当前节点实际收到的色域和亮度编码一致。三个工具默认都选 Rec.709 Gamma 2.4，输出格式跟随输入。

### S-Log3 → LogC3 → Rec.709

| 节点 | 设置 |
|---|---|
| 01 · 输入转换 | 用色彩空间转换（CST）将素材实际拍摄色域 S-Gamut3.Cine 或 S-Gamut3 与 S-Log3 转为 ARRI Wide Gamut 3、LogC3 EI800。 |
| 02 · Basic Tone 2 | 选 `AWG3 LogC3 EI800 Relative`，调整主体亮度和明暗层次，保留后续输出转换的高光处理。 |
| 03 · 输出转换 | 用 CST 或匹配输入的胶片 LUT 转到 Rec.709 Gamma 2.4。若 LUT 已完成输出转换，避免重复转换。 |
| 04 · HSL Color Mixer | 选 `Rec709 Gamma 2.4`，微调肤色、天空等局部颜色。 |
| 05 · Color Grading | 选 `Rec709 Gamma 2.4`，调整冷暖关系与整体色调。 |

使用自动色彩管理时，按节点实际收到的信号选择格式，避免重复转换。三个工具都不能直接输入 S-Log3 或 LogC4。

### 已经是 Rec.709 Gamma 2.4 的素材

按 **Basic Tone 2 → HSL Color Mixer → Color Grading** 的顺序串联，三个节点都保持默认格式。若只需要调颜色，可跳过基础影调。

| 格式 | Basic Tone 2 | HSL 和 Color Grading |
|---|---|---|
| Rec.709 Gamma 2.4 | `Rec709 Gamma 2.4` | `Rec709 Gamma 2.4` |
| ARRI Wide Gamut 3 / LogC3 EI800 | `AWG3 LogC3 EI800 Relative` | `AWG3 LogC3 EI800` |
| DaVinci Wide Gamut / Intermediate | 无直接输入模式 | `DWG Intermediate` |
| 线性 ProPhoto D50 | `Linear ProPhoto S3 Reference`，仅供数值测试 | `Linear ProPhoto D50` |

## 调整示例

- **逆光人像**　从 Basic Tone 2 的 Highlights −35、Shadows +25 开始，再用 Exposure 调整面部亮度，用 Whites 和 Blacks 定亮端和黑位。曝光范围为 ±5 档，其余五项为 ±100。六项归零时直接返回输入。
- **橙色偏浓**　先在 HSL Color Mixer 把 Orange Saturation 调到 −10，再根据肤色调整 Orange Luminance。每个颜色的三个滑块范围均为 ±100。
- **冷阴影、暖高光**　在 Color Grading 中试用 Shadows Hue 220、Saturation 8，Highlights Hue 40、Saturation 6。Blending 控制各区重叠程度，Balance 负值偏向阴影，正值偏向高光。饱和度为零时，单独改变色相不会产生染色。

## 性能与限制

Basic Tone 2 的高光和阴影会参考画面整体与周围像素，采用 RAWmakase 空间算法的近似实现。快速摇镜、强反差边缘和大片过曝区域可能出现亮度波动或光晕。前级已裁掉的高光细节无法恢复。线性参考模式离开零点会带入默认影调，常规视频调色建议使用 LogC3 或 709 模式。

M1 Pro 上用 3840×2160、25 fps 的 H.264 动态测试片，在 Fusion 页关闭代理，单独加载 Basic Tone 2。高光 −65、阴影 +55 时，LogC3 约 **13.2–13.5 fps**，709 约 **8.4–8.5 fps**。同场景旁路约 19.5–20.1 fps。数据为播放头速度，未计入额外 CST、胶片 LUT 或其他两个工具。建议给较慢的节点开启缓存。高光和阴影均归零时会跳过邻域采样。

## 常见问题

- **菜单中找不到工具**　确认添加了 Resolve FX 的 DCTL 效果，并更新 LUT 列表。
- **报错找不到头文件**　检查两个文件夹内各自的 `RMColor.h` 和数据表是否完整，文件名与大小写须保持一致。
- **画面突然变灰或过亮**　核对输入格式和节点位置，尤其检查是否把 LogC3 当作 709，或进行了两次输出转换。
- **卸载或回退**　保存项目后退出 Resolve，将本次安装的两个工具文件夹移出 LUT 目录，按需恢复备份，再更新列表。依赖这些 DCTL 的历史项目需要相同路径的文件。

## 来源与许可

基于 [RAWmakase · aad871d0](https://github.com/pch/rawmakase/tree/aad871d09cef1e3308afa733aee3f83b093701c0) 的独立移植。与 Adobe Camera Raw 的结果可能有差异。本项目由社区独立维护。

分发时请保留 [色彩工具 MIT 许可](RAWmakase/LICENSE.txt)、[基础影调 MIT 许可](RM_Basic_Tone_2/LICENSE.txt) 和 [Adobe DNG SDK 声明](RM_Basic_Tone_2/Adobe-DNG-SDK.txt)。
