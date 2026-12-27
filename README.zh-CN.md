# 靠窗位 · Window Seat for Ghostty

[English](README.md) · **简体中文** · [99 张照片的出处](PHOTOS.zh-CN.md) · [参与贡献](CONTRIBUTING.md#参与贡献)

**写代码的时候，去看看这个世界。** See the world while you code.

在富士山下跑测试，按 **⌘ N** 开个新窗口看日志，抬头是卡帕多奇亚的热气球。切回去，山还在。

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="examples/preview-zh.png">
  <img src="examples/preview-zh.gif" alt="四扇 Ghostty 窗口轮流展示风景，右下角标出每一站的位置" width="900">
</picture>

**这一站在哪里？** 右下角题字上方有一张小世界地图，琥珀色圆点标出风景的大致位置。地图画在背景副本里，所有终端行都能照常输入。想看得更清楚，打开 `ghostbg pick` 就能看到更亮的地图。

**先在浏览器里试试。** 下载项目后，打开本地的 [examples/index.html](examples/index.html)。点一张缩略图，选「新建窗口」，再用 **← →** 回看刚才的风景。可以比较三种风格，也可以选「只看风景」。网页在本地模拟终端，不会改动 Ghostty。上图为了展示插画，图片不透明度调到了 69%。终端预设为 37%。

## 快速开始

适用于 macOS 上的 [Ghostty](https://ghostty.org/) 和交互式 Zsh。把项目放到打算长期保留的目录，进入这个目录运行下面的命令。

### 1. 挑一处风景

装有 Xcode 或 Apple 命令行工具，就可以先打开 Mac 原生选图窗口，选好风景再接入终端。

```sh
make demo
./ghostbg init "$PWD/.build/postcards"
./ghostbg pick
```

首次编译 Swift 可能较慢。`make demo` 会编译选图和渲染工具，把富士山、卡帕多奇亚、漓江和罗弗敦群岛这四幅[原创插画](examples/)转为 PNG。`init` 会记住图库并打印配置步骤，不会改写 Ghostty 或 Zsh 配置文件。

![Mac 原生选图窗口，包含大图预览、搜索框和缩略图](examples/picker-zh.png)

- **← →** 浏览图库，按空格切换「风景」和「终端」。终端预览的图片不透明度为 37%。
- **⌘ F** 搜索本地文件名、中英文地名、国家或地区、作者。在搜索框里按回车保留筛选结果，按 **Esc** 清空搜索，两者都会回到图库。
- **回车**或点「留给下一窗」，只选这一次。点「固定这张」，之后新开的终端都会用它，想换时点「恢复轮换」。在搜索框外按 **Esc** 退出，保留原来的选择。

想直接用自己的 JPEG 或 PNG，可以改为运行 `make` 和 `./ghostbg init "$HOME/Pictures/Wallpapers"`，把路径换成自己的图库。只想轮换原图，不需要选图窗口、风格和署名时，可以跳过编译。

### 2. 接入 Ghostty 和 Zsh

先备份现有设置。把以下五行合并到[正在使用的 Ghostty 配置](https://ghostty.org/docs/config)，相同的配置项直接更新。深色主题、窗口留白和模糊效果可参考[完整示例](config)。

```ini
background-image = ~/.local/state/ghostty-wallpaper/next-image
background-image-opacity = 0.37
background-image-position = bottom-right
background-image-fit = cover
background-image-repeat = false
```

把 `./ghostbg init` 输出的最后一行 `source …` 放到 `~/.zshrc` 靠前的位置，只加一次。已有其他换图脚本时，先停用原来的启动钩子。

默认跟随 Shell 语言。中文环境使用简体中文，其他环境使用英文。想固定中文，在 `source` **之前**加一行 `export GHOSTBG_LANG=zh`。固定英文用 `export GHOSTBG_LANG=en`。

### 3. 打开下一扇窗

等终端里的任务结束后，完全退出 Ghostty 再打开。运行 `ghostbg upcoming`，等提示符回来，再按 **⌘ N**。新窗口里运行 `ghostbg current`，文件名应该和刚才的预告一致。回到两个窗口分别运行 `ghostbg credit`，就知道各自在看哪里。

**选图和风格只影响新开的窗口、标签页和分屏。** 图库固定时，自动轮换每轮用完所有图片才重新洗牌。有两张以上时，跨轮也会避开刚用过的那张。手动点选允许重复。

## 调整风格

需要安静一点的背景，用 `ghostbg style focus` 压暗画面。喜欢更鲜明的色彩，用 `ghostbg style vivid`。恢复默认的舒适模式，用 `ghostbg style comfort`。设置会保存，并更新下一张图片的副本。

风格和题字**只用于有署名的图片**，处理的是本地副本，原图保持不变。没有署名的图片直接使用原图。要同时调整风景和文字的不透明度，请修改 Ghostty 的 `background-image-opacity`。切换风格或拖动网页滑块都不会改变这项设置。

## 命令速查

接入后的终端使用 `ghostbg`，项目目录里使用 `./ghostbg`。

| 命令 | 用途 |
| --- | --- |
| `ghostbg pick` | 在 Mac 原生窗口里挑选当前图库中的图片。 |
| `ghostbg list` | 列出本地图片。`*` 表示当前，`>` 表示下一张。 |
| `ghostbg current` / `ghostbg upcoming` | 查看当前终端或下一张的文件名。 |
| `ghostbg set "旅行/海边.jpg"` | 按相对路径或唯一文件名指定下一张。 |
| `ghostbg next` / `ghostbg back` | 重新抽一张，或把最近看过、与当前不同且仍在图库里的图片排到下一张。 |
| `ghostbg pin [图片]` / `ghostbg unpin` | 固定指定图片，省略时固定当前图片，没有当前记录时固定下一张。取消固定后继续轮换。 |
| `ghostbg style [样式]` | 查看或切换已保存的风格。 |
| `ghostbg places [关键词]` | 按地点、国家或地区、作者或 ID 搜索离线作品清单。 |
| `ghostbg credit [图片]` | 查看作者、来源及已收录的许可信息。 |
| `ghostbg refresh` / `ghostbg sign` | 重新扫描并更新下一张副本，或为整个图库预生成署名副本。 |
| `ghostbg off` / `ghostbg init [目录]` | 暂停或恢复轮换，也可更换图库。 |

名字唯一时可以简写成 `ghostbg fuji`。文件名以短横线开头或和命令重名时，用 `set` 指定。使用 `set`、`next`、`back` 重新选图，暂停轮换、更换图库或移走已固定的图片，都会解除固定。

## 去哪里看看

翻一翻来自 Unsplash 和维基共享资源（Wikimedia Commons）的 [99 张风景照](PHOTOS.zh-CN.md)，或在编译后运行 `./ghostbg places 威尼斯`。内置的[作品清单](catalog.json)无需初始化就能离线查询。项目随附四幅原创插画，照片可从原作页核对许可后自行保存到图库。

- **Unsplash** 可保留下载文件名，也可以使用建议文件名。例如 [Matt Benson 的威尼斯运河夜景](https://unsplash.com/photos/buildings-illuminated-over-a-canal-in-venice-at-night-v7JHNPed5ho)可存为 `v7JHNPed5ho.jpg`。
- **维基共享资源** 请使用清单里以 `wm` 开头的建议文件名，保留数字前面的零。`places` 和 `credit` 都会列出许可名称与链接。

匹配依据是已知文件哈希，或文件名中完整、区分大小写的作品 ID。单凭 `venice.jpg` 无法判断作者。添加照片后，运行 `ghostbg refresh`，再用 `ghostbg pick` 浏览本地图库。

### 添加自己的署名

在 `coast.jpg` 旁新建 UTF-8 编码的 `coast.jpg.json`，换成真实信息。中文地名、中文国家或地区和 HTTPS 作品链接均可省略。插画请把 `photographer` 换成 `illustrator`，可参考[富士山示例](examples/fuji.json)。

想显示地图，一起填入十进制度数的 `latitude`（纬度 −90 至 90）和 `longitude`（经度 −180 至 180），南纬、西经用负数。用附近城镇的坐标就够了。省略这两项时只保留题字。定位仅使用提供的坐标和内置的 [Natural Earth 陆地轮廓](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/)，不请求定位服务，也不从照片的 GPS 标签取点。

```json
{
  "place": "São Miguel",
  "country": "Azores, Portugal",
  "place_zh": "圣米格尔岛",
  "country_zh": "葡萄牙亚速尔群岛",
  "latitude": 37.78,
  "longitude": -25.5,
  "photographer": "你的名字",
  "url": "https://example.org/portfolio/coast"
}
```

本地 JSON 优先于内置清单。更换作品时记得一起更新，再运行 `ghostbg refresh`。署名格式有误时，仍可使用原图。中文模式会在花体英文地名上方标注中文地点和国家或地区。JPEG 副本还会写入作者和来源信息。

## 工作方式

[Ghostty](https://ghostty.org/docs/config/reference#background-image) 在启动 Zsh 前载入背景。[启动钩子](hook.zsh)记下终端标识，再由[换图程序](ghostbg)原子替换下一张图片。保留原生 **⌘ N**，跳过 SSH、tmux、screen 和非交互式 Shell，无需后台服务。极快地同时开两个窗口时，两边可能读到同一张图，记录也可能与画面不一致。

- **图库。** 首次运行 `init` 不指定路径时，会创建 `~/.config/ghostty/wallpapers`。之后沿用上次的图库。扫描包含子目录，跳过隐藏项、符号链接、含控制字符的路径和无法识别的文件头。图库为空或暂停时，新窗口使用纯色背景。移走已排队的图片后，执行 `ghostbg refresh` 可避免它再出现一次。
- **本地存储。** `~/.local/state/ghostty-wallpaper/` 保存设置、轮换进度、下一张副本、最多 256 条窗口记录和 `signatures/` 缓存。更换图库会清空窗口记录。署名查询读取磁盘上现有的文件。
- **排查。** 没有换图时先检查 `ghostbg list` 和 `echo "$GHOSTTY_SURFACE_ID"`。移动项目后重新运行 `./ghostbg init` 并替换旧的 `source` 行。没有署名时运行 `make` 和 `./ghostbg sign`。切换语言后，在新 Shell 里运行 `ghostbg refresh`。极窄分屏可能裁掉较长的地名。

## 卸载与贡献

运行 `ghostbg off`，移除新增的 Zsh 和 Ghostty 配置行，恢复原设置后重开 Ghostty。之后可删除上面的状态目录。移除项目目录前，记得先把里面的个人照片移走。

已在 macOS、Ghostty 1.4.0 和 Zsh 5.9 上测试。安装 Python 3 后可运行 `make test`。欢迎用中文或英文[参与贡献](CONTRIBUTING.md#参与贡献)。

项目代码、文档和原创插画采用 [MIT 许可](LICENSE)。仓库不分发[清单中的摄影作品](PHOTOS.zh-CN.md)，照片适用各自的使用条款。
