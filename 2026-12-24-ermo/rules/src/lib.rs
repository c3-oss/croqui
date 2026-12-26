//! What the server and every client agree on: content, maps, walking, messages and numbers.

pub mod chance;
pub mod content;
pub mod map;
pub mod numbers;
pub mod person;
pub mod wire;

pub use content::{Content, content};
pub use map::Map;
pub use person::Character;

pub const TICKS: u32 = 20;
pub const STEP: f32 = 1.0 / TICKS as f32;
/// Steps between two frames sent to a client.
pub const PACE: u32 = 2;
/// Metres on each side of a cell. A client hears the cells that touch its view.
pub const CELL: f32 = 12.0;

/// One of eight directions, an eighth of a turn apart, from `+x` towards `+y`.
pub fn facing(dx: f32, dy: f32) -> u8 { ((dy.atan2(dx) / std::f32::consts::FRAC_PI_4).round() as i32 & 7) as u8 }
pub fn ahead(face: u8) -> (f32, f32) { let a = f32::from(face) * std::f32::consts::FRAC_PI_4; (a.cos(), a.sin()) }
pub fn dist(ax: f32, ay: f32, bx: f32, by: f32) -> f32 { (ax - bx).hypot(ay - by) }

#[cfg(test)]
mod tests {
    use super::*;
    use base64::Engine;

    fn yard() -> Map {
        let mut cells = vec![0u8; 100];
        for i in 0..10 { cells[50 + i] = 1 }
        cells[57] = 0;
        let cells = base64::engine::general_purpose::STANDARD.encode(&cells);
        Map::read(&format!(r##"{{"id":"verge","w":10,"h":10,"ground":{{"materials":["dirt","void"],"cells":"{cells}"}},"props":[],"portals":[],"start":[2,2],"sky":{{"ambient":"#203040","key":"#405060","fog":"#101010","haze":0.2,"grade":["#000000","#808080","#ffffff"]}}}}"##)).expect("a yard")
    }

    #[test]
    fn walls_stop_and_let_slide() {
        let m = yard();
        assert!(m.fits(2.0, 2.0, 0.35) && !m.fits(2.0, 5.5, 0.35));
        let (mut x, mut y) = (2.0, 3.0);
        for _ in 0..200 { (x, y) = m.walk(x, y, 0.1, 0.1, 0.35) }
        assert!(m.fits(x, y, 0.35) && x > 5.0, "it slid along the wall to {x}, {y}");
    }

    #[test]
    fn messages_come_back() {
        let up = wire::Up::Do { skill: content::SkillId(0), x: 1.5, y: 2.5, target: Some(7) };
        let bytes = wire::pack(&up);
        if !content().skills.is_empty() { assert_eq!(wire::open::<wire::Up>(&bytes), Some(up)) }
        let frame = wire::Down::Frame(wire::Frame { tick: 3, ack: 9, ..Default::default() });
        assert_eq!(wire::open::<wire::Down>(&wire::pack(&frame)), Some(frame));
        assert_eq!(wire::open::<wire::Up>(&[250, 1, 2]), None);
    }

    #[test]
    fn levels_ask_for_more() {
        assert!((1..numbers::TOP).all(|l| numbers::need(l + 1) > numbers::need(l)));
        assert_eq!(numbers::trade_level(0), 1);
        assert!(numbers::price(10, 0.0, 50) > numbers::price(10, 50.0, 50));
    }
}
