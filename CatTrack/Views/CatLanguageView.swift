import SwiftUI

struct CatLanguageView: View {
    @EnvironmentObject private var languageStore: LanguageStore
    @Binding var language: AppLanguage

    var body: some View {
        Section(header: Text(localized("Язык"))) {
            Picker(selection: $language, label: Text(localized("Язык кота"))) {
                ForEach(AppLanguage.allCases.filter { $0 != .system }, id: \.self) { lang in
                    Text(lang.displayName).tag(lang)
                }
            }
            .pickerStyle(.menu)
        }
        .id(languageStore.language.rawValue)
    }
}
