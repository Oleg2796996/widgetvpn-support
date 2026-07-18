#!/bin/bash
set -e
cd ~/SomaAI || exit 1
GIST="de6284da8d76a4e1914a38e55b318b4a"

# Backup existing files (no for-loop, sequential)
[ -f Sources/Services/TableAwareOCR.swift ] && cp Sources/Services/TableAwareOCR.swift "Sources/Services/TableAwareOCR.swift.bak.$(date +%s)"
[ -f Sources/Services/OCRPipeline.swift ] && cp Sources/Services/OCRPipeline.swift "Sources/Services/OCRPipeline.swift.bak.$(date +%s)"
[ -f Sources/Views/AddLabTestView.swift ] && cp Sources/Views/AddLabTestView.swift "Sources/Views/AddLabTestView.swift.bak.$(date +%s)"
[ -f Sources/Services/SomaAPIClient.swift ] && cp Sources/Services/SomaAPIClient.swift "Sources/Services/SomaAPIClient.swift.bak.$(date +%s)"

# Download from gist
curl -sS -o Sources/Services/TableAwareOCR.swift "https://gist.githubusercontent.com/Oleg2796996/${GIST}/raw/TableAwareOCR.swift"
curl -sS -o Sources/Services/OCRPipeline.swift "https://gist.githubusercontent.com/Oleg2796996/${GIST}/raw/OCRPipeline.swift"
curl -sS -o Sources/Views/AddLabTestView.swift "https://gist.githubusercontent.com/Oleg2796996/${GIST}/raw/AddLabTestView.swift"
curl -sS -o Sources/Services/SomaAPIClient.swift "https://gist.githubusercontent.com/Oleg2796996/${GIST}/raw/SomaAPIClient.swift"

# Verify
echo "=== file sizes ==="
ls -la Sources/Services/TableAwareOCR.swift Sources/Services/OCRPipeline.swift Sources/Views/AddLabTestView.swift Sources/Services/SomaAPIClient.swift
echo ""
echo "=== TableAwareOCR present in OCRPipeline ==="
grep -c TableAwareOCR Sources/Services/OCRPipeline.swift
echo ""
echo "=== tableModeEnabled present in AddLabTestView ==="
grep -c tableModeEnabled Sources/Views/AddLabTestView.swift
echo ""
echo "=== max_tokens in SomaAPIClient ==="
grep -c "max_tokens" Sources/Services/SomaAPIClient.swift
echo ""
echo "=== Rebuild ==="
xcodegen generate
xcodebuild -scheme SomaAI -destination 'platform=iOS Simulator,name=iPhone 17' build 2>&1 | tail -5
