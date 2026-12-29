// Uses Klank's window as a person would: plays a sound, and drags its file onto another window.
// swift use.swift <process id of Klank> <file of a sound in its list> <picture of the screen to make>
import AppKit
import ApplicationServices
import Vision

let app = AXUIElementCreateApplication(pid_t(CommandLine.arguments[1])!)
let sound = URL(fileURLWithPath: CommandLine.arguments[2])
let picture = CommandLine.arguments[3]
let screen = NSScreen.screens[0].frame
var landed: [String] = []

final class DropTarget: NSView {
    override func draggingEntered(_ sender: NSDraggingInfo) -> NSDragOperation { .copy }
    override func performDragOperation(_ sender: NSDraggingInfo) -> Bool {
        let files = sender.draggingPasteboard.readObjects(forClasses: [NSURL.self]) as? [URL] ?? []
        landed = files.map(\.path)
        return true
    }
}

/// Every text and label that the window tells programs such as screen readers.
func describe(_ element: AXUIElement, depth: Int = 0) {
    var names: CFArray?
    let answer = AXUIElementCopyAttributeNames(element, &names)
    let texts = [kAXRoleAttribute, kAXTitleAttribute, kAXDescriptionAttribute, kAXValueAttribute]
        .compactMap { value(element, $0) as? String }
    print(String(repeating: " ", count: depth), texts, answer == .success ? "" : "error \(answer.rawValue)")
    for child in value(element, kAXChildrenAttribute) as? [AXUIElement] ?? [] { describe(child, depth: depth + 1) }
}

func fail(_ reason: String) -> Never {
    takePicture()
    for window in value(app, kAXWindowsAttribute) as? [AXUIElement] ?? [] { describe(window) }
    print("ERROR:", reason)
    exit(1)
}

func takePicture() {
    let capture = Process()
    capture.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    capture.arguments = ["-x", picture]
    try? capture.run()
    capture.waitUntilExit()
}

func value(_ element: AXUIElement, _ name: String) -> AnyObject? {
    var found: AnyObject?
    AXUIElementCopyAttributeValue(element, name as CFString, &found)
    return found
}

/// The first element in the window with this text or label. The label of a row ends with the file's name.
func find(_ text: String, in element: AXUIElement = app) -> AXUIElement? {
    let names = [kAXValueAttribute, kAXTitleAttribute, kAXDescriptionAttribute]
    let texts = names.compactMap { value(element, $0) as? String }
    if texts.contains(where: { $0 == text || $0.hasSuffix(" \(text)") }) { return element }
    for child in value(element, kAXChildrenAttribute) as? [AXUIElement] ?? [] {
        if let found = find(text, in: child) { return found }
    }
    return nil
}

func waitFor(_ text: String, seconds: Double = 40) -> AXUIElement {
    let deadline = Date().addingTimeInterval(seconds)
    while Date() < deadline {
        if let found = find(text) { return found }
        usleep(100_000)
    }
    fail("\"\(text)\" did not appear")
}

/// Reads the screen as a person does, because the places in the window's description can be wrong.
func placeOnScreen(_ text: String) -> CGPoint {
    let reading = VNRecognizeTextRequest()
    reading.usesLanguageCorrection = false
    let deadline = Date().addingTimeInterval(20)
    while Date() < deadline {
        takePicture()
        try? VNImageRequestHandler(url: URL(fileURLWithPath: picture)).perform([reading])
        let found = (reading.results ?? []).filter { $0.topCandidates(1).first?.string.contains(text) == true }
        // The list is above the bar with the selected sound.
        if let box = found.map(\.boundingBox).max(by: { $0.midY < $1.midY }) {
            return CGPoint(x: box.midX * screen.width, y: (1 - box.midY) * screen.height)
        }
    }
    fail("\"\(text)\" is not on the screen")
}

func mouse(_ kind: CGEventType, _ place: CGPoint) {
    CGEvent(mouseEventSource: nil, mouseType: kind, mouseCursorPosition: place, mouseButton: .left)?
        .post(tap: .cghidEventTap)
    usleep(40_000)
}

func use(_ target: CGPoint) {
    guard AXIsProcessTrusted() else { fail("this program may not control the computer") }
    _ = waitFor(sound.lastPathComponent)
    let row = placeOnScreen(sound.lastPathComponent)
    mouse(.mouseMoved, row)
    mouse(.leftMouseDown, row)
    mouse(.leftMouseUp, row)
    _ = waitFor("Stop")
    print("ok: a click plays the sound")
    // Only a sound that really plays comes to its end.
    _ = waitFor("Play", seconds: 10)
    print("ok: the sound played to its end")

    func state() -> String {
        "stop: \(find("Stop") != nil), front: \(NSWorkspace.shared.frontmostApplication?.localizedName ?? "-"), buttons: \(NSEvent.pressedMouseButtons)"
    }
    func drag(_ name: String, pause: UInt32) {
        landed = []
        let start = placeOnScreen(sound.lastPathComponent)
        mouse(.mouseMoved, start)
        print(name, "from", start, state())
        mouse(.leftMouseDown, start)
        usleep(pause)
        print("  pressed", state())
        for step in 1...30 {
            let part = CGFloat(step) / 30
            mouse(.leftMouseDragged, CGPoint(x: start.x + (target.x - start.x) * part, y: start.y + (target.y - start.y) * part))
            if step == 10 { print("  under way", state()) }
        }
        for step in 0..<10 { mouse(.leftMouseDragged, CGPoint(x: target.x + CGFloat(step % 2), y: target.y)) }
        mouse(.leftMouseUp, target)
        sleep(2)
        print("  landed", landed.count, state())
    }
    drag("1 plain", pause: 0)
    drag("2 again", pause: 0)
    drag("3 again", pause: 0)
    drag("4 again", pause: 500_000)
    let spot = placeOnScreen(sound.lastPathComponent)
    mouse(.mouseMoved, spot); mouse(.leftMouseDown, spot); mouse(.leftMouseUp, spot)
    usleep(100_000)
    print("clicked", state())
    sleep(2)
    drag("5 after a click", pause: 0)
    drag("6 again", pause: 0)
    fail("only looking")
}

let application = NSApplication.shared
application.setActivationPolicy(.accessory)
// At the bottom right, above everything.
let window = NSWindow(
    contentRect: NSRect(x: screen.width - 180, y: 90, width: 160, height: 160),
    styleMask: .borderless, backing: .buffered, defer: false)
let view = DropTarget(frame: NSRect(x: 0, y: 0, width: 160, height: 160))
view.registerForDraggedTypes([.fileURL])
window.contentView = view
window.backgroundColor = .systemTeal
window.level = .floating
window.orderFrontRegardless()
Thread.detachNewThread { use(CGPoint(x: screen.width - 100, y: screen.height - 170)) }
application.run()
