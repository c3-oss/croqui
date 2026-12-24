import Foundation

// checks <resources> [part…]: every part stands alone, so they can run side by side.
setlinebuf(stdout)
let parts: [(name: String, check: () async throws -> Void)] = [
    ("cities", checkCities), ("pictures", checkPictures), ("live", checkLive), ("controls", checkControls), ("sound", checkSound), ("movie", checkMovie),
]
let wanted = CommandLine.arguments.dropFirst(2)
for part in parts where wanted.isEmpty || wanted.contains(part.name) { try await part.check() }
print("tudo certo")
