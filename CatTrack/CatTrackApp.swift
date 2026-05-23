import SwiftUI
import SwiftData

@main
struct CatTrackApp: App {
    @StateObject private var languageStore = LanguageStore.shared

    private var appLocale: Locale {
        languageStore.language.locale
    }

    var body: some Scene {
        WindowGroup {
            HomeView()
                .id(languageStore.language.rawValue)
                .environmentObject(languageStore)
                .environment(\.locale, appLocale)
        }
        .modelContainer(for: [Cat.self, DiaryEntry.self, Reminder.self])
    }
}
