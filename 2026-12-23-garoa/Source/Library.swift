import Foundation
import Metal

extension Renderer {
    /// Compiles the shaders with the numbers of the surface styles in front.
    convenience init(_ gpu: MTLDevice, _ resources: URL, output: MTLPixelFormat = .bgra8Unorm, slots: Int = 6, shadows: Int = 4096) throws {
        let styles = Style.allCases.map { "constant int S_\($0) = \($0.rawValue);" }.joined(separator: "\n")
        let source = try String(contentsOf: resources.appendingPathComponent("Garoa.metal"), encoding: .utf8)
        let library = try gpu.makeLibrary(source: source.replacingOccurrences(of: "using namespace metal;", with: "using namespace metal;\n" + styles + "\n#line 3"), options: nil)
        try self.init(gpu, library, output: output, slots: slots, shadows: shadows)
    }
}
