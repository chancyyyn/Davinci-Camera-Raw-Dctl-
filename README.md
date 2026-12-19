# DaVinci Resolve · Camera Raw DCTL 2.0.0

适用于 **DaVinci Resolve Studio 21**。五个独立 DCTL，包含基本、曲线、HSL 混色器、颜色分级和校准。

**[下载 macOS 安装包](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Camera-Raw-DCTL-2.0.0-macOS.pkg)** · **[下载手动安装 ZIP](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Camera-Raw-DCTL-2.0.0.zip)** · [查看全部文件和校验值](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/tag/v2.0.0)

[下载画面对比页](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Resolve-Compare.html) · [下载 Resolve 导出静帧](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/releases/download/v2.0.0/Resolve-verified-frames.zip) · [查看实测报告](https://github.com/chancyyyn/Davinci-Camera-Raw-Dctl-/blob/v2.0.0/REPORT.md)

对比页下载后用浏览器打开，选择调整项目，拖动分界线即可查看原图和效果。安装只需选择上方的 PKG 或手动安装 ZIP。升级时请保留旧工程用到的旧版节点文件。

## 创作初心

我在达芬奇里调视频时，经常会冒出一个念头：“要是能像在 PS 里修照片那样调这段画面就好了。”

达芬奇的高光、阴影和几组色轮，我一直用得不太顺手。比如拍了一段逆光的人像，窗外的亮度刚刚好，我只想把脸再提亮一点。来回调了几次，脸是亮了，窗外那点好看的光也跟着变了。

换到 Photoshop 的 Camera Raw 里，我就很喜欢那几根滑块的手感。提一点阴影，压一点高光，再到混色器里把肤色里的橙色收一点。每拉一下，画面的变化都和我心里想的很接近。

后来我就想，既然修照片时用得这么顺手，为什么不把这套操作搬到达芬奇里？于是有了这五个 DCTL。我想把自己在 Photoshop 和 Lightroom 里用惯的曝光、混色和色彩分级方式，也带到视频调色里。

## 装好后先试一下

适用于 macOS、Apple Silicon、Metal 和 DaVinci Resolve Studio 21。五个效果可以单独用。想先试手感，给一段逆光人像加一个串行节点，把效果库里的 **DCTL** 拖上去，选择 **RM_Camera_Raw_v2 → RM Camera Raw Basic**。先选对输入格式，再试阴影 +25、高光 −30、自然饱和度 +15。按 ⌘D 比较节点开关的区别。

| 选择的 DCTL | 可以调什么 | 怎么用 |
|---|---|---|
| RM Camera Raw Calibration | 校准 | 阴影色调和红绿蓝三原色各自的色相、饱和度。改变一种原色会同时影响多种颜色。 |
| RM Camera Raw Basic | 基本 | 曝光 ±5 EV，其余七项 ±100。依次为对比度、高光、阴影、白色、黑色、自然饱和度和饱和度。 |
| RM Camera Raw Tone Curve | 曲线 | 高光、亮调、暗调、阴影，三个分界点，主曲线、分通道和细化饱和度。 |
| RM HSL Color Mixer | 混色器 | 红、橙、黄、绿、青、蓝、紫、洋红各有色相、饱和度、明亮度。另有取色和定向调整。 |
| RM Color Grading | 颜色分级 | 阴影、中间调、高光、全局各有色相、饱和度、明亮度，另有混合与平衡。先给饱和度一个值，才看得见色相变化。 |

旧版混色器与颜色分级的文件名和新版相同。请按文件夹区分，带 **Target Color** 的是新版混色器。原工程可以继续使用旧版。新节点保持默认值时画面不变。分界点、混合和细化饱和度等辅助值有各自的默认值，无需把所有数字改成 0。

## S-Log3 工作流

建议从下面的节点顺序开始。CST 是达芬奇的色彩空间转换效果。相机的输入色域按拍摄时的设置选择，例如 S-Gamut3.Cine。**Input and Output** 表示这个节点收到和送出的格式，选择它不会替你做前后两个 CST。

1. CST 把 S-Log3 转成 ARRI Wide Gamut 3 / LogC3 EI800。这里保留高光余量，避免提前压到显示范围。
2. 校准 → 基本。都选 **AWG3 LogC3 EI800**，基本面板的名称多了 **Relative**，它会撤掉默认影调响应，给后面的显示转换留出空间。
3. 用输出 CST 或输入匹配的显示 LUT 转为 Rec.709 Gamma 2.4。已经完成显示转换的胶片 LUT 后面，避免再做一次同样的转换。色彩管理工程要核对实际节点空间。
4. 曲线 → 混色器 → 颜色分级。都选 **Rec709 Gamma 2.4**。这样取色比较直观，曲线也更接近色卡验证时的条件。

已经是 Rec.709 Gamma 2.4 的视频，可以按上表顺序串联，全部选 Rec709。Basic 会估算默认渲染前的亮度关系，无法找回已经剪白或压死的细节。五个节点也都能用在 LogC3 转 709 之前，后面的 LUT 会影响看到的颜色。不要直接把 S-Log3 当成 LogC3。

除 Basic 外还有 DWG Intermediate、Linear ProPhoto D50 选项。Basic 的第三项 **Linear ProPhoto S3 Reference** 专供算法对照，使用绝对影调映射。它和其他节点的第三项含义不同。

## 两个容易疑惑的地方

**曲线**　上面的四个区间调整整条曲线，三个 Split 默认是 25、50、75，建议从左到右递增。Point Curve 可选线性、中等对比度、强对比度。RGB Black、Low、Mid、High、White 是输入 0、64、128、192、255 处的纵向偏移，32 处由预设控制。Red、Green、Blue Mid 各调一个通道的中点。Refine Saturation 只调整主曲线带来的饱和度变化。当前提供固定控制点，无法像 LR 那样在图上随意加点和拖动。

**吸管**　在混色器的 Target Color 选取想调的颜色，例如脸上的橙色，再拉下方三个 Target 滑块。它按取样颜色把调整分给相关色段，画面里其他相近颜色也会变。普通 HSL 滑块的数字保持原样，定向调整在内部叠加。单独取色不会改变画面，近灰色样本会被忽略。它不提供 LR 那种在画面上直接拖动的手势。选择器读到的颜色需要和节点输入一致，有后置 LUT 时建议先在 709 节点试。

## 速度与还原范围

4K 调色时，先把高光和阴影保持为 0，可以跳过开销最大的邻域计算。需要两项时可以先开时间线代理预览或缓存节点，最后用原分辨率检查细节。代理会改变参与局部运算的像素，最终效果以全分辨率为准。M1 Pro 的实测中，五个节点连用并启用高光和阴影达不到 4K 25 帧实时播放。

本套基于 [RAWmakase](https://github.com/pch/rawmakase/tree/aad871d09cef1e3308afa733aee3f83b093701c0) 的开源实现和 Camera Raw 18.7 实测数据。视频没有相机原始传感器数据，校准是视频上的模拟。Basic 内部采用固定白点等参考值，并采样当前帧估算局部影调。强逆光、画面亮度突然变化或大幅度调整时，结果会与 Lightroom 有差异。各模块是独立视频节点，无法完全复制 RAW 显影中的合并运算。支持 SDR 调色，未经 HDR 母版验证。

## 安装与保留旧版

- 如果电脑上已经有 RM_Camera_Raw_v2，无需再装。macOS 安装包未签名、未公证。也可以解压手动安装 ZIP。
- 手动安装时，在项目设置里打开 LUT 文件夹，把整个 RM_Camera_Raw_v2 文件夹复制进去，保留所有 .h 和许可文件。macOS 标准目录为 `/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT`。
- 更新 LUT 列表，重新选择 DCTL。列表没刷新时，保存工程后重启 Resolve。旧版 RM_Basic_Tone_2 和 RAWmakase 可以保留。安装包会更新 v2 同名文件，自行修改过的文件请先备份。
- 需要停用时，先检查项目是否还依赖新版，再把 RM_Camera_Raw_v2 整个移出 LUT 目录并刷新。

## 许可

RAWmakase © 2026 RAWmakase contributors，采用 MIT 许可。Adobe DNG SDK 相关数据另附条款。随包保留 LICENSE.txt 和 Adobe-DNG-SDK.txt。本项目为独立移植，与 Adobe、Blackmagic Design 无隶属关系。
