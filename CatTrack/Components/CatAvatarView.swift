import SwiftUI
import UIKit

struct CatAvatarView: View {
    let photoData: Data?
    var size: CGFloat = 72
    var cornerRadius: CGFloat = 18

    var body: some View {
        Group {
            if let photoData, let uiImage = UIImage(data: photoData) {
                Image(uiImage: uiImage)
                    .resizable()
                    .scaledToFill()
            } else {
                ZStack {
                    RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                        .fill(.secondary.opacity(0.15))
                    Image(systemName: "photo")
                        .font(.system(size: size * 0.28, weight: .semibold))
                        .foregroundStyle(.secondary)
                }
            }
        }
        .frame(width: size, height: size)
        .clipped()
        .clipShape(RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
    }
}
