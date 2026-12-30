# AAA高端洗车

基于 Three.js（WebGL）制作的高逼真度 3D 洗车模拟游戏：三款豪车（轿车、跑车、硬派越野，各 4 款配色共 12 台车），从覆满厚泥的外观一路洗进座舱内饰与后备箱。

![AAA高端洗车画面](docs/screenshots/hero.jpg)

## 游戏内容

- **外观到内饰全流程清洗**：高压水枪冲泥、雪花泡沫、手套擦洗、冲净、毛巾擦干，进入座舱后清理车内杂物、铲泥、吸尘、刷洗、擦净；不同车型配有独立座舱与车主杂物。
- **三档洗车方案**：每款车先开放普通洗（约 5 分钟）；洗第二种颜色开放精洗（补全二排与后备箱，约 6 分钟）；第三种开放至尊洗（增加轮毂除铁粉刷洗、内饰打泡沫、轮胎抹油，约 9 分钟）。
- **独立车库与进度**：12 台车分别记录清洗进度与评级，中途可随时切回车库换车或重洗。
- **多端适配**：除抖音小站手机版与电脑版外，还包含面向 B 站 Toy（含通用浏览器横竖屏自适应）与小红书小工具的构建封装。

### 电脑版画面

![电脑版三款车型与工序画面](docs/screenshots/pc-showcase.jpg)

### 竖屏版画面

![竖屏版外观与内饰工序画面](docs/screenshots/mobile-showcase.jpg)

## 目录结构

| 目录 | 说明 |
|---|---|
| [game/](game/) | 抖音小站手机版最新源码与运行时素材（优化分包与几何压缩），主入口为 `index.html` / `main.js` |
| [pc/](pc/) | 抖音小站电脑版（重做车间建模打光、实时反射、景深/雾/调色后期与高码率音频），详见 [pc/README.md](pc/README.md) |
| [bili/](bili/) | B 站 Toy 适配版（基于第十八版底包适配，支持桌面与移动端普通浏览器直接运行，带 `localStorage` 本地存档） |
| [xhs/](xhs/) | 小红书小工具适配版（基于第十八版底包适配，含数据图编码与分帧平滑） |
| [tools/](tools/) | 离线资产管线脚本（Blender 建模、烘培、几何压缩、字体子集化、音效处理等） |
| [source/](source/) | 原始工程与素材：`v2/`（车身/内饰/道具/轮毂 `.blend`）、`pc/`（电脑版车间 `.blend`）、`game-v18/`（电脑版构建依赖的第十八版素材底包）、`snd/`、`C87.glb`、`ghost_kurojishi_ccby.glb` |

## 本地运行与构建

### 1. 直接在浏览器预览手机版（无需构建）

```bash
cd game
python3 -m http.server 8080
```

在浏览器打开 `http://localhost:8080`（建议用手机竖屏比例预览）：
- 首屏进入 Feed 预览态，点击画面即可高压冲洗；
- 因脱离抖音宿主环境，如需直接进入完整洗车与内饰流程，在浏览器控制台执行 `__gameApp.to('detail')`。

### 2. 构建抖音小站电脑版

需要准备包含 `esbuild`（如 `esbuild@0.21.5`）的 `node_modules` 目录，`pc/tools/build.mjs` 会直接读取 `source/game-v18/` 并在 `pc/dist/` 生成产物：

```bash
npm install --no-save esbuild@0.21.5
node pc/tools/build.mjs ./node_modules
```

更多关于电脑版分包、测试脚本及打包说明见 [pc/README.md](pc/README.md)。

### 3. B 站 Toy 版与小红书版构建说明

`bili/` 与 `xhs/` 的补丁与打包脚本最初基于第十八版底包编写；由于 `game/` 后续做了优化版的分包目录重排，如需重新构建这两端：
- **B 站 Toy 版（可直接在普通浏览器横竖屏运行）**：将 `bili/tools/build.mjs` 中的 `G` 指向 `../source/game-v18` 后执行 `node bili/tools/build.mjs ./node_modules`，再静态托管 `bili/dist/` 即可游玩。
- **小红书小工具版**：需先将 `xhs/tools/` 指向 `../source/game-v18`，通过 `pack.mjs`、`tex.py`、`snd.mjs` 生成 `xhs/build/` 编码素材，再运行 `node xhs/tools/build.mjs ./node_modules`。

## 技术实现概览

- **污垢与交互模拟**：基于贴图网格的污垢/泡沫/水痕状态演进，配合高压水雾、泡沫堆叠与湿漆高光过渡。
- **自适应画质与帧率控制**：`core/view.js` 与 `core/pace.js` 按显卡能力与实时帧耗动态升降档；手机优化版在静止或轻载时通过 `core/fine.js` 渐进合成清晰画面，电脑版配备独立 `post.js` 抗锯齿、景深与地面反射管线。
- **包体与加载优化**：按车体、内饰、杂物、音效拆分为独立分包按需加载；几何网格经 `tools/squeeze.py` 离线压缩并在运行时解压；界面字体 `WashUI.ttf` 仅打包游戏内用到的字形（`tools/make_font.py`）。

## 开源协议与素材署名

- 本仓库原创代码采用 [MIT License](LICENSE) 开源。
- 第三方库（Three.js r160）、CC BY 4.0 基础车型与音效、Poly Haven CC0 贴图、SIL OFL 1.1 字体及 ElevenLabs 音效素材均保留各自原协议与署名，完整清单见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 与 [game/licenses/CREDITS.txt](game/licenses/CREDITS.txt)。
