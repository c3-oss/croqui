import UIKit

/// The city with the controls over it, under the fingers.
final class Handset: UIView {
    private let stage: Stage
    private let board: Board
    private let fingers: Fingers
    private let panes = Panes()
    private let click = UIImpactFeedbackGenerator(style: .light)
    /// The part of the screen that no corner, camera or system bar covers.
    private let clear = UIView()
    /// Points in each pixel of the controls.
    private var scale: CGFloat = 1

    init(_ stage: Stage) {
        self.stage = stage
        board = Board(stage.visit)
        fingers = Fingers(stage.visit, board)
        super.init(frame: .zero)
        backgroundColor = .black
        isMultipleTouchEnabled = true
        stage.isUserInteractionEnabled = false
        clear.isUserInteractionEnabled = false
        addSubview(stage)
        addSubview(clear)
        stage.onFrame = { [weak self] in self?.refresh() }
        fingers.onPress = { [weak self] in self?.click.impactOccurred() }
    }

    required init?(coder: NSCoder) { fatalError() }

    override func layoutSubviews() {
        super.layoutSubviews()
        stage.frame = bounds
        clear.frame = bounds.inset(by: safeAreaInsets)
        let density = stage.density
        let (w, h) = (Int(clear.bounds.width * density), Int(clear.bounds.height * density))
        guard w > 0, h > 0 else { return }
        let unit = Hud.unit(w, h, density: Float(density))
        board.fit(w, h, unit: unit)
        scale = CGFloat(unit) / density
        fingers.corner = P2(Float(clear.frame.minX), Float(clear.frame.minY))
        fingers.scale = Float(scale)
        refresh()
    }

    override func safeAreaInsetsDidChange() {
        super.safeAreaInsetsDidChange()
        setNeedsLayout()
    }

    private func refresh() {
        guard bounds.height > 1 else { return }
        let fine = stage.drawableSize.height / bounds.height
        stage.renderer.foot = Int((CGFloat(board.foot) / stage.density + safeAreaInsets.bottom) * fine)
        stage.renderer.side = board.side == 0 ? 0 : Int((CGFloat(board.side) / stage.density + safeAreaInsets.left) * fine)
        if board.refresh(CACurrentMediaTime()) { panes.show(board.panels, on: clear.layer, scale: scale) }
    }

    // MARK: Touch

    private func place(_ touch: UITouch) -> P2 {
        let p = touch.location(in: self)
        return P2(Float(p.x), Float(p.y))
    }

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) { for touch in touches { fingers.began(touch.hash, place(touch)) } }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) { for touch in touches { fingers.moved(touch.hash, place(touch)) } }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { for touch in touches { fingers.ended(touch.hash, place(touch), touch.timestamp) } }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { for touch in touches { fingers.ended(touch.hash, place(touch), touch.timestamp, broken: true) } }
}
