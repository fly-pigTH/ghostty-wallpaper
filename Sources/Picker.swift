// A local AppKit contact sheet. Only the two confirmation buttons write state.
import AppKit
import ImageIO

private let brass = NSColor(srgbRed: 0.99, green: 0.84, blue: 0.60, alpha: 1)
private let midnight = NSColor(srgbRed: 0.055, green: 0.078, blue: 0.12, alpha: 1)
private let muted = NSColor(srgbRed: 0.69, green: 0.74, blue: 0.80, alpha: 1)

func command(_ tool: URL, _ arguments: String...) throws -> String {
    let task = Process(), pipe = Pipe()
    task.executableURL = tool
    task.arguments = arguments
    task.standardOutput = pipe
    try task.run()
    let output = pipe.fileHandleForReading.readDataToEndOfFile()
    task.waitUntilExit()
    guard task.terminationStatus == 0, let text = String(data: output, encoding: .utf8) else {
        throw Failure(localized("Check the gallery and try again.", "请检查图库后重试。"))
    }
    return text.trimmingCharacters(in: .newlines)
}

struct Scene {
    let key: String
    let file: URL
    let current, upcoming, pinned: Bool
    var credit: Credit?

    init?(_ line: Substring) {
        let fields = line.split(separator: "\t", omittingEmptySubsequences: false)
        guard fields.count == 5, !fields[0].isEmpty, fields[1].hasPrefix("/") else { return nil }
        key = String(fields[0])
        file = URL(fileURLWithPath: String(fields[1]))
        current = fields[2] == "1"
        upcoming = fields[3] == "1"
        pinned = fields[4] == "1"
    }

    func matches(_ query: String) -> Bool {
        guard !query.isEmpty else { return true }
        let terms = [key, credit?.place, credit?.country, credit?.placeZh, credit?.countryZh,
                     credit?.creator, credit?.id].compactMap { $0 }.joined(separator: " ")
        return terms.range(of: query, options: [.caseInsensitive, .diacriticInsensitive]) != nil
    }

    func lookup(_ catalog: URL, loaded: [Credit]? = nil) -> Credit? {
        guard let data = try? Data(contentsOf: file, options: .mappedIfSafe),
              let entry = try? match(file, digest(data), catalog, loaded: loaded),
              (try? entry.validate()) != nil else { return nil }
        return entry
    }

    func image(size: Int, terminal: Bool = false) -> CGImage? {
        if terminal, let credit = credit, let data = try? Data(contentsOf: file, options: .mappedIfSafe),
           let result = try? artwork(data, credit, maxSize: size) { return result }
        guard let source = CGImageSourceCreateWithURL(file as CFURL, nil) else { return nil }
        let opts: [CFString: Any] = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: size
        ]
        return CGImageSourceCreateThumbnailAtIndex(source, 0, opts as CFDictionary)
    }

    var title: String { credit?.place ?? file.deletingPathExtension().lastPathComponent }
    var region: String {
        guard let c = credit else { return localized("LOCAL ARTWORK", "本地作品") }
        return localized(c.country.uppercased(), c.location)
    }
}

@MainActor private func cover(_ image: CGImage, in frame: NSRect, corner: Bool = false) {
    let w = CGFloat(image.width), h = CGFloat(image.height)
    let scale = max(frame.width / w, frame.height / h)
    let x = corner ? frame.maxX - w * scale : frame.midX - w * scale / 2
    let y = corner ? frame.minY : frame.midY - h * scale / 2
    NSGraphicsContext.current?.cgContext.draw(image, in: NSRect(x: x, y: y, width: w * scale, height: h * scale))
}

@MainActor private func label(_ string: String, rect: NSRect, font: NSFont, color: NSColor,
                              tracking: CGFloat = 0, align: NSTextAlignment = .left) {
    let style = NSMutableParagraphStyle()
    style.lineBreakMode = .byTruncatingTail
    style.alignment = align
    (string as NSString).draw(in: rect, withAttributes: [
        .font: font, .foregroundColor: color, .kern: tracking, .paragraphStyle: style
    ])
}

