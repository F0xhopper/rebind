// Apple Vision OCR: prints one JSON object per image with lines, boxes (pixels, top-left origin) and confidence.
import Foundation
import Vision
import AppKit

func ocr(_ path: String, correction: Bool) -> [String: Any] {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        return ["path": path, "error": "cannot load"]
    }
    let W = Double(cg.width), H = Double(cg.height)
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = correction
    req.recognitionLanguages = ["en-GB", "en-US"]
    req.automaticallyDetectsLanguage = false
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do { try handler.perform([req]) } catch { return ["path": path, "error": "\(error)"] }
    var lines: [[String: Any]] = []
    for obs in req.results ?? [] {
        guard let top = obs.topCandidates(1).first else { continue }
        let b = obs.boundingBox
        let x0 = b.minX * W, x1 = b.maxX * W
        let y0 = (1 - b.maxY) * H, y1 = (1 - b.minY) * H
        lines.append(["t": top.string, "c": Double(top.confidence),
                      "b": [Int(x0.rounded()), Int(y0.rounded()), Int(x1.rounded()), Int(y1.rounded())]])
    }
    return ["path": path, "w": Int(W), "h": Int(H), "revision": req.revision, "correction": correction, "lines": lines]
}

let args = CommandLine.arguments
let correction = args[1] == "1"
var out: [[String: Any]] = []
for p in args.dropFirst(2) {
    let t0 = Date()
    var r = ocr(p, correction: correction)
    r["seconds"] = Date().timeIntervalSince(t0)
    out.append(r)
}
let data = try! JSONSerialization.data(withJSONObject: out, options: [])
FileHandle.standardOutput.write(data)
