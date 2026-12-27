# Window Seat for Ghostty

**English** · [简体中文](README.zh-CN.md) · [99 photo credits](PHOTOS.md) · [Contributing](CONTRIBUTING.md)

**See the world while you code.** 写代码的时候，去看看这个世界。

Run your tests at the foot of Mount Fuji. Press **⌘ N** to check the logs under the balloons of Cappadocia. Switch back and the mountain is still there.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="examples/preview-en.png">
  <img src="examples/preview-en.gif" alt="Four Ghostty scenes in rotation, with a location marker for each destination" width="900">
</picture>

**Where am I?** Look for the amber dot on the small world map above the caption. It marks the general area of the scene. The renderer draws it into the background, leaving every terminal row available. Open `ghostbg pick` for a brighter view of the map.

**Try it in a browser.** Open [examples/index.html](examples/index.html) from your local copy. Pick a thumbnail, open a **New window** and use **← →** to revisit earlier views. Compare the three styles or choose **Art only**. This offline simulation leaves Ghostty untouched. The screenshot uses 69% image opacity to show the artwork. The terminal preset uses 37%.

## Quick start

Window Seat runs on macOS with [Ghostty](https://ghostty.org/) and interactive Zsh. Keep the project folder somewhere permanent. Run the commands below from that folder.

### 1. Choose a view

With Xcode or Apple’s Command Line Tools installed, try the native Mac picker before editing any settings.

```sh
make demo
./ghostbg init "$PWD/.build/postcards"
./ghostbg pick
```

The first Swift build can take a while. `make demo` builds the picker and renderer and turns four [original illustrations](examples/) into PNGs of Mount Fuji, Cappadocia, the Li River and Lofoten. `init` remembers your gallery and prints the setup lines. It leaves Ghostty and Zsh configuration files alone.

![The native Window Seat picker with a large preview, search field and thumbnail strip](examples/picker-en.png)

- **← →** browse the gallery. **Space** switches between **Scene** and a **Terminal** preview at 37%.
- **⌘ F** searches filenames, places, regions and artists in English or Chinese. In the search field, **Return** keeps the filter and **Esc** clears it. Both return you to the gallery.
- **Return** or **Use next** queues your selection once. **Pin scene** keeps it for every new terminal until you choose **Unpin**. Close with **Esc** outside search to leave the queue untouched.

For your own JPEGs or PNGs, run `make` and `./ghostbg init "$HOME/Pictures/Wallpapers"` with your gallery path. Skip the build for plain rotation without the picker, styles or credits.

### 2. Connect Ghostty and Zsh

Back up your settings. Merge these five lines into your [active Ghostty configuration](https://ghostty.org/docs/config), replacing existing values for the same keys. The [optional profile](config) also includes a dark theme, padding and blur.

```ini
background-image = ~/.local/state/ghostty-wallpaper/next-image
background-image-opacity = 0.37
background-image-position = bottom-right
background-image-fit = cover
background-image-repeat = false
```

Copy the final `source` line from `./ghostbg init` near the top of `~/.zshrc`, once. Disable any earlier wallpaper hook. Chinese shell locales use Simplified Chinese and others use English. To override this, put `export GHOSTBG_LANG=en` or `export GHOSTBG_LANG=zh` **above** the `source` line.

### 3. Open the next window

Finish any active jobs, quit Ghostty and reopen it. Run `ghostbg upcoming`, wait for the prompt, then press **⌘ N**. In the new window, `ghostbg current` should match the prediction. Try `ghostbg credit` in both windows.

**Only new windows, tabs and splits pick up your changes.** Each shuffle visits every image once and avoids immediate repeats across rounds when possible. Manual choices can repeat.

## Set the mood

Run `ghostbg style focus` for a darker background, `ghostbg style comfort` for the balanced default or `ghostbg style vivid` for brighter colors. The choice persists and updates the queued copy.

Styles and captions apply **only to credited images**. The renderer works on private copies. Uncredited images appear as supplied. To change the opacity of both the scene and its lettering, edit `background-image-opacity` in Ghostty. Neither the style command nor the browser slider changes this setting.

## Commands

Use `ghostbg` in a connected terminal or `./ghostbg` in the project folder.

| Command | What it does |
| --- | --- |
| `ghostbg pick` | Open the native picker for the active gallery. |
| `ghostbg list` | List local paths. `*` marks the current image and `>` the next. |
| `ghostbg current` / `ghostbg upcoming` | Show this terminal’s image or the next selection. |
| `ghostbg set "Night/Blue Hour.jpg"` | Queue a relative path or unique filename. |
| `ghostbg next` / `ghostbg back` | Reroll, or queue the most recent different image still available. |
| `ghostbg pin [photo]` / `ghostbg unpin` | Pin a named image, the current one or, without a window record, the queued one. Unpin to resume the shuffle. |
| `ghostbg style [name]` | Check or change the saved style. |
| `ghostbg places [query]` | Search the offline photo index by place, region, creator or ID. |
| `ghostbg credit [photo]` | Look up the creator, source and any listed license. |
| `ghostbg refresh` / `ghostbg sign` | Rescan and refresh the queued copy, or prepare all credited copies. |
| `ghostbg off` / `ghostbg init [folder]` | Pause or resume rotation, optionally switching galleries. |

A unique name like `ghostbg fuji` works too. Use `set` for names starting with a dash or matching a command. Choosing another image with `set`, `next` or `back` releases the pin. So does pausing, switching galleries or removing the pinned file.

## Find a place

Browse [99 landscape photographs](PHOTOS.md) from Unsplash and Wikimedia Commons, or run `./ghostbg places 威尼斯` after building. The [index](catalog.json) works offline before `init`. Open the source link to check the terms and save a photo to your gallery. Only the four original illustrations ship with the project.

- **Unsplash** — Keep the download filename or use the suggested one, such as `v7JHNPed5ho.jpg` for [Matt Benson’s Venice photograph](https://unsplash.com/photos/buildings-illuminated-over-a-canal-in-venice-at-night-v7JHNPed5ho).
- **Wikimedia Commons** — Use the suggested filename starting with `wm`, including all leading zeros. Both `places` and `credit` show the license and its link.

Matching uses a known file hash or the exact, case-sensitive work ID. The name `venice.jpg` alone cannot identify an artist. Run `ghostbg refresh` after adding photos, then `ghostbg pick` to browse your local collection.

### Add your own credits

Save `coast.jpg.json` beside `coast.jpg` in UTF-8. Replace the example details. Chinese fields and the HTTPS link are optional. For artwork, replace `photographer` with `illustrator` as in [the Fuji example](examples/fuji.json).

To add a locator, supply both `latitude` (−90 to 90) and `longitude` (−180 to 180) in decimal degrees. South and west are negative. A nearby town is enough. Omit both fields to keep the caption alone. The renderer uses only the supplied coordinates and the bundled [Natural Earth land outlines](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/). It never queries a location service or reads GPS tags for the marker.

```json
{
  "place": "São Miguel",
  "country": "Azores, Portugal",
  "place_zh": "圣米格尔岛",
  "country_zh": "葡萄牙亚速尔群岛",
  "latitude": 37.78,
  "longitude": -25.5,
  "photographer": "Your name",
  "url": "https://example.org/portfolio/coast"
}
```

Local JSON takes priority over the index. Update it when replacing an image, then run `ghostbg refresh`. Invalid credits leave the original available. Chinese captions pair the handwritten English title with the translated location. JPEG copies also carry creator and source metadata.

## How it works

[Ghostty](https://ghostty.org/docs/config/reference#background-image) loads the background before Zsh starts. The [hook](hook.zsh) records the terminal ID and [prepares the next image](ghostbg) with an atomic rename. It keeps native **⌘ N**, skips SSH, tmux, screen and noninteractive shells, and needs no background service. Simultaneous launches may share a picture and the recorded selection may differ from the screen.

- **Gallery.** The first `init` without a path creates `~/.config/ghostty/wallpapers`. Later calls reuse the last gallery. Scans include subfolders and skip hidden items, symlinks, control characters and invalid file headers. Empty or paused galleries give a plain background. After removing a queued file, run `ghostbg refresh` to avoid seeing it once more.
- **Storage.** `~/.local/state/ghostty-wallpaper/` holds settings, shuffle progress, the queued image, up to 256 window records and a `signatures/` cache. Switching galleries clears window records. Credit lookups read the files currently on disk.
- **Troubleshooting.** Check `ghostbg list` and `echo "$GHOSTTY_SURFACE_ID"`. If you moved the project, rerun `./ghostbg init` and replace the old `source` line. For missing captions, try `make` and `./ghostbg sign`. After changing language, run `ghostbg refresh` in a fresh shell. Narrow splits can crop long titles.

## Remove or contribute

Run `ghostbg off`, remove the added Zsh and Ghostty lines, restore previous settings and reopen Ghostty. You can then delete the state folder. Move personal photos out of the project before removing it.

Tested on macOS with Ghostty 1.4.0 and Zsh 5.9. Run `make test` with Python 3. [Contributions](CONTRIBUTING.md) are welcome in English or Chinese.

The [MIT license](LICENSE) covers the project’s code, documentation and original illustrations. [Linked photographs](PHOTOS.md) remain under their own terms and are distributed separately by their sources.
