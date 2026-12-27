# Contributing · 参与贡献

English and Chinese are both welcome. Start with the [guide](README.md) and [photo index](PHOTOS.md).

## Build and test

On macOS with Xcode or Apple’s Command Line Tools and Python 3, run `make test` from the project root. The first Swift build may take a while.

- `make` builds [the renderer](Sources/Signature.swift) and [the native picker](Sources/Picker.swift). Both use [Artwork.swift](Sources/Artwork.swift) for credit matching, tone and lettering.
- `make demo` also generates four PNGs and their credit files in `.build/postcards/` from [the original illustrations](examples/).
- `make test` builds the demo, checks Zsh syntax and runs offline tests in temporary homes. It checks configuration and key bindings if Ghostty is installed in `/Applications`. No interactive window opens.

For visual changes, check both languages in [the browser preview](examples/index.html). Try all four scenes, the three styles, the opacity slider and **Art only**. To try the native picker without switching your daily gallery, use a temporary home for both commands.

```sh
preview_home="$(mktemp -d)"
HOME="$preview_home" ./ghostbg init "$PWD/.build/postcards"
HOME="$preview_home" ./ghostbg pick
```

Try search, arrow keys, **Space**, closing without confirmation, **Use next** and **Pin scene**. Reopen the picker with the same temporary home to verify the result.

## Report a bug or suggest a place

Include your macOS, Ghostty and Zsh versions, minimal steps, and expected and actual results. Use the bundled illustrations when possible. Redact personal paths, terminal contents, account names and private filenames.

To suggest a photograph, share its source page, public byline, license and location in both languages if known. Leave the photo out of issues and pull requests. Only submit artwork and screenshots you may share.

When editing [catalog.json](catalog.json), include the SHA-256 of a verified local copy and update both [English](PHOTOS.md) and [Chinese](PHOTOS.zh-CN.md) indexes. Keep Unsplash IDs case-sensitive. For Wikimedia Commons, prefix the nine-digit, zero-padded file page ID with `wm`. Use the unpadded number in `https://commons.wikimedia.org/?curid=…` and include both `license` and `license_url` from the file page.

For the world map, check the hemisphere and use a public, approximate destination. Record its `latitude` and `longitude` in degrees. Use `coordinate_source` for a reference when the original file page lacks reliable coordinates. Avoid private addresses. The browser and [Swift renderer](Sources/Locator.swift) share [Natural Earth land](examples/world.svg) from the [public domain dataset](https://www.naturalearthdata.com/about/terms-of-use/). Each SVG ring must remain a single line of absolute integer coordinates. Keep the projection in both renderers in sync and bump the cache revision when artwork changes.

Keep changes focused. Include test results and update both guides when behavior changes. If you need translation help, mention it in the pull request.

## 参与贡献

欢迎用中文或英文交流。可先阅读[使用说明](README.zh-CN.md)和[摄影作品清单](PHOTOS.zh-CN.md)。

### 构建与测试

在装有 Xcode 或 Apple 命令行工具、Python 3 的 macOS 上，从项目根目录运行 `make test`。首次编译 Swift 可能较慢。

- `make` 编译[渲染工具](Sources/Signature.swift)和[原生选图窗口](Sources/Picker.swift)。两者共用 [Artwork.swift](Sources/Artwork.swift) 匹配署名、调整色调和排版。
- `make demo` 还会把四幅[原创插画](examples/)转为 PNG，和署名文件一起放入 `.build/postcards/`。
- `make test` 构建示例、检查 Zsh 语法，在临时主目录里运行离线测试。Ghostty 安装在 `/Applications` 时还会校验配置和快捷键。测试不会自动打开交互窗口。

改动画面后，请在[网页预览](examples/index.html)中切换两种语言，检查四处风景、三种风格、不透明度和「只看风景」。要试用原生选图窗口，又想保留日常图库设置，可以让下面两条命令共用一个临时主目录。

```sh
preview_home="$(mktemp -d)"
HOME="$preview_home" ./ghostbg init "$PWD/.build/postcards"
HOME="$preview_home" ./ghostbg pick
```

试试搜索、方向键、空格预览、直接退出、「留给下一窗」和「固定这张」。使用同一个临时主目录重新打开选图窗口，核对选择是否生效。

### 报告问题或推荐目的地

请说明 macOS、Ghostty 和 Zsh 版本，附上最少的复现步骤、预期和实际结果。尽量用项目自带插画复现，隐去个人路径、终端内容、账户名和私人文件名。

推荐照片时，附上原作网址、作者公开署名、许可和已知的中英文地名。请勿在 Issue 或拉取请求中上传原照片。提交插画或截图前，请确认有权分享其中的内容。

修改 [catalog.json](catalog.json) 时，请填写已核对的本地副本的 SHA-256，并同步更新[英文](PHOTOS.md)和[中文](PHOTOS.zh-CN.md)清单。Unsplash 作品 ID 保留原始大小写。维基共享资源的文件页 ID 左侧补零至九位，再加上前缀 `wm`。`https://commons.wikimedia.org/?curid=…` 中使用未补零的数字，并按文件页填写 `license` 和 `license_url`。

地图使用公开地点的大致位置。核对南北半球与东西经，按度填写 `latitude` 和 `longitude`。原作页缺少可靠坐标时，在 `coordinate_source` 记录参考来源。请勿填写私人住址。网页与 [Swift 渲染器](Sources/Locator.swift)共用 [Natural Earth 陆地轮廓](examples/world.svg)，源自[公共领域数据](https://www.naturalearthdata.com/about/terms-of-use/)。每个 SVG 闭合轮廓保留为单行绝对整数坐标。修改投影时同步两端，画面有变化时更新缓存版本。

每个拉取请求尽量只解决一个问题，附上测试结果。行为有变化时同步更新两份说明。需要翻译协助时，在拉取请求里注明即可。