final class Hero: NSView {
    var scene: Scene?
    var photo: CGImage?
    var terminal = false
    override func draw(_ dirtyRect: NSRect) {
        NSGraphicsContext.saveGraphicsState()
        defer { NSGraphicsContext.restoreGraphicsState() }
        NSBezierPath(roundedRect: bounds, xRadius: 14, yRadius: 14).addClip()
        NSColor(srgbRed: 16/255, green: 22/255, blue: 40/255, alpha: 1).setFill()
        bounds.fill()
        guard let scene = scene, let photo = photo else {
            let text = scene == nil ? localized("No matches", "没有匹配的风景") : localized("Cannot load image", "图片无法载入")
            label(text, rect: bounds.insetBy(dx: 0, dy: bounds.midY - 15), font: .systemFont(ofSize: 18),
                  color: muted, align: .center)
            return
        }
        NSGraphicsContext.saveGraphicsState()
        if terminal { NSGraphicsContext.current?.cgContext.setAlpha(0.37) }
        cover(photo, in: bounds, corner: terminal)
        NSGraphicsContext.restoreGraphicsState()

        if terminal {
            let rows = ["❯ ghostbg credit", scene.credit?.location ?? scene.key, scene.credit?.byline ?? "", "", "❯ ▋"]
            for (i, text) in rows.enumerated() {
                label(text, rect: NSRect(x: 22, y: bounds.height - 44 - 22 * CGFloat(i), width: bounds.width - 44, height: 24),
                      font: .monospacedSystemFont(ofSize: 15, weight: .medium),
                      color: i == 0 || i == 4 ? NSColor(srgbRed: 0.69, green: 0.94, blue: 0.84, alpha: 1) : .white)
            }
            return
        }

        // Keep the photograph open above the horizon. The title sits on a
        // feathered gradient instead of a separate panel obscuring the image.
        NSGradient(starting: NSColor.black.withAlphaComponent(0.78), ending: .clear)?
            .draw(from: .zero, to: NSPoint(x: 0, y: min(230, bounds.height * 0.62)), options: [])
        var titleWidth = bounds.width - 60
        if let lat = scene.credit?.latitude, let lon = scene.credit?.longitude,
           let context = NSGraphicsContext.current?.cgContext {
            let width = min(158, bounds.width * 0.17)
            Locator.draw(in: context, latitude: lat, longitude: lon, ink: 1, unit: width / 244,
                         right: bounds.width - 29, bottom: 46)
            titleWidth -= width + 16
        }
        let serif = NSFont(name: "Baskerville", size: 51) ?? NSFont.systemFont(ofSize: 47, weight: .medium)
        label(scene.region, rect: NSRect(x: 30, y: 97, width: titleWidth, height: 21),
              font: .systemFont(ofSize: 14, weight: .semibold), color: brass, tracking: chinese ? 1.3 : 2.5)
        label(scene.title, rect: NSRect(x: 28, y: 36, width: titleWidth + 4, height: 63), font: serif, color: .white)
        label(scene.credit?.byline ?? scene.key, rect: NSRect(x: 31, y: 18, width: bounds.width - 230, height: 21),
              font: .systemFont(ofSize: 13, weight: .medium), color: .white.withAlphaComponent(0.92))
        let status = [scene.current ? localized("Here", "当前") : nil,
                      scene.pinned ? localized("Pinned", "固定中") : (scene.upcoming ? localized("Up next", "下一张") : nil)]
        label(status.compactMap { $0 }.joined(separator: "  ·  "),
              rect: NSRect(x: bounds.width - 213, y: 18, width: 184, height: 21),
              font: .systemFont(ofSize: 13, weight: .semibold), color: brass, align: .right)
    }
}

