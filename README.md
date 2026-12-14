# 水木之间 · 清华园之秋

**Autumn at Tsinghua**　｜　45 镜　·　02:29　·　1920 × 1080　·　24 fps　·　立体声

这是一部从西山晨光走到主楼日暮的清华园三维短片。校园按米制坐标重建。建筑细部、室内陈设和人物活动包含艺术推演。作品为独立创作，不能用于测绘或导航。

[创作提示词](PROMPTS.md)　·　[逐镜剪辑表](film/paperedit.csv)　·　[制作与素材署名](CREDITS.md)　·　[场景及声音源包](https://github.com/FangWHao/Shuimu-Tsinghua/releases/tag/sources-v1)

## 从这里开始

Git 管理镜头脚本、布光、材质、字幕、调色和剪辑参数。大型 Blender 场景及声音分轨在同一仓库的 Releases 中。只下载 GitHub 的 Source code ZIP 不会取得这些源包。下列脚本会按需下载、校验并还原文件，无需 Git LFS。

制作环境为 Windows 11 x64、Blender 5.3.1、Python 3.11 和 NVIDIA OptiX。使用 Windows 自带的宋体、楷体和 Times New Roman 字体，部分中文字体需启用简体中文补充字体。FFmpeg 由 imageio-ffmpeg 提供，制作时使用 9.0.2。建议使用本地 SSD 并预留 70 GiB。

在 PowerShell 中运行

```powershell
git clone https://github.com/FangWHao/Shuimu-Tsinghua.git
Set-Location Shuimu-Tsinghua
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe fetch.py
.\.venv\Scripts\python.exe fetch.py --verify
```

打开 `Tsinghua.blend` 即可浏览合并的校园场景。主工程剪辑器的 MP4 和 WAV 链接指向本地渲染输出，首次出片前这些链接为空。完整再渲染使用 36 个保留了逐镜调整的源场景，由脚本重建镜头中的新增对象、材质和动态效果。

只想看一个镜头时，可以跳过上面的两条 fetch 命令。以下命令会自动补齐机械工程馆所需的场景，按原采样渲染中间一帧，写到 `build/samples/native/M01.mp4`，并保留未调色的 PNG。

```powershell
.\.venv\Scripts\python.exe film.py --native --shot M01 --sample --keep-frames
```

## 重渲全片

**原片后期**　先自行准备 [Visual Enhancer 28](https://github.com/Merserk/dlss5-visual-enhancer/releases)，将下面的路径换成本机便携版 CLI 地址。该第三方程序及其运行库不随工程分发，也不会自动下载或启动。仅在信任来源、核验程序并确认显卡支持后选用此模式。制作机的 VE_CLI.exe SHA-256 为 `5ff9788c7a2e85bd65dd5bcd30c6604f3192850e3dabeff40486ebcea9036e5d`。

```powershell
.\.venv\Scripts\python.exe film.py --ve "C:\Tools\VE28\VE_CLI.exe"
```

原片首镜以 3840 × 2160 拍摄并用 Spline36 缩至 1080p，其余为原生 1080p。每镜以 16 位 RGB 无损传递，进行等尺寸神经渲染 B、强度 0.32，再按镜头应用 3D LUT、印入字卡并编码 AVC。没有使用插帧。显卡、驱动和软件版本会影响像素结果。

**纯 Cycles 版**　运行下面的命令可跳过神经处理，保留完整时长、运镜、调色、字幕与混音。两版的表面细节会有差异。

```powershell
.\.venv\Scripts\python.exe film.py --native
```

两种方式都写到 `film/exports/Shuimu_149_1080p.mp4` 和 `film/exports/Shuimu_149_PCM24.wav`。保留多个版本时请先另存。所有成片、测试图、临时帧和软件运行库都排除在版本管理之外。

| 用法 | 作用 |
| --- | --- |
| `fetch.py --master` | 只还原校园总场景 |
| `fetch.py --film` | 还原全部拍摄场景及声音，跳过总场景 |
| `fetch.py --shot I06` | 取回这个镜头及窗外植被依赖 |
| `film.py --audio` | 从配乐和环境拟音两条 48 kHz 浮点源分轨重建混音 |
| `film.py --native --shot K07` | 单独制作水木清华一镜，输出到 build/cut/native |
| `film.py --native --resume` | 在同一配置下继续中断的拍摄，复用已有帧和已完成镜头。修改素材或参数后请去掉此选项 |
| `--blender PATH`、`--device CPU` | 指定 Blender 程序或改用 CPU 追踪光线 |

## 编辑与校验

- [film/edit.json](film/edit.json) 按播放顺序记录剪辑入出点、实际拍摄范围和 FFmpeg 参数。帧号从零开始，出点不包含在内。为复现原后期，部分镜头在剪辑点前后保留余量。
- [film/shotlist](film/shotlist) 给出相机轨迹、焦距、采样、曝光、布光和逐镜模块。用 [src/tour.py](src/tour.py) 载入对应场景，动态添加草木、建筑细节和行人。画面标题以可编辑的 ASS 矢量字卡保存。
- [recipes/index.json](recipes/index.json) 记录源包与还原文件的 SHA-256。116 个分包合计约 4.17 GiB，按内容去重。还原后 37 个 Blender 文件和两条声音分轨约 38.50 GiB。下载缓存在 `.sources`，可在校验完成后清理。脚本默认保留本地编辑，`fetch.py --verify` 可识别与发布版不同的文件。
- 片长 3,576 帧，每帧对应 2,000 个立体声采样帧。配乐和拟音是剪辑输入，工程不包含乐器采样库、参考图库、试渲、成片或旧版素材。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，派生地图数据按 ODbL 1.0 提供。其他第三方数据和人物、动作、声音的来源、改动与许可见 [CREDITS.md](CREDITS.md)。本项目未对所有内容统一授予开源许可。
