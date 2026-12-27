// Command-line entry point. The picker shares the exact same typesetting and tone curve.
import Foundation

func run() throws {
    let args = CommandLine.arguments
    guard args.count == 4 else {
        throw Failure(localized("Expected a catalog and either --places <query> or <photo> <cache|--credit>.",
                                "请提供清单路径，再指定 --places <关键词> 或 <照片> <缓存目录|--credit>。"))
    }
    let catalog = URL(fileURLWithPath: args[1])
    if args[2] == "--places" {
        try showPlaces(catalog, query: args[3])
        return
    }
    let input = URL(fileURLWithPath: args[2])
    let data = try Data(contentsOf: input, options: .mappedIfSafe)
    let hash = digest(data)
    guard let entry = try match(input, hash, catalog) else {
        if args[3] == "--credit" {
            print(localized("No matching credit. Add a .json sidecar beside this photo.",
                            "未找到署名。可在照片旁添加同名 .json 文件，如 coast.jpg.json。"))
        }
        return
    }
    try entry.validate()
    if args[3] == "--credit" {
        print("\(entry.location)\n\(entry.byline)")
        if let url = entry.url { print(url) }
        if let terms = entry.licenseLine { print(terms) }
        return
    }

    let encoder = JSONEncoder()
    encoder.outputFormatting = .sortedKeys
    let label = digest(try encoder.encode(entry))
    let png = data.first == 0x89
    // Bump the style revision whenever the visual design changes.
    let name = "v6-\(look.rawValue)-\(localized("en", "zh"))-\(hash)-\(label)." + (png ? "png" : "jpg")
    let output = URL(fileURLWithPath: args[3], isDirectory: true).appendingPathComponent(name)
    if !FileManager.default.fileExists(atPath: output.path) {
        try render(data, entry, to: output, png: png)
    }
    print(name)
}

@main
enum Signature {
    static func main() {
        do {
            try run()
        } catch let error as Failure {
            FileHandle.standardError.write(Data("ghostbg: \(error)\n".utf8))
            exit(1)
        } catch {
            let message = localized("Could not read or write a local file.", "无法读取或写入本地文件。")
            FileHandle.standardError.write(Data("ghostbg: \(message) (\((error as NSError).code))\n".utf8))
            exit(1)
        }
    }
}