final class FrameButton: NSButton {
    var scene: Scene?
    var thumbnail: CGImage?
    var selected = false
    override func draw(_ dirtyRect: NSRect) {
        let rect = bounds.insetBy(dx: 5, dy: 5)
        if selected {
            brass.setStroke()
            let outline = NSBezierPath(roundedRect: rect.insetBy(dx: -3, dy: -3), xRadius: 10, yRadius: 10)
            outline.lineWidth = 2
            outline.stroke()
        }
        NSGraphicsContext.saveGraphicsState()
        defer { NSGraphicsContext.restoreGraphicsState() }
        NSBezierPath(roundedRect: rect, xRadius: 7, yRadius: 7).addClip()
        if thumbnail == nil { thumbnail = scene?.image(size: 240) }
        if let thumbnail = thumbnail { cover(thumbnail, in: rect) }
        if !selected {
            NSColor.black.withAlphaComponent(isHighlighted ? 0.06 : 0.24).setFill()
            rect.fill()
        }
    }
    // NSButton draws in flipped coordinates by default.
    override var isFlipped: Bool { false }
}

final class Layout: NSView {
    override var isFlipped: Bool { true }
    override func draw(_ dirtyRect: NSRect) { midnight.setFill(); bounds.fill() }
}

final class AlbumButton: NSButton {
    var primary = false
    var plain = false
    override func draw(_ dirtyRect: NSRect) {
        let active = primary && isEnabled
        let background = active ? brass : NSColor.white.withAlphaComponent(plain ? 0.045 : 0.12)
        let text: NSColor = active ? midnight : (plain ? muted : .white)
        background.withAlphaComponent(isHighlighted ? 0.45 : background.alphaComponent).setFill()
        let area = bounds.insetBy(dx: 1, dy: 1)
        NSBezierPath(roundedRect: area, xRadius: 9, yRadius: 9).fill()
        label(title, rect: NSRect(x: 0, y: bounds.midY - 9, width: bounds.width, height: 19),
              font: .systemFont(ofSize: 13, weight: .semibold),
              color: isEnabled ? text : .disabledControlTextColor, align: .center)
    }
}

@MainActor
final class Album: NSObject, NSWindowDelegate, NSSearchFieldDelegate {
    let tool: URL
    let catalog: URL
    let window: NSWindow
    let hero = Hero()
    let search = NSSearchField()
    let modes = [AlbumButton(), AlbumButton()]
    let strip = NSScrollView()
    let frames = NSView()
    let count = NSTextField(labelWithString: "")
    let tip = NSTextField(labelWithString: "")
    let submit = AlbumButton()
    let pin = AlbumButton()
    var all: [Scene]
    var filtered: [Int]
    var selected = 0
    var monitor: Any?
    let instructions = localized("← →  Browse      Space  Preview      ⌘ F  Find", "← →  选景      空格  预览      ⌘ F  查找")

