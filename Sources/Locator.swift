// Natural Earth land is compiled into both executables. No tile requests,
// photo GPS lookups or overlay windows are involved.
import CoreGraphics
import Foundation

enum Locator {
    // Match examples/world.svg. Parallels are straight and meridians curve
    // toward the poles. Quartz counts up from the bottom of the image.
    static func project(latitude: Double, longitude: Double) -> CGPoint {
        let t = latitude / 90
        return CGPoint(x: 500 + 500 * (longitude / 180) * (1 - 0.31 * t * t),
                       y: 240 * (1 + t))
    }

    private static let land: CGPath = {
        let path = CGMutablePath()
        for ring in landRings.split(separator: "\n") {
            let numbers = ring.dropFirst().dropLast().split(separator: " ")
            var points = [CGPoint]()
            for i in stride(from: 0, to: numbers.count - 1, by: 2) {
                if let x = Double(numbers[i]), let y = Double(numbers[i + 1]) {
                    points.append(CGPoint(x: x, y: 480 - y))
                }
            }
            path.addLines(between: points)
            path.closeSubpath()
        }
        return path.copy()!
    }()

    static func draw(in context: CGContext, latitude: Double, longitude: Double, ink: CGFloat,
                     unit: CGFloat, right: CGFloat, bottom: CGFloat) {
        // Keep the silhouette within the rightmost 19% of the source, just
        // above the lettering. Smaller screens crop from the opposite edges.
        context.saveGState()
        defer { context.restoreGState() }
        let scale = 0.244 * unit
        context.translateBy(x: right - 1000 * scale, y: bottom)
        context.scaleBy(x: scale, y: scale)

        // Feather the backing into the photo so ice and clouds remain legible.
        let shades: [CGFloat] = [0.02,0.06,0.11,0.75, 0.02,0.06,0.11,0.55, 0.02,0.06,0.11,0]
        if let fade = CGGradient(colorSpace: CGColorSpaceCreateDeviceRGB(), colorComponents: shades,
                                 locations: [0, 0.53, 1], count: 3) {
            context.saveGState()
            context.translateBy(x: 500, y: 240)
            context.scaleBy(x: 780, y: 435)
            context.drawRadialGradient(fade, startCenter: .zero, startRadius: 0,
                                       endCenter: .zero, endRadius: 1, options: [])
            context.restoreGState()
        }
        context.setShadow(offset: .zero, blur: 3 * unit, color: CGColor(gray: 0, alpha: 0.8))
        context.addPath(land)
        context.setFillColor(red: 0.78, green: 0.895, blue: 0.895, alpha: 0.82 * ink)
        context.fillPath(using: .evenOdd)

        let point = project(latitude: latitude, longitude: longitude)
        func disc(_ radius: CGFloat) -> CGRect {
            CGRect(x: point.x - radius, y: point.y - radius, width: 2 * radius, height: 2 * radius)
        }
        // A light ring, dark rim and warm core work both on land and offshore.
        context.setStrokeColor(red: 1, green: 0.9, blue: 0.65, alpha: 0.95 * ink)
        context.setLineWidth(8)
        context.strokeEllipse(in: disc(42))
        context.setFillColor(red: 0.09, green: 0.11, blue: 0.17, alpha: 1)
        context.fillEllipse(in: disc(32))
        context.setFillColor(red: 1, green: 0.63, blue: 0.2, alpha: min(1, ink + 0.23))
        context.fillEllipse(in: disc(23))
    }
}
