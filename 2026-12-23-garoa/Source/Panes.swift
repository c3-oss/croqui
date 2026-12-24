import QuartzCore

/// Keeps a layer on the screen for every panel of the controls.
final class Panes {
    private var layers: [String: CALayer] = [:]

    /// `scale` is how many points a pixel of the controls takes.
    func show(_ panels: [Panel], on glass: CALayer, scale: CGFloat) {
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        for panel in panels {
            let layer = layers[panel.name] ?? CALayer()
            if layer.superlayer == nil {
                layer.magnificationFilter = .nearest
                layer.minificationFilter = .nearest
                layers[panel.name] = layer
                glass.addSublayer(layer)
            }
            layer.contents = panel.image
            layer.frame = CGRect(x: CGFloat(panel.x) * scale, y: CGFloat(panel.y) * scale, width: CGFloat(panel.image.width) * scale, height: CGFloat(panel.image.height) * scale)
        }
        for (name, layer) in layers where !panels.contains(where: { $0.name == name }) {
            layer.removeFromSuperlayer()
            layers[name] = nil
        }
        CATransaction.commit()
    }
}
