// Rasterize only the bundled vector artwork. Keep all output in the checkout.
import AppKit

let destination = URL(fileURLWithPath: ".build/postcards", isDirectory: true)
try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
for name in ["fuji", "cappadocia", "guilin", "lofoten"] {
    let source = URL(fileURLWithPath: "examples").appendingPathComponent(name)
    let output = destination.appendingPathComponent(name + ".png")
    guard let image = NSImage(contentsOf: source.appendingPathExtension("svg")),
          let bitmap = image.cgImage(forProposedRect: nil, context: nil, hints: nil),
          bitmap.width == 1920, bitmap.height == 1080,
          let data = NSBitmapImageRep(cgImage: bitmap).representation(using: .png, properties: [:])
    else {
        FileHandle.standardError.write(Data("Cannot render / 无法渲染 examples/\(name).svg\n".utf8))
        exit(1)
    }
    let credit = try Data(contentsOf: source.appendingPathExtension("json"))
    try data.write(to: output, options: .atomic)
    try credit.write(to: output.appendingPathExtension("json"), options: .atomic)
}
