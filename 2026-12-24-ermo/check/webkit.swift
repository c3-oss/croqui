// Opens a page in the engine of Safari, in a window that stays off the screen, and runs a script in it.
// webkit <url> <width> <height> <script.js> [picture.png]
import AppKit
import WebKit

let args = CommandLine.arguments
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let size = NSSize(width: Double(args[2])!, height: Double(args[3])!)
let window = NSWindow(contentRect: NSRect(origin: NSPoint(x: -9000, y: -9000), size: size), styleMask: .borderless, backing: .buffered, defer: false)
let config = WKWebViewConfiguration()
config.websiteDataStore = .nonPersistent()
config.mediaTypesRequiringUserActionForPlayback = []
let view = WKWebView(frame: NSRect(origin: .zero, size: size), configuration: config)
// WebKit stops drawing pages that nobody can see.
view.perform(NSSelectorFromString("_setWindowOcclusionDetectionEnabled:"), with: nil)
window.contentView = view
window.orderBack(nil)
let script = try! String(contentsOfFile: args[4], encoding: .utf8)
func play() {
    view.callAsyncJavaScript(script, arguments: [:], in: nil, in: .page) { result in
        switch result {
        case .success(let words): print(words)
        case .failure(let why): print("FAIL the page stopped: \(why)")
        }
        guard args.count > 5 else { exit(0) }
        view.takeSnapshot(with: nil) { image, _ in
            if let tiff = image?.tiffRepresentation, let bits = NSBitmapImageRep(data: tiff) { try? bits.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: args[5])) }
            exit(0)
        }
    }
}
/// A script that begins before the page has come is lost with the empty page.
class Arrival: NSObject, WKNavigationDelegate {
    func webView(_ view: WKWebView, didCommit navigation: WKNavigation!) { play() }
    func webView(_ view: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError why: Error) { print("FAIL the page did not come: \(why)"); exit(1) }
}
let arrival = Arrival()
view.navigationDelegate = arrival
view.load(URLRequest(url: URL(string: args[1])!))
DispatchQueue.main.asyncAfter(deadline: .now() + 150) { print("FAIL the page took too long"); exit(1) }
app.run()
