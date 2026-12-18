// Apple Vision OCR over a folder of frames. usage: ocr DIR OUT.jsonl
// Frame N (1-based, %05d.jpg) = second N-1. Writes {"s":sec,"items":[{t,c,x,y,w,h}]} per frame with text;
// y is top-down normalized. Resumes: skips seconds already in OUT.
import Foundation
import Vision
let args = CommandLine.arguments
let dir = args[1], outPath = args[2]
var done = Set<Int>()
if let old = try? String(contentsOfFile: outPath, encoding: .utf8) {
  for line in old.split(separator: "\n") {
    if let d = line.data(using: .utf8), let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any], let s = j["s"] as? Int { done.insert(s) }
  }
}
if !FileManager.default.fileExists(atPath: outPath) { FileManager.default.createFile(atPath: outPath, contents: nil) }
let fh = FileHandle(forWritingAtPath: outPath)!; fh.seekToEndOfFile()
let files = try! FileManager.default.contentsOfDirectory(atPath: dir).filter { $0.hasSuffix(".jpg") }.sorted()
for f in files {
  let sec = Int(f.dropLast(4))! - 1
  if done.contains(sec) { continue }
  let req = VNRecognizeTextRequest(); req.recognitionLevel = .accurate; req.usesLanguageCorrection = true
  let h = VNImageRequestHandler(url: URL(fileURLWithPath: dir + "/" + f))
  try? h.perform([req])
  var items: [[String: Any]] = []
  for o in req.results ?? [] {
    guard let c = o.topCandidates(1).first, c.confidence >= 0.5 else { continue }
    let b = o.boundingBox
    items.append(["t": c.string, "c": Double(c.confidence), "x": b.minX, "y": 1 - b.maxY, "w": b.width, "h": b.height])
  }
  let rec: [String: Any] = ["s": sec, "items": items]
  fh.write(try! JSONSerialization.data(withJSONObject: rec)); fh.write("\n".data(using: .utf8)!)
}
fh.closeFile()
