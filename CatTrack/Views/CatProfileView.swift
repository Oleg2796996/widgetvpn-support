import SwiftUI
import SwiftData
import PhotosUI
import UIKit

struct CatProfileView: View {
    @EnvironmentObject private var languageStore: LanguageStore
    @Query private var cats: [Cat]
    @Query private var entries: [DiaryEntry]
    @Query private var reminders: [Reminder]
    @Environment(\.modelContext) private var modelContext
    @State private var showDeleteAlert = false

    var body: some View {
        NavigationStack {
            Group {
                if let cat = cats.first {
                    CatProfileEditor(cat: cat) {
                        showDeleteAlert = true
                    }
                    .alert(localized("Удалить кота?"), isPresented: $showDeleteAlert) {
                        Button(localized("Удалить"), role: .destructive) {
                            deleteCat(cat)
                        }
                        Button(localized("Отмена"), role: .cancel) {}
                    } message: {
                        Text(localized("Будут удалены все записи и напоминания. Это действие нельзя отменить."))
                    }
                } else {
                    EmptyStateViewWithAction(title: localized("Кота еще нет"), message: localized("Добавьте профиль, чтобы начать дневник.")) {
                        modelContext.insert(Cat(name: localized("Кот")))
                        try? modelContext.save()
                    }
                }
            }
            .navigationTitle(localized("Кот"))
        }
        .id(languageStore.language.rawValue)
    }
}

private struct CatProfileEditor: View {
    @Bindable var cat: Cat
    let deleteCat: () -> Void
    @EnvironmentObject private var languageStore: LanguageStore
    @State private var selectedPhoto: PhotosPickerItem?

    var body: some View {
        Form {
            Section(localized("Фото")) {
                HStack(spacing: 16) {
                    catImage

                    VStack(alignment: .leading, spacing: 8) {
                        PhotosPicker(selection: $selectedPhoto, matching: .images) {
                            Text(localized(cat.photoData == nil ? "Добавить фото" : "Изменить фото"))
                        }

                        if cat.photoData != nil {
                            Button(localized("Удалить фото"), role: .destructive) {
                                cat.photoData = nil
                            }
                        }
                    }
                }
            }

            Section(localized("Профиль")) {
                TextField(localized("Имя"), text: $cat.name)
                TextField(localized("Порода"), text: stringBinding(for: \.breed))
                DatePicker(localized("Дата рождения"), selection: dateBinding(for: \.birthDate), displayedComponents: .date)
                TextField(localized("Вес"), text: doubleStringBinding(for: \.weight))
                    .keyboardType(.numberPad)
            }

            Section(localized("Здоровье")) {
                TextField(localized("Аллергии"), text: stringBinding(for: \.allergies), axis: .vertical)
                TextField(localized("Ветеринар"), text: stringBinding(for: \.vetName))
                TextField(localized("Заметки"), text: stringBinding(for: \.notes), axis: .vertical)
            }

            CatLanguageView(language: Binding(
                get: { languageStore.language },
                set: { languageStore.language = $0 }
            ))
            .listRowSeparator(.hidden)

            Section {
                Button(localized("Удалить кота"), role: .destructive) {
                    deleteCat()
                }
            }
        }
        .onChange(of: selectedPhoto) { _, newItem in
            Task {
                guard let newItem else { return }
                if let data = try? await newItem.loadTransferable(type: Data.self) {
                    cat.photoData = data
                }
            }
        }
    }

    @ViewBuilder
    private var catImage: some View {
        Group {
            if let data = cat.photoData, let uiImage = UIImage(data: data) {
                Image(uiImage: uiImage)
                    .resizable()
                    .scaledToFill()
            } else {
                ZStack {
                    RoundedRectangle(cornerRadius: 22, style: .continuous)
                        .fill(.secondary.opacity(0.15))
                    Image(systemName: "photo")
                        .font(.system(size: 22, weight: .semibold))
                        .foregroundStyle(.secondary)
                }
            }
        }
        .frame(width: 88, height: 88)
        .clipped()
        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
    }

    private func stringBinding(for keyPath: ReferenceWritableKeyPath<Cat, String?>) -> Binding<String> {
        Binding(
            get: { cat[keyPath: keyPath] ?? "" },
            set: { cat[keyPath: keyPath] = $0.isEmpty ? nil : $0 }
        )
    }

    private func doubleStringBinding(for keyPath: ReferenceWritableKeyPath<Cat, Double?>) -> Binding<String> {
        Binding(
            get: {
                guard let value = cat[keyPath: keyPath] else { return "" }
                return value == floor(value) ? String(Int(value)) : String(value)
            },
            set: { newValue in
                let filtered = newValue.filter { "0123456789,.".contains($0) }
                let normalized = filtered.replacingOccurrences(of: ",", with: ".")
                cat[keyPath: keyPath] = Double(normalized)
            }
        )
    }

    private func dateBinding(for keyPath: ReferenceWritableKeyPath<Cat, Date?>) -> Binding<Date> {
        Binding(
            get: { cat[keyPath: keyPath] ?? .now },
            set: { cat[keyPath: keyPath] = $0 }
        )
    }
}

private extension CatProfileView {
    func deleteCat(_ cat: Cat) {
        entries
            .filter { $0.catId == cat.id }
            .forEach { modelContext.delete($0) }

        reminders
            .filter { $0.catId == cat.id }
            .forEach { modelContext.delete($0) }

        modelContext.delete(cat)
        try? modelContext.save()
    }
}
