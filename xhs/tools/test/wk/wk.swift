import Cocoa
import WebKit
// wk <网址> <注入.js> <脚本.js> <输出目录> <最多几秒> [缩放]：真的 WebKit，不抢焦点；脚本里 await snap(name, dataURL) 存图、say(...) 打印
let A = CommandLine.arguments
let url = URL(string: A[1])!, inject = try! String(contentsOfFile: A[2], encoding: .utf8), script = try! String(contentsOfFile: A[3], encoding: .utf8), out = A[4], maxT = Double(A[5])!, dpr = A.count > 6 ? Double(A[6])! : 2
func foot(_ pid: Int32) -> [Int] { var i = rusage_info_v4(); let r = withUnsafeMutablePointer(to: &i) { $0.withMemoryRebound(to: rusage_info_t?.self, capacity: 1) { proc_pid_rusage(pid, RUSAGE_INFO_V4, $0) } }; return r == 0 ? [Int(i.ri_phys_footprint / 1048576), Int(i.ri_lifetime_max_phys_footprint / 1048576)] : [-1, -1] }
final class H: NSObject, WKScriptMessageHandlerWithReply, WKNavigationDelegate, WKUIDelegate {
  var wv: WKWebView!; var ran = false
  func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage, replyHandler r: @escaping (Any?, String?) -> Void) {
    guard let d = m.body as? [String: Any] else { r(nil, "bad"); return }
    if let s = d["say"] as? String { print(s); fflush(stdout); r(1, nil); return }
    if let v = d["win"] as? Bool { if v { win.orderBack(nil) } else { win.orderOut(nil) }; r(1, nil); return }
    if d["mem"] != nil { func pid(_ k: String) -> Int32 { wv.responds(to: NSSelectorFromString(k)) ? (wv.value(forKey: k) as? NSNumber)?.int32Value ?? 0 : 0 }; r(["网页": foot(pid("_webProcessIdentifier")), "显卡": foot(pid("_gpuProcessIdentifier"))], nil); return }
    if let n = d["snap"] as? String {
      if let u = d["data"] as? String, let i = u.range(of: ","), let b = Data(base64Encoded: String(u[i.upperBound...])) { try? b.write(to: URL(fileURLWithPath: out + "/" + n)); r(1, nil); return }
      wv.takeSnapshot(with: nil) { im, e in if let t = im?.tiffRepresentation, let p = NSBitmapImageRep(data: t)?.representation(using: .png, properties: [:]) { try? p.write(to: URL(fileURLWithPath: out + "/" + n)) }; r(1, nil) }; return }
    r(nil, "unknown") }
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) { if ran { return }; ran = true
    w.callAsyncJavaScript(script, arguments: [:], in: nil, in: .page) { res in switch res { case .success(let v): print("结果", v); case .failure(let e): print("脚本出错", e) }; fflush(stdout); NSApp.terminate(nil) } }
  func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { print("加载失败", e); NSApp.terminate(nil) }
  func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { print("加载失败", e); NSApp.terminate(nil) }
  func webViewWebContentProcessDidTerminate(_ w: WKWebView) { print("网页进程崩溃"); fflush(stdout); NSApp.terminate(nil) } }
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let act = ProcessInfo.processInfo.beginActivity(options: [.userInitiated, .latencyCritical], reason: "test") // 不让系统给它降速
let cfg = WKWebViewConfiguration(), h = H(); cfg.mediaTypesRequiringUserActionForPlayback = []; cfg.websiteDataStore = .nonPersistent()
cfg.userContentController.addUserScript(WKUserScript(source: inject, injectionTime: .atDocumentStart, forMainFrameOnly: true))
cfg.userContentController.addScriptMessageHandler(h, contentWorld: .page, name: "wk")
let win = NSWindow(contentRect: NSRect(x: -2000, y: 0, width: 390, height: 844), styleMask: [.borderless], backing: .buffered, defer: false)
let wv = WKWebView(frame: NSRect(x: 0, y: 0, width: 390, height: 844), configuration: cfg); h.wv = wv; wv.navigationDelegate = h; wv.uiDelegate = h
wv.customUserAgent = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
for (k, v) in [("windowOcclusionDetectionEnabled", false as Any), ("overrideDeviceScaleFactor", dpr as Any)] { let s = NSSelectorFromString("_set" + k.prefix(1).uppercased() + k.dropFirst() + ":"); if wv.responds(to: s) { wv.setValue(v, forKey: k) } else { print("没有", k) } }
win.contentView = wv; win.ignoresMouseEvents = true; win.orderBack(nil)
wv.load(URLRequest(url: url))
DispatchQueue.main.asyncAfter(deadline: .now() + maxT) { print("超时"); fflush(stdout); NSApp.terminate(nil) }
app.run()
