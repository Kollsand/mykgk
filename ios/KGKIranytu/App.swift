import EventKitUI
import SwiftUI
import UserNotifications
import WebKit

@main
struct KGKIranytuApp: App {
    // Indításkor is kérhető oldal (-oldal felev), a képernyőképekhez.
    @State private var page: String? = UserDefaults.standard.string(forKey: "oldal")

    var body: some Scene {
        WindowGroup {
            WebApp(page: page)
                .ignoresSafeArea()
                // A widget a félévi határidőkhöz visz.
                .onOpenURL { url in page = url.host() }
        }
    }
}

/// A teljes tartalom a csomagban van, net nélkül is működik. A külső linkek a Safariban nyílnak.
struct WebApp: UIViewRepresentable {
    static let home = URL(string: "https://localhost.kgk/index.html")!
    var page: String?

    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.userContentController.addScriptMessageHandler(context.coordinator, contentWorld: .page, name: "kgk")
        let view = WKWebView(frame: .zero, configuration: config)
        view.navigationDelegate = context.coordinator
        view.uiDelegate = context.coordinator
        view.allowsBackForwardNavigationGestures = true
        // A biztonsági sávokat az oldal maga kezeli (env), különben rövid oldalon feljebb csúszik az alsó menü.
        view.scrollView.contentInsetAdjustmentBehavior = .never
        context.coordinator.view = view
        UNUserNotificationCenter.current().delegate = context.coordinator
        if let file = Bundle.main.url(forResource: "index", withExtension: "html"),
           let html = try? String(contentsOf: file, encoding: .utf8) {
            view.loadHTMLString(html, baseURL: Self.home)
        }
        return view
    }

    func updateUIView(_ view: WKWebView, context: Context) {
        if let page, page != context.coordinator.shownPage {
            context.coordinator.shownPage = page
            context.coordinator.show(page)
        }
    }

    @MainActor
    final class Coordinator: NSObject, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandlerWithReply,
                             EKEventEditViewDelegate, UNUserNotificationCenterDelegate {
        weak var view: WKWebView?
        var shownPage: String?
        private var loaded = false
        private var waiting: String?
        private let store = EKEventStore()

        func show(_ page: String) {
            guard page.allSatisfy({ $0.isASCII && ($0.isLetter || $0 == "-") }) else { return }
            guard loaded else { waiting = page; return }
            view?.evaluateJavaScript("location.hash='\(page)'")
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            loaded = true
            if let page = waiting { waiting = nil; show(page) }
        }

        // MARK: Külső linkek

        private func open(_ url: URL) {
            if ["https", "http", "mailto", "tel"].contains(url.scheme ?? "") { UIApplication.shared.open(url) }
        }

        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                     decisionHandler: @escaping @MainActor (WKNavigationActionPolicy) -> Void) {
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

        // MARK: Naptár, megosztás, értesítés

        func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage,
                                   replyHandler: @escaping @MainActor (Any?, String?) -> Void) {
            guard message.frameInfo.isMainFrame, let body = message.body as? [String: Any],
                  let kind = body["t"] as? String else { return replyHandler(nil, "ismeretlen") }
            switch kind {
            case "naptar": calendar(body); replyHandler("ok", nil)
            case "megosztas": share(body["szoveg"] as? String ?? ""); replyHandler("ok", nil)
            case "emlekezteto":
                Task { replyHandler(await remind(body), nil) }
            default: replyHandler(nil, "ismeretlen")
            }
        }

        private func present(_ controller: UIViewController) {
            guard let top = view?.window?.rootViewController, top.presentedViewController == nil else { return }
            controller.popoverPresentationController?.sourceView = view
            controller.popoverPresentationController?.sourceRect = CGRect(x: view?.bounds.midX ?? 0, y: view?.bounds.midY ?? 0, width: 1, height: 1)
            top.present(controller, animated: true)
        }

        private static func day(_ text: Any?) -> DateComponents? {
            let parts = (text as? String ?? "").split(separator: "-").compactMap { Int($0) }
            return parts.count == 3 ? DateComponents(year: parts[0], month: parts[1], day: parts[2]) : nil
        }

        /// A rendszer saját ablaka nyílik meg, ezért az app nem kér és nem kap hozzáférést a naptárhoz.
        private func calendar(_ body: [String: Any]) {
            guard let first = Self.day(body["a"]), let last = Self.day(body["b"]),
                  let start = Calendar.current.date(from: first), let end = Calendar.current.date(from: last) else { return }
            let event = EKEvent(eventStore: store)
            event.title = body["cim"] as? String
            event.notes = body["jegyzet"] as? String
            event.startDate = start
            event.endDate = end
            event.isAllDay = true
            let editor = EKEventEditViewController()
            editor.eventStore = store
            editor.event = event
            editor.editViewDelegate = self
            present(editor)
        }

        func eventEditViewController(_ controller: EKEventEditViewController, didCompleteWith action: EKEventEditViewAction) {
            controller.dismiss(animated: true)
        }

        private func share(_ text: String) {
            guard !text.isEmpty else { return }
            present(UIActivityViewController(activityItems: [text], applicationActivities: nil))
        }

        /// A határidő előtti napon 9 órára időzít, csak a telefonon. Engedélyt csak a kapcsoló megérintésekor kér.
        private func remind(_ body: [String: Any]) async -> String {
            let center = UNUserNotificationCenter.current()
            guard body["be"] as? Bool == true else { center.removeAllPendingNotificationRequests(); return "ok" }
            if body["kerdez"] as? Bool == true {
                _ = try? await center.requestAuthorization(options: [.alert, .sound])
            }
            guard await center.notificationSettings().authorizationStatus == .authorized else { return "tiltva" }
            center.removeAllPendingNotificationRequests()
            for item in body["lista"] as? [[String: Any]] ?? [] {
                guard let parts = Self.day(item["a"]), let date = Calendar.current.date(from: parts),
                      let before = Calendar.current.date(byAdding: .day, value: -1, to: date) else { continue }
                var when = Calendar.current.dateComponents([.year, .month, .day], from: before)
                when.hour = 9
                let content = UNMutableNotificationContent()
                content.title = item["cim"] as? String ?? ""
                content.body = item["szoveg"] as? String ?? ""
                content.sound = .default
                try? await center.add(UNNotificationRequest(identifier: "\(content.title)-\(item["a"] ?? "")", content: content,
                                                            trigger: UNCalendarNotificationTrigger(dateMatching: when, repeats: false)))
            }
            return "ok"
        }

        nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter,
                                                didReceive response: UNNotificationResponse) async {
            await show("felev")
        }

        nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter,
                                                willPresent notification: UNNotification) async -> UNNotificationPresentationOptions {
            [.banner, .sound]
        }
    }
}
