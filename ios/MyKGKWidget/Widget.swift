import SwiftUI
import WidgetKit

/// Az adatok.json szükséges része. Az app és a widget nem oszt meg semmit egymással, mindkettő a nyilvános adatfájlt olvassa.
struct Feed: Decodable {
    struct Parts: Decodable { let menetrend: Semester }
    struct Semester: Decodable { let sorok: [Row] }
    struct Row: Decodable { let n: String; let a: String; let b: String; let off: Int?; let elo: Int? }
    let reszek: Parts
}

struct Source: Decodable { let nev: String; let cim: String }

struct Deadline: Hashable {
    let name: String
    let start: Date
    let end: Date
}

struct Entry: TimelineEntry {
    let date: Date
    let items: [Deadline]
}

enum Store {
    static let hungarian = Locale.preferredLanguages.first?.hasPrefix("hu") ?? true
    static let locale = Locale(identifier: hungarian ? "hu_HU" : "en_GB")
    static let english = ["Tárgyfelvétel": "Course registration", "Regisztrációs hét": "Registration week", "Első óra": "First class",
                          "Vizsgák": "Exam period", "Záróvizsgák": "Final exams"]
    static func text(_ hu: String, _ en: String) -> String { hungarian ? hu : en }

    static func bundled<T: Decodable>(_ name: String, _ type: T.Type) -> T? {
        guard let url = Bundle.main.url(forResource: name, withExtension: "json"), let data = try? Data(contentsOf: url) else { return nil }
        return try? JSONDecoder().decode(type, from: data)
    }

    static let source = bundled("forras", Source.self)

    static func day(_ text: String) -> Date? {
        let p = text.split(separator: "-").compactMap { Int($0) }
        guard p.count == 3 else { return nil }
        return Calendar.current.date(from: DateComponents(year: p[0], month: p[1], day: p[2]))
    }

    static func deadlines(_ feed: Feed) -> [Deadline] {
        feed.reszek.menetrend.sorok.filter { $0.off == nil }.compactMap { row in
            guard let a = day(row.a), let b = day(row.b) else { return nil }
            var name = hungarian ? row.n : english[row.n] ?? row.n
            if row.n == "Vizsgák", hungarian { name = "Vizsgaidőszak" }
            if row.elo != nil { name = text("Előzetes tárgyfelvétel", "Early course registration") }
            return Deadline(name: name, start: a, end: b)
        }.sorted { $0.start < $1.start }
    }

    static func local() -> [Deadline] { bundled("alap", Feed.self).map(deadlines) ?? [] }

    static func fresh() async -> [Deadline] {
        guard let source, let url = URL(string: source.cim), url.scheme == "https",
              let (data, response) = try? await URLSession.shared.data(from: url),
              (response as? HTTPURLResponse)?.statusCode == 200,
              let feed = try? JSONDecoder().decode(Feed.self, from: data) else { return local() }
        let items = deadlines(feed)
        return items.isEmpty ? local() : items
    }
}

struct Provider: TimelineProvider {
    private func entry(_ items: [Deadline], _ date: Date) -> Entry {
        let today = Calendar.current.startOfDay(for: date)
        return Entry(date: date, items: Array(items.filter { $0.end >= today }.prefix(3)))
    }

    func placeholder(in context: Context) -> Entry { entry(Store.local(), .now) }

    func getSnapshot(in context: Context, completion: @escaping @Sendable (Entry) -> Void) {
        completion(entry(Store.local(), .now))
    }

    func getTimeline(in context: Context, completion: @escaping @Sendable (Timeline<Entry>) -> Void) {
        Task {
            let items = await Store.fresh()
            let midnight = Calendar.current.startOfDay(for: .now)
            // Éjfélkor magától átvált a következő napra, naponta egyszer frissít.
            let days = (1...6).compactMap { Calendar.current.date(byAdding: .day, value: $0, to: midnight) }
            completion(Timeline(entries: [entry(items, .now)] + days.map { entry(items, $0) },
                                policy: .after(Date(timeIntervalSinceNow: 86_400))))
        }
    }
}

struct DeadlineView: View {
    @Environment(\.widgetFamily) private var family
    let entry: Entry

    private func when(_ item: Deadline) -> String {
        let today = Calendar.current.startOfDay(for: entry.date)
        if item.start <= today { return item.start == item.end ? Store.text("ma", "today") : Store.text("most tart", "on now") }
        let days = Calendar.current.dateComponents([.day], from: today, to: item.start).day ?? 0
        return days == 1 ? Store.text("holnap", "tomorrow") : Store.text("\(days) nap múlva", "in \(days) days")
    }

    private func date(_ item: Deadline) -> String {
        item.start.formatted(Date.FormatStyle(locale: Store.locale).month(.abbreviated).day())
    }

    var body: some View {
        content
            .containerBackground(Color(red: 8 / 255, green: 38 / 255, blue: 91 / 255), for: .widget)
            .widgetURL(URL(string: "mykgk://felev"))
    }

    @ViewBuilder private var content: some View {
        if let next = entry.items.first {
            if family == .accessoryRectangular {
                VStack(alignment: .leading) {
                    Text(next.name).font(.headline).lineLimit(2)
                    Text(when(next)).font(.subheadline)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            } else {
                VStack(alignment: .leading, spacing: 4) {
                    Text(Store.source?.nev ?? "").font(.caption.bold()).foregroundStyle(Color(red: 105 / 255, green: 247 / 255, blue: 236 / 255))
                    Text(next.name).font(.headline).foregroundStyle(.white).lineLimit(2).minimumScaleFactor(0.8)
                    Text(date(next) + " · " + when(next)).font(.subheadline).foregroundStyle(.white.opacity(0.85)).minimumScaleFactor(0.8)
                    Spacer(minLength: 0)
                    if family == .systemMedium {
                        ForEach(entry.items.dropFirst(), id: \.self) { item in
                            HStack {
                                Text(item.name).lineLimit(1)
                                Spacer()
                                Text(date(item))
                            }
                            .font(.footnote).foregroundStyle(.white.opacity(0.85))
                        }
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            }
        } else {
            Text(Store.text("Ebben a félévben nincs több időpont.", "No more dates this semester.")).font(.footnote).foregroundStyle(.white)
        }
    }
}

@main
struct DeadlineWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "hatarido", provider: Provider()) { DeadlineView(entry: $0) }
            .configurationDisplayName(Store.text("Következő határidő", "Next deadline"))
            .description(Store.text("A félév közelgő időpontjai a kari honlapról.", "Upcoming semester dates from the faculty website."))
            .supportedFamilies([.systemSmall, .systemMedium, .accessoryRectangular])
    }
}
