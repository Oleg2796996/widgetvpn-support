# SomaAI OCR Pipeline Redesign

## 1. Audit of Current OCR Implementation
Based on the analysis of `AddLabTestView.swift`, the current implementation has several critical flaws:

- **Lack of Preprocessing**: Images are passed directly from `UIImagePickerController` or `PDFPage.thumbnail` to `VNImageRequestHandler`. There is no contrast adjustment, grayscale conversion, or deskewing, which is essential for medical documents often photographed in poor lighting or at an angle.
- **Basic Request Configuration**: The `VNRecognizeTextRequest` uses default settings. It doesn't explicitly set `.accurate` recognition level (default is `.fast` in some contexts or balanced), doesn't specify languages explicitly in the request (though it uses defaults), and doesn't handle minimum text height for small fonts.
- **Inefficient PDF Rendering**: `PDFPage.thumbnail(of:for:)` is used with the media box size. This often results in low-resolution images (72 DPI), causing the OCR to miss small text in medical reports.
- **Single-Pass Strategy**: The pipeline is "one shot". If the first OCR attempt fails or produces low-confidence results, there is no fallback mechanism (e.g., trying binarization or removing language correction).
- **Naive PDF Page Stitching**: Pages are simply joined by strings. While functional, there is no quality check per page to ensure the document was fully read.
- **Camera UX**: Using `UIImagePickerController` is suboptimal for documents. It lacks automatic edge detection and perspective correction.

---

## 2. Image Preprocessing (Core Image)

```swift
import UIKit
import CoreImage
import CoreImage.CIFilterBuiltins

class ImagePreprocessor {
    private let context = CIContext()

    func applyContrast(_ image: UIImage, amount: Float) -> UIImage {
        guard let ciImage = CIImage(image: image) else { return image }
        let filter = CIFilter.colorControls()
        filter.inputImage = ciImage
        filter.contrast = amount
        return render(filter.outputImage)
    }

    func autoEnhance(_ image: UIImage) -> UIImage {
        guard let ciImage = CIImage(image: image) else { return image }
        // Combine Auto Adjustment and Contrast enhancement
        let filter = CIFilter.autoAdjustment()
        filter.inputImage = ciImage
        
        guard let output = filter.outputImage else { return image }
        return render(output)
    }

    func grayscale(_ image: UIImage) -> UIImage {
        guard let ciImage = CIImage(image: image) else { return image }
        let filter = CIFilter.colorControls()
        filter.inputImage = ciImage
        filter.saturation = 0
        return render(filter.outputImage)
    }

    func binarize(_ image: UIImage) -> UIImage {
        guard let ciImage = CIImage(image: image) else { return image }
        // Use Color Monochrome for high-contrast black and white
        let filter = CIFilter.colorMonochrome()
        filter.inputImage = ciImage
        filter.color = CIColor(red: 0, green: 0, blue: 0)
        filter.intensity = 1.0
        return render(filter.outputImage)
    }

    func deskew(_ image: UIImage, corners: [CGPoint]) -> UIImage {
        guard let ciImage = CIImage(image: image) else { return image }
        let filter = CIFilter.perspectiveCorrection()
        filter.inputImage = ciImage
        filter.topLeft = CIVector(cgPoint: corners[0])
        filter.topRight = CIVector(cgPoint: corners[1])
        filter.bottomLeft = CIVector(cgPoint: corners[2])
        filter.bottomRight = CIVector(cgPoint: corners[3])
        return render(filter.outputImage)
    }

    private func render(_ ciImage: CIImage?) -> UIImage {
        guard let ciImage = ciImage,
              let cgImage = context.createCGImage(ciImage, from: ciImage.extent) else {
            return UIImage()
        }
        return UIImage(cgImage: cgImage)
    }
}
```

---

## 3. Multi-strategy OCR Pipeline

