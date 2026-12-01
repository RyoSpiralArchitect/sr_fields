import Foundation
import NaturalLanguage

struct Pair: Codable {
    let form: String
    let reply: String
}

struct Observation: Encodable {
    let form: String
    let language: String
}

let input = FileHandle.standardInput.readDataToEndOfFile()
let pairs = try JSONDecoder().decode([Pair].self, from: input)
let detector = NLLanguageRecognizer()
let languages = pairs.map { pair in
    detector.reset()
    detector.processString(pair.reply)
    return Observation(form: pair.form, language: detector.dominantLanguage?.rawValue ?? "und")
}
FileHandle.standardOutput.write(try JSONEncoder().encode(languages))
