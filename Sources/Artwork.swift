// Offline photo credits. Only the private cache receives rendered images.
import CoreGraphics
import CoreText
import CryptoKit
import Foundation
import ImageIO

// The shell resolves the user's locale once for both the CLI and renderer.
let chinese = ProcessInfo.processInfo.environment["GHOSTBG_LANG"] == "zh"
enum Look: String, CaseIterable {
    case focus, comfort, vivid
}
let look = Look(rawValue: ProcessInfo.processInfo.environment["GHOSTBG_STYLE"] ?? "") ?? .comfort
func localized(_ english: String, _ simplified: String) -> String {
    chinese ? simplified : english
}

struct Failure: Error, CustomStringConvertible {
    let description: String
    init(_ message: String) { description = message }
}

struct Credit: Codable {
    let place: String
    let country: String
    let placeZh: String?
    let countryZh: String?
    let photographer: String?
    let illustrator: String?
    let url: String?
    let id: String?
    let sha256: String?
    let license: String?
    let licenseUrl: String?
    let latitude: Double?
    let longitude: Double?

    init(from decoder: Decoder) throws {
        let fields = try decoder.container(keyedBy: CodingKeys.self)
        place = try fields.decode(String.self, forKey: .place)
        country = try fields.decode(String.self, forKey: .country)
        placeZh = try fields.decodeIfPresent(String.self, forKey: .placeZh)
        countryZh = try fields.decodeIfPresent(String.self, forKey: .countryZh)
        photographer = try fields.decodeIfPresent(String.self, forKey: .photographer)
        illustrator = try fields.decodeIfPresent(String.self, forKey: .illustrator)
        url = try fields.decodeIfPresent(String.self, forKey: .url)
        id = try fields.decodeIfPresent(String.self, forKey: .id)
        sha256 = try fields.decodeIfPresent(String.self, forKey: .sha256)
        license = try fields.decodeIfPresent(String.self, forKey: .license)
        licenseUrl = try fields.decodeIfPresent(String.self, forKey: .licenseUrl)
        // A missing pair is a legacy credit. A partial pair or null is a data error.
        if fields.contains(.latitude) || fields.contains(.longitude) {
            latitude = try fields.decode(Double.self, forKey: .latitude)
            longitude = try fields.decode(Double.self, forKey: .longitude)
        } else {
            latitude = nil
            longitude = nil
        }
    }

    var licenseLine: String? {
        guard let name = license, let link = licenseUrl else { return nil }
        return "\(name) · \(link)"
    }

    var location: String {
        localized("\(place) · \(country)", "\(placeZh ?? place) · \(countryZh ?? country)")
    }

    var creator: String { photographer ?? illustrator ?? "" }
    var byline: String {
        if let artist = illustrator {
            return localized("Art by \(artist)", "插画  \(artist)")
        }
        return localized("Photo by \(creator)", "摄影  \(creator)")
    }

    func validate() throws {
        if let lat = latitude, let lon = longitude,
           !(-90...90).contains(lat) || !(-180...180).contains(lon) {
            throw Failure(localized("Check latitude (−90…90) and longitude (−180…180).",
                                    "请核对纬度（−90…90）和经度（−180…180）。"))
        }
        guard (photographer == nil) != (illustrator == nil) else {
            throw Failure(localized("Specify either photographer or illustrator.",
                                    "请填写 photographer 或 illustrator，两者只选其一。"))
        }
        guard (license == nil) == (licenseUrl == nil) else {
            throw Failure(localized("Supply license and license_url together.",
                                    "请同时填写 license 和 license_url。"))
        }
        // Joiners are part of the spelling of names in scripts such as Persian.
        // Keep terminal controls, line breaks and bidi overrides out of the output.
        let forbidden = CharacterSet.controlCharacters.union(.newlines)
            .subtracting(CharacterSet(charactersIn: "\u{200C}\u{200D}"))
        for text in [place, country, creator, placeZh, countryZh, license].compactMap({ $0 }) {
            guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  text.count <= 100,
                  text.rangeOfCharacter(from: forbidden) == nil
            else { throw Failure(localized("Use short, nonempty, single-line credits.",
                                           "署名各项须为单行，不能为空，最多 100 个字符。")) }
        }
        for url in [url, licenseUrl].compactMap({ $0 }) {
            guard url.rangeOfCharacter(from: .controlCharacters.union(.newlines)) == nil,
                  let link = URLComponents(string: url), link.scheme == "https",
                  link.host?.isEmpty == false, link.user == nil, link.password == nil
            else { throw Failure(localized("Photo and license links must use HTTPS.",
                                           "作品和许可链接请使用 HTTPS 地址。")) }
        }
    }
}

