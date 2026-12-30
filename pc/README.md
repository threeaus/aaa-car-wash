# 《AAA高端洗车》抖音小站电脑版

玩法、工序、存档规则与手机版第十八版一致；素材和三维库直接引用那一版的源码 `../source/game-v18`，不改它。`../game` 已经是优化版：素材目录重排、几何包换了存法。要跟上它，先改 `tools/build.mjs` 的分包规则，再给 `src/core/assets.js` 补上解包的 `undo`。画面、界面排布、取景、声音码率是这里单独做的。

- `src/main.js` 启动、加载、鼠标、缩放；`src/platform.js` 与抖音电脑端打交道的全部代码（留边、沉浸、存档、分包）
- `src/core/view.js` 渲染器与画质档，`post.js` 抗锯齿、景深、雾、调色，`world.js` 房间与地面，`pace.js` 按帧时间升降档
- `assets/` 同名文件盖过手机版那份（光照、车库照片、高码率声音）；`art/cover.jpg` 加载封面
- 源文件在 `../source/pc`，车身模型用 `../source/v2/ext_*.blend`

```
zsh pc/tools/pack.sh <装有 esbuild@0.21.5 的 node_modules> <输出.zip>
zsh pc/tools/test/final.sh <产物目录> <输出.zip> <截图目录>
```

其余测试先 `source pc/tools/test/env.sh`，再 `C <产物目录> pc/tools/test/<脚本> …`，用法写在各脚本第一行。

上传（在本机盘上的副本里做，外置盘会带出 `._` 文件；做完把 `state.json` 拷回 `pc/.douyin-interact-bridge-cli/`）：

```
douyin-interact-bridge-cli upload-pc <副本目录> --task <task_id> --pc-package <输出.zip> --json
```

投稿之后这个作品不能再换包，要改只能 `--new`。