```swift
import Vision
import UIKit

struct OCRResult {
    let text: String
    let quality: OCRQuality
    let confidence: Float
    let pageCount: Int
}

enum OCRQuality {
    case good, medium, poor
}

class OCRPipeline {
    private let preprocessor = ImagePreprocessor()

    func process(image: UIImage) async throws -> OCRResult {
        // Step 1: Document Detection & Cropping
        let croppedImage = try await detectAndCropDocument(image)
        
        // Step 2: First Attempt (Auto-enhance + Accurate)
        let enhancedImage = preprocessor.autoEnhance(croppedImage)
        let firstAttempt = try await performRecognition(on: enhancedImage, level: .accurate, correction: true)
        
        if firstAttempt.confidence > 0.7 && firstAttempt.text.count > 500 {
            return OCRResult(text: firstAttempt.text, quality: scoreQuality(firstAttempt), confidence: firstAttempt.confidence, pageCount: 1)
        }

        // Step 3: Fallback 1 (Binarize + Low Height)
        let binaryImage = preprocessor.binarize(enhancedImage)
        let secondAttempt = try await performRecognition(on: binaryImage, level: .accurate, correction: false, minHeight: 0.01)
        
        if secondAttempt.confidence > firstAttempt.confidence {
            return OCRResult(text: secondAttempt.text, quality: scoreQuality(secondAttempt), confidence: secondAttempt.confidence, pageCount: 1)
        }

        return OCRResult(text: firstAttempt.text, quality: .poor, confidence: firstAttempt.confidence, pageCount: 1)
    }

    private func detectAndCropDocument(_ image: UIImage) async throws -> UIImage {
        return try await withCheckedThrowingContinuation { continuation in
            let request = VNDetectRectanglesRequest { request, error in
                if let error = error { continuation.resume(throwing: error); return }
                
                guard let observation = request.results?.first as? VNRectangleObservation else {
                    continuation.resume(returning: image)
                    return
                }
                
                // Simplification: In a real scenario, we would map observation.boundingBox 
                // to image coordinates and use preprocessor.deskew()
                continuation.resume(returning: image) 
            }
            let handler = VNImageRequestHandler(cgImage: image.cgImage!, options: [:])
            try? handler.perform([request])
        }
    }

    private func performRecognition(on image: UIImage, level: VNRecognizeTextRequest.RecognitionLevel, correction: Bool, minHeight: Float = 0.05) async throws -> (text: String, confidence: Float) {
        return try await withCheckedThrowingContinuation { continuation in
            let request = VNRecognizeTextRequest { request, error in
                if let error = error { continuation.resume(throwing: error); return }
                
                let observations = request.results as? [VNRecognizedTextObservation] ?? []
                let candidates = observations.compactMap { $0.topCandidates(1).first }
                
                let text = candidates.map { $0.string }.joined(separator: "\n")
                let avgConfidence = candidates.isEmpty ? 0 : candidates.map { $0.confidence }.reduce(0, +) / Float(candidates.count)
                
                continuation.resume(returning: (text, avgConfidence))
            }
            
            request.recognitionLevel = level
            request.recognitionLanguages = ["ru-RU", "en-US"]
            request.usesLanguageCorrection = correction
            request.minimumTextHeight = minHeight
            
            let handler = VNImageRequestHandler(cgImage: image.cgImage!, options: [:])
            try? handler.perform([request])
        }
    }

    private func scoreQuality(_ result: (text: String, confidence: Float)) -> OCRQuality {
        let cyrillicCount = result.text.filter { $0.isLetter && ($0.unicodeScalars.first?.value ?? 0) >= 1024 }.count
        let cyrillicRatio = Float(cyrillicCount) / Float(max(1, result.text.count))
        
        if result.text.count > 1000 && cyrillicRatio > 0.3 && result.confidence > 0.7 {
            return .good
        } else if result.text.count > 500 && cyrillicRatio > 0.1 {
            return .medium
        } else {
            return .poor
        }
    }
}
```

---

## 4. Quality Scoring
The logic is integrated into the `scoreQuality` method above:
- **.good**: `chars > 1000` AND `cyrillicRatio > 30%` AND `confidence > 0.7`
- **.medium**: `chars > 500` AND `cyrillicRatio > 10%`
- **.poor**: Otherwise.

---

## 5. Multi-page PDF Handling
### Analysis
`PDFPage.thumbnail(of:for:)` renders at a fixed resolution which is often too low for OCR. 
**Recommendation**: Use `UIGraphicsImageRenderer` to render the PDF page at a specific scale factor (e.g., 2.0 or 3.0 for Retina/High-DPI) to ensure fine print is captured.

### Implementation Suggestion
```swift
extension PDFPage {
    func renderAsImage(scale: CGFloat = 3.0) -> UIImage? {
        let pageRect = self.bounds(for: .mediaBox)
        let renderer = UIGraphicsImageRenderer(size: CGSize(width: pageRect.width * scale, height: pageRect.height * scale))
        
        return renderer.image { ctx in
            UIColor.white.setFill()
            ctx.fill(CGRect(origin: .zero, size: CGSize(width: pageRect.width * scale, height: pageRect.height * scale)))
            
            ctx.cgContext.saveGState()
            ctx.cgContext.scaleBy(x: scale, y: scale)
            self.draw(with: .mediaBox, to: ctx.cgContext)
            ctx.cgContext.restoreGState()
        }
    }
}
```
**Stitching**: Join results with `\n\n--- Page [X] ---\n\n`.

---

## 6. Camera Capture Migration
`UIImagePickerController` is replaced by `VNDocumentCameraViewController` for a "Scanner" experience.

### Wrapper Implementation
```swift
import SwiftUI
import VisionKit

struct DocumentScannerView: UIViewControllerRepresentable {
    @Binding var scannedImages: [UIImage]
    var onComplete: () -> Void

    func makeUIViewController(context: Context) -> VNDocumentCameraViewController {
        let scanner = VNDocumentCameraViewController()
        scanner.delegate = context.coordinator
        return scanner
    }

    func updateUIViewController(_ uiViewController: VNDocumentCameraViewController, context: Context) {}

    func makeCoordinator() -> Coordinator {
        Coordinator(self)
    }

    class Coordinator: NSObject, VNDocumentCameraViewControllerDelegate {
        var parent: DocumentScannerView

        init(_ parent: DocumentScannerView) {
            self.parent = parent
        }

        func documentCameraViewController(_ controller: VNDocumentCameraViewController, didFinishScanning documents: [VNDocumentCameraScan]) {
            var images = [UIImage]()
            for scan in documents {
                // VNDocumentCameraScan provides the image already perspective-corrected and cropped
                images.append(scan.image)
            }
            parent.scannedImages = images
            parent.onComplete()
        }
    }
}
```