func creditDecoder() -> JSONDecoder {
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    return decoder
}

func readCatalog(_ catalog: URL) throws -> [Credit] {
    guard let entries = try? creditDecoder().decode([Credit].self, from: Data(contentsOf: catalog)) else {
        throw Failure(localized("Could not read the photo catalog.", "无法读取照片清单。"))
    }
    return entries
}

// Browsing the bundled index never opens the gallery or contacts a photo host.
func showPlaces(_ catalog: URL, query: String) throws {
    let needle = query.trimmingCharacters(in: .whitespacesAndNewlines)
    var results = [String]()
    for entry in try readCatalog(catalog) {
        try entry.validate()
        guard let id = entry.id, let url = entry.url,
              id.range(of: #"^[a-zA-Z0-9_-]{11}$"#, options: .regularExpression) != nil
        else { throw Failure(localized("Check the catalog ID and URL.", "请检查清单中的作品 ID 和网址。")) }
        let en = "\(entry.place) · \(entry.country)"
        let zh = [entry.placeZh, entry.countryZh].compactMap { $0 }.joined(separator: " · ")
        let fields = [en, zh, entry.creator, id]
        guard needle.isEmpty || fields.contains(where: {
            $0.range(of: needle, options: [.caseInsensitive, .diacriticInsensitive]) != nil
        }) else { continue }
        let title = zh.isEmpty ? en : localized("\(en) / \(zh)", "\(zh) / \(en)")
        let terms = entry.licenseLine.map { "\n  " + $0 } ?? ""
        results.append("\(title)\n  \(entry.byline)    \(id).jpg\n  \(url)\(terms)")
    }
    guard !results.isEmpty else {
        throw Failure(localized("No match. Try ghostbg places to browse all entries.",
                                "没有匹配的地点。运行 ghostbg places 可查看完整清单。"))
    }
    print(results.joined(separator: "\n\n"))
}

func digest(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}

func match(_ photo: URL, _ hash: String, _ catalog: URL, loaded: [Credit]? = nil) throws -> Credit? {
    // A local sidecar is a deliberate override. Never infer a byline from a place name.
    let sidecar = photo.appendingPathExtension("json")
    if FileManager.default.fileExists(atPath: sidecar.path) {
        let info = try sidecar.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true,
              let size = info.fileSize, size <= 16384,
              let entry = try? creditDecoder().decode(Credit.self, from: Data(contentsOf: sidecar))
        else { throw Failure(localized("Check the format and fields in \(sidecar.lastPathComponent).",
                                       "请检查 \(sidecar.lastPathComponent) 的格式和字段。")) }
        return entry
    }
    let entries = try loaded ?? readCatalog(catalog)
    if let exact = entries.first(where: { $0.sha256 == hash }) { return exact }
    var stem = photo.deletingPathExtension().lastPathComponent
    if stem.hasSuffix("-unsplash") { stem.removeLast("-unsplash".count) }
    return entries.first { credit in
        guard let id = credit.id else { return false }
        return stem == id || stem.hasSuffix("-" + id)
    }
}

func fontName(_ candidates: [String]) -> String {
    for name in candidates {
        let font = CTFontCreateWithName(name as CFString, 12, nil)
        if CTFontCopyPostScriptName(font) as String == name { return name }
    }
    return "Helvetica"
}

// Measure ink, including swashes and descenders, so all right edges line up.
struct Lettering {
    let line: CTLine
    let ink: CGRect

    init(_ text: String, face: String, size: CGFloat, width: CGFloat,
         tracking: CGFloat = 0, color: CGColor) {
        func typeset(_ pointSize: CGFloat) -> (CTLine, CGRect) {
            var attributes: [NSAttributedString.Key: Any] = [
                NSAttributedString.Key(kCTFontAttributeName as String):
                    CTFontCreateWithName(face as CFString, pointSize, nil),
                NSAttributedString.Key(kCTForegroundColorAttributeName as String): color
            ]
            if tracking != 0 {
                attributes[NSAttributedString.Key(kCTKernAttributeName as String)] = tracking * pointSize
            }
            let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
            return (line, CTLineGetBoundsWithOptions(line, .useGlyphPathBounds))
        }
        let initial = typeset(size)
        (line, ink) = initial.1.width > width ? typeset(size * width / initial.1.width) : initial
    }

    func draw(in context: CGContext, right: CGFloat, bottom: CGFloat) {
        context.textPosition = CGPoint(x: right - ink.maxX, y: bottom - ink.minY)
        CTLineDraw(line, context)
    }
}

func drawSignature(_ credit: Credit, in context: CGContext, width w: CGFloat, height h: CGFloat) {
    // The shorter dimension bounds the mark on panoramas and portrait photos.
    let unit = min(w / 1600, h / 960)
    let right = w - 52 * unit
    let bottom = 40 * unit
    let maxWidth = 495 * unit
    let script = fontName(["SnellRoundhand-Bold", "SignPainter-HouseScript", "Apple-Chancery", "Times-Italic"])
    let sans = fontName(chinese ? ["PingFangSC-Medium", "PingFangSC-Regular", "STHeitiSC-Medium"]
                                : ["AvenirNext-Medium", "HelveticaNeue-Medium", "Helvetica"])
    let ink: CGFloat = look == .focus ? 0.62 : 1
    let ivory = CGColor(red: 1, green: 0.986, blue: 0.945, alpha: ink)
    let gold = CGColor(red: 1, green: 0.89, blue: 0.71, alpha: ink)
    // The long entry strokes in roundhand can fill an ordinary word space.
    let title = credit.place.replacingOccurrences(of: " ", with: " \u{2009}")
    let place = Lettering(title, face: script, size: 78 * unit, width: maxWidth, color: ivory)
    let byline = Lettering(credit.byline, face: sans,
                            size: 23 * unit, width: maxWidth, tracking: 0.018, color: ivory)
    // Keep the handwritten title. Avoid repeating it when a sidecar omits place_zh.
    let caption = credit.placeZh == nil ? credit.countryZh ?? credit.country : credit.location
    let country = Lettering(localized(credit.country.uppercased(), caption), face: sans,
                             size: (chinese ? 24 : 19) * unit, width: maxWidth - 68 * unit,
                             tracking: chinese ? 0.08 : 0.21, color: gold)
    let middle = bottom + byline.ink.height + 18 * unit
    let top = middle + place.ink.height + 15 * unit
    let span = max(place.ink.width, byline.ink.width, country.ink.width + 68 * unit)
    let height = top + country.ink.height - bottom

    // Feather a small vignette behind the lettering, including on snowy skies.
    let space = CGColorSpaceCreateDeviceRGB()
    let shades: [CGFloat] = [0.02, 0.03, 0.06, 0.65, 0.02, 0.03, 0.06, 0.48, 0.02, 0.03, 0.06, 0]
    if let gradient = CGGradient(colorSpace: space, colorComponents: shades,
                                 locations: [0, 0.56, 1], count: 3) {
        context.saveGState()
        context.translateBy(x: right - span * 0.42, y: bottom + height * 0.40)
        context.scaleBy(x: span * 1.13, y: height * 1.5)
        context.drawRadialGradient(gradient, startCenter: .zero, startRadius: 0,
                                   endCenter: .zero, endRadius: 1, options: [])
        context.restoreGState()
    }

    if let lat = credit.latitude, let lon = credit.longitude {
        Locator.draw(in: context, latitude: lat, longitude: lon, ink: ink, unit: unit,
                     right: right, bottom: top + country.ink.height + 20 * unit)
    }
    context.textMatrix = .identity
    context.setShadow(offset: CGSize(width: 0, height: -1.6 * unit), blur: 4 * unit,
                      color: CGColor(gray: 0, alpha: 0.90))
    country.draw(in: context, right: right, bottom: top)
    let x = right - country.ink.width - 14 * unit
    let y = top + country.ink.height / 2
    context.setStrokeColor(gold)
    context.setLineWidth(1.3 * unit)
    context.move(to: CGPoint(x: x - 35 * unit, y: y))
    context.addLine(to: CGPoint(x: x, y: y))
    context.strokePath()
    // A tiny compass star at the end of the rule.
    context.saveGState()
    context.translateBy(x: x - 48 * unit, y: y)
    context.scaleBy(x: unit, y: unit)
    context.setFillColor(gold)
    context.move(to: CGPoint(x: 0, y: 8))
    for _ in 0..<4 {
        context.addQuadCurve(to: CGPoint(x: 8, y: 0), control: CGPoint(x: 1, y: 1))
        context.rotate(by: -.pi / 2)
    }
    context.fillPath()
    context.restoreGState()
    place.draw(in: context, right: right, bottom: middle)
    byline.draw(in: context, right: right, bottom: bottom)
}

// Work on the private RGBA copy, before adding the caption. Apply a soft
// highlight roll-off in the reading area, preserving hue and small shadows.
// The first row of bitmap storage is the top of the displayed image.
func tone(_ context: CGContext, style: Look) {
    guard let base = context.data else { return }
    let w = context.width, h = context.height
    let stride = context.bytesPerRow
    let saturation: Float = style == .vivid ? 1.14 : (style == .focus ? 0.78 : 1.02)
    let columns: [Float] = (0..<w).map {
        let x = Float($0) / Float(w)
        return 1 - x * x * (3 - 2 * x)
    }
    for y in 0..<h {
        let row = base.advanced(by: stride * y).assumingMemoryBound(to: UInt8.self)
        let top = 1 - Float(y) / Float(h)
        for x in 0..<w {
            let pixel = row.advanced(by: 4 * x)
            let r = Float(pixel[0]), g = Float(pixel[1]), b = Float(pixel[2])
            let luma = 0.213 * r + 0.715 * g + 0.072 * b
            let mask = 0.69 * columns[x] + 0.31 * top
            let bright = max(0, (luma - 82) / 173)
            let gain: Float
            switch style {
            case .focus:
                gain = 0.63 - mask * 0.13 - 0.15 * bright
            case .comfort:
                gain = 1.09 - mask * 0.13 - bright * (0.16 + mask * 0.23)
            case .vivid:
                gain = 1 + 0.52 * (1 - luma / 255) - mask * 0.09 * bright
            }
            let alpha = Float(pixel[3])
            func output(_ channel: Float) -> UInt8 {
                UInt8(min(alpha, max(0, gain * (luma + (channel - luma) * saturation))) + 0.5)
            }
            pixel[0] = output(r)
            pixel[1] = output(g)
            pixel[2] = output(b)
        }
    }
}

func artwork(_ data: Data, _ credit: Credit, maxSize: Int = 5120) throws -> CGImage {
    // ImageIO handles EXIF orientation. Cap large camera files at 5K on the long edge.
    let options: [CFString: Any] = [
        kCGImageSourceCreateThumbnailFromImageAlways: true,
        kCGImageSourceCreateThumbnailWithTransform: true,
        kCGImageSourceThumbnailMaxPixelSize: maxSize
    ]
    guard let source = CGImageSourceCreateWithData(data as CFData, nil),
          let photo = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary),
          let space = CGColorSpace(name: CGColorSpace.sRGB),
          let context = CGContext(data: nil, width: photo.width, height: photo.height,
                                  bitsPerComponent: 8, bytesPerRow: 0, space: space,
                                  bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue |
                                              CGImageAlphaInfo.premultipliedLast.rawValue)
    else { throw Failure(localized("Could not decode the photograph.", "无法解码照片。")) }
    let rect = CGRect(x: 0, y: 0, width: photo.width, height: photo.height)
    context.draw(photo, in: rect)
    tone(context, style: look)
    drawSignature(credit, in: context, width: rect.width, height: rect.height)
    guard let result = context.makeImage() else {
        throw Failure(localized("Could not draw the image.", "无法绘制图片。"))
    }
    return result
}