    init(tool: URL, catalog: URL, scenes: [Scene]) {
        self.tool = tool
        self.catalog = catalog
        all = scenes
        filtered = Array(scenes.indices)
        selected = scenes.firstIndex(where: { $0.upcoming }) ?? 0
        let screen = NSScreen.main?.visibleFrame.size ?? NSSize(width: 1280, height: 800)
        let w = min(960, max(650, screen.width - 56)), h = min(680, max(480, screen.height - 52))
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: w, height: h),
                          styleMask: [.titled, .closable, .fullSizeContentView], backing: .buffered, defer: false)
        super.init()
        window.isReleasedWhenClosed = false
        window.title = "Window Seat"
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.isMovableByWindowBackground = true
        window.appearance = NSAppearance(named: .darkAqua)
        window.backgroundColor = midnight
        window.delegate = self
        let canvas = Layout(frame: NSRect(x: 0, y: 0, width: w, height: h))
        window.contentView = canvas
        func add(_ view: NSView, _ x: CGFloat, _ y: CGFloat, _ width: CGFloat, _ height: CGFloat) {
            view.frame = NSRect(x: x, y: y, width: width, height: height)
            canvas.addSubview(view)
        }
        let name = NSTextField(labelWithString: "Window Seat")
        name.font = NSFont(name: "Baskerville-SemiBold", size: 22) ?? .systemFont(ofSize: 19, weight: .bold)
        name.textColor = .white
        add(name, 90, 14, 146, 30)
        count.font = .monospacedDigitSystemFont(ofSize: 12, weight: .medium)
        count.textColor = brass
        add(count, 233, 20, 92, 19)
        for (i, button) in modes.enumerated() {
            button.title = i == 0 ? localized("Scene", "风景") : localized("Terminal", "终端")
            button.tag = i
            button.plain = i != 0
            button.isBordered = false
            button.target = self
            button.action = #selector(chooseMode(_:))
            add(button, w - 171 + 76 * CGFloat(i), 13, 76, 31)
        }
        search.delegate = self
        search.placeholderString = localized("Place, artist or file", "地名、作者或文件名")
        search.sendsSearchStringImmediately = true
        add(search, w - 193 - min(235, w - 514), 14, min(235, w - 514), 28)
        add(hero, 20, 57, w - 40, h - 210)
        strip.drawsBackground = false
        strip.hasHorizontalScroller = true
        strip.scrollerStyle = .overlay
        strip.autohidesScrollers = true
        strip.horizontalScrollElasticity = .allowed
        strip.verticalScrollElasticity = .none
        strip.documentView = frames
        add(strip, 16, h - 140, w - 32, 76)
        tip.textColor = muted
        tip.font = .systemFont(ofSize: 12.5, weight: .medium)
        tip.lineBreakMode = .byTruncatingTail
        add(tip, 20, h - 41, w - 367, 21)
        for button in [pin, submit] {
            button.isBordered = false
            button.controlSize = .large
            button.target = self
            button.action = #selector(confirm(_:))
        }
        submit.title = localized("Use next  ↵", "留给下一窗  ↵")
        submit.keyEquivalent = "\r"
        submit.primary = true
        add(pin, w - 322, h - 52, 140, 37)
        add(submit, w - 177, h - 52, 158, 37)
        window.center()
        rebuild()
    }

    // Resolve sidecars and hash matches off the UI thread. A large collection
    // remains usable by filename while its artist and location index fills in.
    func indexCredits() {
        let records = all, indexURL = catalog
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            // Share one snapshot for the whole search index. Sidecars still take priority.
            let loaded = (try? readCatalog(indexURL)) ?? []
            for i in records.indices {
                let result = autoreleasepool { records[i].lookup(indexURL, loaded: loaded) }
                guard let credit = result else { continue }
                DispatchQueue.main.async { [weak self] in
                    guard let self = self else { return }
                    self.all[i].credit = credit
                    if !self.search.stringValue.isEmpty { self.filter() }
                    else if self.index == i { self.select(self.selected) }
                }
            }
        }
    }

    var index: Int? { filtered.indices.contains(selected) ? filtered[selected] : nil }

    func filter() {
        let old = index
        let term = search.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
        filtered = all.indices.filter { all[$0].matches(term) }
        selected = old.flatMap { filtered.firstIndex(of: $0) } ?? 0
        rebuild()
    }

    func controlTextDidChange(_ obj: Notification) { filter() }

    func rebuild() {
        frames.subviews.forEach { $0.removeFromSuperview() }
        let step: CGFloat = min(232, floor(strip.bounds.width / CGFloat(max(1, min(8, filtered.count)))))
        frames.frame = NSRect(x: 0, y: 0, width: max(strip.bounds.width, step * CGFloat(filtered.count)), height: 76)
        let left = (frames.frame.width - step * CGFloat(filtered.count)) * 0.5
        for (i, offset) in filtered.enumerated() {
            let button = FrameButton(frame: NSRect(x: left + CGFloat(i) * step, y: 0, width: step, height: 76))
            button.scene = all[offset]
            button.tag = i
            button.title = ""
            button.setAccessibilityLabel(all[offset].title)
            button.toolTip = all[offset].key
            button.target = self
            button.action = #selector(clicked(_:))
            frames.addSubview(button)
        }
        select(selected)
    }

    func select(_ number: Int) {
        tip.stringValue = instructions
        submit.isEnabled = !filtered.isEmpty
        pin.isEnabled = !filtered.isEmpty
        count.stringValue = String(format: "%02d  /  %02d", filtered.isEmpty ? 0 : number + 1, filtered.count)
        selected = number
        let item = index.map { all[$0] }
        hero.scene = item
        hero.photo = item?.image(size: 1860, terminal: hero.terminal)
        hero.needsDisplay = true
        pin.title = item?.pinned == true ? localized("Unpin", "恢复轮换") : localized("Pin scene", "固定这张")
        for case let button as FrameButton in frames.subviews {
            button.selected = button.tag == selected
            button.needsDisplay = true
            if button.selected { button.scrollToVisible(button.bounds) }
        }
    }

    @objc func clicked(_ sender: FrameButton) {
        window.makeFirstResponder(nil)
        select(sender.tag)
    }

    @objc func chooseMode(_ sender: NSButton) {
        hero.terminal = sender.tag == 1
        for button in modes {
            button.plain = button.tag != sender.tag
            button.setAccessibilityValue(button.plain ? 0 : 1)
            button.needsDisplay = true
        }
        window.makeFirstResponder(nil)
        select(selected)
    }

    @objc func confirm(_ sender: NSButton) {
        guard let i = index else { return }
        do {
            let output: String
            if sender === pin && all[i].pinned { output = try command(tool, "unpin") }
            else { output = try command(tool, sender === pin ? "pin" : "set", all[i].key) }
            print(output)
            window.close()
        } catch {
            tip.stringValue = String(describing: error)
            NSSound.beep()
        }
    }

    func key(_ event: NSEvent) -> NSEvent? {
        guard event.window === window else { return event }
        if event.modifierFlags.contains(.command) {
            switch event.charactersIgnoringModifiers?.lowercased() {
            case "f": window.makeFirstResponder(search); search.selectText(nil)
            case "w", "q": window.close()
            case "v": NSApp.sendAction(#selector(NSText.paste(_:)), to: nil, from: nil)
            case "a": NSApp.sendAction(#selector(NSText.selectAll(_:)), to: nil, from: nil)
            default: return event
            }
            return nil
        }
        if let editor = window.firstResponder as? NSTextView {
            if editor.hasMarkedText() { return event }
            if event.keyCode == 53 {
                search.stringValue = ""
                filter()
                window.makeFirstResponder(nil)
                return nil
            }
            if event.keyCode == 36 { window.makeFirstResponder(nil); return nil }
            return event
        }
        switch event.keyCode {
        case 53: window.close()
        case 123, 124:
            if !filtered.isEmpty {
                select((selected + (event.keyCode == 124 ? 1 : -1) + filtered.count) % filtered.count)
            }
        case 49: chooseMode(modes[hero.terminal ? 0 : 1])
        case 36: if submit.isEnabled { confirm(submit) }
        default: return event
        }
        return nil
    }

    func show() {
        monitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] in
            guard let album = self else { return $0 }
            return album.key($0)
        }
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(nil)
        NSApp.activate(ignoringOtherApps: true)
        indexCredits()
    }

    func windowWillClose(_ notification: Notification) {
        if let monitor = monitor { NSEvent.removeMonitor(monitor) }
        NSApp.stop(nil)
    }
}

#if !PICKER_TESTS
@main
enum Picker {
    @MainActor static func main() {
        do {
            let args = CommandLine.arguments
            guard args.count == 3 else { throw Failure("Usage: ghostbg pick") }
            let tool = URL(fileURLWithPath: args[1]), catalog = URL(fileURLWithPath: args[2])
            let list = try command(tool, "--picker-list")
            let scenes = list.split(separator: "\n").compactMap(Scene.init)
            guard !scenes.isEmpty else { throw Failure(localized("No images", "没有图片")) }
            let style = try command(tool, "style")
            setenv("GHOSTBG_STYLE", style, 1)
            _ = NSApplication.shared
            NSApp.setActivationPolicy(.accessory)
            let picker = Album(tool: tool, catalog: catalog, scenes: scenes)
            picker.show()
            withExtendedLifetime(picker) { NSApp.run() }
        } catch {
            FileHandle.standardError.write(Data("ghostbg: \(error)\n".utf8))
            exit(1)
        }
    }
}
#endif
