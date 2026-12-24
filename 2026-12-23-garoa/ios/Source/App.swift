import AVFoundation
import Photos
import UIKit

@main
final class App: UIResponder, UIApplicationDelegate {
    func application(_ application: UIApplication, configurationForConnecting session: UISceneSession, options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let made = UISceneConfiguration(name: nil, sessionRole: session.role)
        made.delegateClass = Door.self
        return made
    }
}

/// Opens the city and tells it when it leaves the screen.
final class Door: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    private let hall = Hall()

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        window = UIWindow(windowScene: scene)
        window?.rootViewController = hall
        window?.makeKeyAndVisible()
    }

    func sceneDidEnterBackground(_ scene: UIScene) { hall.rest() }
    func sceneWillEnterForeground(_ scene: UIScene) { hall.wake() }
    func sceneDidBecomeActive(_ scene: UIScene) { hall.wake() }
}

final class Hall: UIViewController {
    private var stage: Stage?
    private var sound: Sound?
    private var trouble: Error?
    /// Time the system grants to close a recording after the app leaves the screen.
    private var grace = UIBackgroundTaskIdentifier.invalid

    override var prefersStatusBarHidden: Bool { true }
    override var prefersHomeIndicatorAutoHidden: Bool { true }
    override var preferredScreenEdgesDeferringSystemGestures: UIRectEdge { .all }

    /// A recording keeps the shape it started with, so the screen does not turn under it.
    override var supportedInterfaceOrientations: UIInterfaceOrientationMask {
        guard stage?.movie != nil, let now = view.window?.windowScene?.effectiveGeometry.interfaceOrientation else { return .allButUpsideDown }
        return UIInterfaceOrientationMask(rawValue: 1 << UInt(now.rawValue))
    }

    override func loadView() {
        view = UIView()
        view.backgroundColor = .black
        Control.suitFingers()
        Control.all.removeAll { $0.command == .full }
        // The city, the style, the tube and the volumes stay as they were left.
        let kept = UserDefaults.standard
        let resources = Bundle.main.resourceURL!
        // The switch on the side of the phone silences the city.
        try? AVAudioSession.sharedInstance().setCategory(.soloAmbient)
        sound = try? Sound(resources.appendingPathComponent("Sound"))
        if kept.object(forKey: "music") != nil { sound?.music = kept.float(forKey: "music") }
        if kept.object(forKey: "ambience") != nil { sound?.ambience = kept.float(forKey: "ambience") }
        let style = min(Cartridge.all.count, max(1, kept.integer(forKey: "style"))) - 1
        let look = Look(style: style, tube: kept.object(forKey: "tube") == nil || kept.bool(forKey: "tube") ? 1 : 0)
        let town = min(Town.all.count, max(1, kept.integer(forKey: "town"))) - 1
        guard let gpu = MTLCreateSystemDefaultDevice() else { return }
        do {
            let stage = try Stage(gpu, resources, .zero, touring: kept.bool(forKey: "tour"), look: look, town: town, sound: sound)
            stage.keep = { kept.set($1, forKey: $0) }
            stage.saved = { [weak self] in self?.store($0) }
            stage.failed = { [weak self] in self?.fail($0) }
            let toggle = stage.visit.toggleRecording
            stage.visit.toggleRecording = { [weak self] in
                toggle()
                self?.setNeedsUpdateOfSupportedInterfaceOrientations()
            }
            self.stage = stage
            view = Handset(stage)
        } catch { trouble = error }
        NotificationCenter.default.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: .main) { [weak self] note in
            let kind = (note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt).flatMap(AVAudioSession.InterruptionType.init)
            MainActor.assumeIsolated { kind == .began ? self?.sound?.pause(true) : self?.wake() }
        }
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        if stage == nil { tell("A cidade não abriu", trouble?.localizedDescription ?? "Este aparelho não tem Metal.") }
    }

    // MARK: Coming and going

    func rest() {
        if let stage, stage.movie != nil {
            grace = UIApplication.shared.beginBackgroundTask { [weak self] in self?.settle() }
            stage.perform(.record)
        }
        stage?.isPaused = true
        sound?.pause(true)
    }

    func wake() {
        guard UIApplication.shared.applicationState != .background else { return }
        stage?.isPaused = false
        sound?.pause(false)
    }

    private func settle() {
        guard grace != .invalid else { return }
        UIApplication.shared.endBackgroundTask(grace)
        grace = .invalid
    }

    // MARK: Recordings

    private func store(_ film: URL) {
        PHPhotoLibrary.requestAuthorization(for: .addOnly) { status in
            guard status == .authorized || status == .limited else { return DispatchQueue.main.async { self.hand(film) } }
            PHPhotoLibrary.shared().performChanges {
                let options = PHAssetResourceCreationOptions()
                options.shouldMoveFile = true
                PHAssetCreationRequest.forAsset().addResource(with: .video, fileURL: film, options: options)
            } completionHandler: { done, error in
                DispatchQueue.main.async {
                    if done { self.stage?.visit.say("gravação em Fotos") } else { self.hand(film) }
                    self.settle()
                }
            }
        }
    }

    /// Offers a recording that Fotos did not take.
    private func hand(_ film: URL) {
        settle()
        let sheet = UIActivityViewController(activityItems: [film], applicationActivities: nil)
        sheet.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: film) }
        present(sheet, animated: true)
    }

    private func fail(_ error: Error) {
        settle()
        tell("A gravação falhou", error.localizedDescription)
    }

    private func tell(_ title: String, _ text: String) {
        let note = UIAlertController(title: title, message: text, preferredStyle: .alert)
        note.addAction(UIAlertAction(title: "OK", style: .default))
        present(note, animated: true)
    }
}