func render(_ data: Data, _ credit: Credit, to output: URL, png: Bool) throws {
    let result = try artwork(data, credit)
    let encoded = NSMutableData()
    let type = png ? "public.png" : "public.jpeg"
    guard let dest = CGImageDestinationCreateWithData(encoded, type as CFString, 1, nil)
    else { throw Failure(localized("Could not create the signed copy.", "无法创建署名副本。")) }
    // Carry the byline and source forward without copying camera, owner or GPS data.
    var metadata: [CFString: Any] = [:]
    if !png {
        let location = "\(credit.place), \(credit.country)"
        var iptc: [CFString: Any] = [kCGImagePropertyIPTCByline: [credit.creator],
                                     kCGImagePropertyIPTCObjectName: location]
        if let url = credit.url { iptc[kCGImagePropertyIPTCSource] = url }
        if let terms = credit.licenseLine {
            iptc[kCGImagePropertyIPTCCopyrightNotice] = "\(credit.creator) · \(terms)"
        }
        metadata[kCGImageDestinationLossyCompressionQuality] = 0.94
        metadata[kCGImagePropertyIPTCDictionary] = iptc
        let changes = credit.latitude == nil ? "color adjustments and caption"
                                             : "color adjustments and caption with locator map"
        metadata[kCGImagePropertyTIFFDictionary] = [
            kCGImagePropertyTIFFArtist: credit.creator,
            kCGImagePropertyTIFFImageDescription: [location, credit.url, credit.licenseLine,
                "Window Seat · \(look.rawValue) · \(changes)"]
                .compactMap { $0 }.joined(separator: " | ")
        ]
    }
    CGImageDestinationAddImage(dest, result, metadata as CFDictionary)
    guard CGImageDestinationFinalize(dest) else {
        throw Failure(localized("Could not encode the signed copy.", "无法编码署名副本。"))
    }
    try (encoded as Data).write(to: output, options: .atomic)
}
