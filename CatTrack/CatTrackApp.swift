import SwiftUI
import SwiftData

@main
struct CatTrackApp: App {
    var body: some Scene {
        WindowGroup {
            HomeView()
        }
        .modelContainer(for: [Cat.self, DiaryEntry.self, Reminder.self])
    }
}
