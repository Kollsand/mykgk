import BackgroundTasks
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
        .backgroundTask(.appRefresh(NewsWatch.id)) { await NewsWatch.check() }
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
            case "hirek":
                Task { replyHandler(await NewsWatch.set(body), nil) }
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

        /// A határidő előtti napon 9 órára, az órák elé fél órával időzít, csak a telefonon. Az iPhone legfeljebb 64 jelzést tárol, ezért a legközelebbiek kerülnek be. Engedélyt csak a kapcsoló megérintésekor kér.
        private func remind(_ body: [String: Any]) async -> String {
            let center = UNUserNotificationCenter.current()
            guard body["be"] as? Bool == true else { center.removeAllPendingNotificationRequests(); return "ok" }
            if body["kerdez"] as? Bool == true {
                _ = try? await center.requestAuthorization(options: [.alert, .sound])
            }
            guard await center.notificationSettings().authorizationStatus == .authorized else { return "tiltva" }
            center.removeAllPendingNotificationRequests()
            var zone = Calendar(identifier: .gregorian)
            zone.timeZone = TimeZone(identifier: "Europe/Budapest") ?? .current
            var plan: [(at: Date, request: UNNotificationRequest)] = []
            for item in body["lista"] as? [[String: Any]] ?? [] {
                guard let parts = Self.day(item["a"]), let date = Calendar.current.date(from: parts),
                      let before = Calendar.current.date(byAdding: .day, value: -1, to: date) else { continue }
                var when = Calendar.current.dateComponents([.year, .month, .day], from: before)
                when.hour = 9
                let content = UNMutableNotificationContent()
                content.title = item["cim"] as? String ?? ""
                content.body = item["szoveg"] as? String ?? ""
                content.sound = .default
                if let target = item["oldal"] as? String { content.userInfo = ["oldal": target] }
                plan.append((Calendar.current.date(from: when) ?? before,
                             UNNotificationRequest(identifier: "\(content.title)-\(item["a"] ?? "")", content: content,
                                                   trigger: UNCalendarNotificationTrigger(dateMatching: when, repeats: false))))
            }
            for item in body["orak"] as? [[String: Any]] ?? [] {
                guard let start = item["kezdet"] as? String, start.count == 16, let parts = Self.day(start.prefix(10).description),
                      let hour = Int(start.dropFirst(11).prefix(2)), let minute = Int(start.suffix(2)) else { continue }
                var local = parts
                local.hour = hour
                local.minute = minute
                guard let at = zone.date(from: local)?.addingTimeInterval(-1800), at > Date() else { continue }
                var when = zone.dateComponents([.year, .month, .day, .hour, .minute], from: at)
                when.timeZone = zone.timeZone
                let content = UNMutableNotificationContent()
                content.title = item["cim"] as? String ?? ""
                content.body = item["szoveg"] as? String ?? ""
                content.sound = .default
                content.userInfo = ["oldal": "oraim"]
                plan.append((at, UNNotificationRequest(identifier: "ora-\(start)-\(content.title)", content: content,
                                                       trigger: UNCalendarNotificationTrigger(dateMatching: when, repeats: false))))
            }
            for entry in plan.filter({ $0.at > Date() }).sorted(by: { $0.at < $1.at }).prefix(64) { try? await center.add(entry.request) }
            return "ok"
        }

        nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter,
                                                didReceive response: UNNotificationResponse) async {
            await show(response.notification.request.content.userInfo["oldal"] as? String ?? "hataridoim")
        }

        nonisolated func userNotificationCenter(_ center: UNUserNotificationCenter,
                                                willPresent notification: UNNotification) async -> UNNotificationPresentationOptions {
            [.banner, .sound]
        }
    }
}

/// Új hír és esemény figyelése szerver nélkül. A rendszer dönti el, mikor engedi futni; hét nap alatt legfeljebb kétszer szól.
enum NewsWatch {
    static let id = "hu.kgkiranytu.proba.hirek"
    private static let weekly = 2

    static func set(_ body: [String: Any]) async -> String {
        let on = body["hirek"] as? Bool == true || body["esemenyek"] as? Bool == true
        let center = UNUserNotificationCenter.current()
        if on, body["kerdez"] as? Bool == true { _ = try? await center.requestAuthorization(options: [.alert, .sound]) }
        let store = UserDefaults.standard
        store.set(body["hirek"] as? Bool == true, forKey: "hir.hirek")
        store.set(body["esemenyek"] as? Bool == true, forKey: "hir.esemenyek")
        store.set(body["en"] as? Bool == true, forKey: "hir.en")
        store.set(body["latott"] as? [String] ?? [], forKey: "hir.latott")
        store.set(body["url"] as? String, forKey: "hir.url")
        guard on else { BGTaskScheduler.shared.cancel(taskRequestWithIdentifier: id); return "ok" }
        guard await center.notificationSettings().authorizationStatus == .authorized else { return "tiltva" }
        schedule()
        return "ok"
    }

    private static func schedule() {
        let request = BGAppRefreshTaskRequest(identifier: id)
        request.earliestBeginDate = Date(timeIntervalSinceNow: 6 * 3600)
        try? BGTaskScheduler.shared.submit(request)
    }

    static func check() async {
        let store = UserDefaults.standard
        let news = store.bool(forKey: "hir.hirek"), events = store.bool(forKey: "hir.esemenyek")
        guard news || events else { return }
        schedule()
        guard let url = URL(string: store.string(forKey: "hir.url") ?? ""), url.scheme == "https",
              let (data, reply) = try? await URLSession.shared.data(from: url), (reply as? HTTPURLResponse)?.statusCode == 200,
              let root = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let parts = root["reszek"] as? [String: Any] else { return }
        var seen = store.stringArray(forKey: "hir.latott") ?? []
        var fresh: [(link: String, title: String)] = []
        if news {
            for row in parts["hirek"] as? [[Any]] ?? [] where row.count > 1 {
                if let title = row[0] as? String, let link = row[1] as? String { fresh.append((link, title)) }
            }
        }
        let newsCount = fresh.filter { !seen.contains($0.link) }.count
        if events {
            for row in parts["esemenyek"] as? [[String: Any]] ?? [] {
                if let title = row["n"] as? String, let link = row["u"] as? String { fresh.append((link, title)) }
            }
        }
        fresh.removeAll { seen.contains($0.link) }
        let now = Date().timeIntervalSince1970
        var sent = (store.array(forKey: "hir.mikor") as? [Double] ?? []).filter { now - $0 < 7 * 86400 }
        guard let first = fresh.first, sent.count < weekly,
              await UNUserNotificationCenter.current().notificationSettings().authorizationStatus == .authorized else { return }
        let en = store.bool(forKey: "hir.en")
        let content = UNMutableNotificationContent()
        content.title = fresh.count == 1 ? (en ? "New from the faculty" : "Új a Karon")
            : (en ? "\(fresh.count) new items from the faculty" : "\(fresh.count) újdonság a Karon")
        content.body = first.title
        content.sound = .default
        content.userInfo = ["oldal": newsCount == 0 ? "esemenyek" : "hirek"]
        try? await UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: "hirek-\(Int(now))", content: content, trigger: nil))
        seen += fresh.map(\.link)
        sent.append(now)
        store.set(seen, forKey: "hir.latott")
        store.set(sent, forKey: "hir.mikor")
    }
}
