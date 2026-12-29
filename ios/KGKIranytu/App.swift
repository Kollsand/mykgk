import SwiftUI
import WebKit

@main
struct KGKIranytuApp: App {
    var body: some Scene {
        WindowGroup { WebApp().ignoresSafeArea() }
    }
}

/// A csomagolt weboldalt mutatja; minden külső link a Safariban vagy a megfelelő alkalmazásban nyílik.
struct WebApp: UIViewRepresentable {
    static let home = URL(string: "https://localhost.kgk/index.html")!

    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> WKWebView {
        let view = WKWebView(frame: .zero)
        view.navigationDelegate = context.coordinator
        view.uiDelegate = context.coordinator
        view.allowsBackForwardNavigationGestures = true
        if let file = Bundle.main.url(forResource: "index", withExtension: "html"),
           let html = try? String(contentsOf: file, encoding: .utf8) {
            view.loadHTMLString(html, baseURL: Self.home)
        }
        return view
    }

    func updateUIView(_ view: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKNavigationDelegate, WKUIDelegate {
        private func open(_ url: URL) {
            if ["https", "http", "mailto", "tel"].contains(url.scheme ?? "") { UIApplication.shared.open(url) }
        }

        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                     decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let url = action.request.url else { return decisionHandler(.cancel) }
            if url.host == WebApp.home.host || url.scheme == "about" { return decisionHandler(.allow) }
            if action.navigationType == .linkActivated { open(url) }
            decisionHandler(.cancel)
        }

        // target="_blank" linkek
        func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                     for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
            if let url = action.request.url { open(url) }
            return nil
        }
    }
}
