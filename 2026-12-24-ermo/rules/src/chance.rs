//! Noise from whole numbers, the same on every machine.

pub fn hash(x: i32, y: i32, seed: u32) -> u32 {
    let mut h = (x as u32).wrapping_mul(374_761_393) ^ (y as u32).wrapping_mul(668_265_263) ^ seed.wrapping_mul(1_274_126_177);
    h = (h ^ (h >> 13)).wrapping_mul(1_103_515_245);
    h ^= h >> 16;
    h = h.wrapping_mul(2_246_822_519);
    h ^ (h >> 13)
}

pub fn chance(x: i32, y: i32, seed: u32) -> f32 { (hash(x, y, seed) >> 8) as f32 / 16_777_216.0 }

pub fn noise(x: f32, y: f32, seed: u32) -> f32 {
    let (i, j) = (x.floor(), y.floor());
    let (u, v) = (x - i, y - j);
    let (a, b) = (u * u * (3.0 - 2.0 * u), v * v * (3.0 - 2.0 * v));
    let (i, j) = (i as i32, j as i32);
    let top = chance(i, j, seed) * (1.0 - a) + chance(i + 1, j, seed) * a;
    let low = chance(i, j + 1, seed) * (1.0 - a) + chance(i + 1, j + 1, seed) * a;
    top * (1.0 - b) + low * b
}

pub fn cloud(mut x: f32, mut y: f32, seed: u32, octaves: u32) -> f32 {
    let (mut sum, mut size, mut total) = (0.0, 1.0, 0.0);
    for i in 0..octaves {
        sum += noise(x, y, seed.wrapping_add(i * 101)) * size;
        total += size;
        x *= 2.03;
        y *= 2.03;
        size *= 0.5;
    }
    sum / total
}

#[derive(Clone)]
pub struct Dice { n: i32, seed: u32 }

impl Dice {
    pub fn new(seed: u32) -> Self { Dice { n: 0, seed } }
    pub fn roll(&mut self) -> f32 {
        self.n = self.n.wrapping_add(1);
        chance(self.n, 77, self.seed)
    }
    pub fn below(&mut self, limit: usize) -> usize { (self.roll() * limit as f32) as usize }
    pub fn between(&mut self, low: f32, high: f32) -> f32 { low + self.roll() * (high - low) }
    pub fn pick<'a, T>(&mut self, list: &'a [T]) -> &'a T { &list[self.below(list.len())] }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_machine_rolls_the_same() {
        assert_eq!((hash(0, 0, 0), hash(1, 2, 3), hash(-7, 40_000, 99)), (0, 277_399_674, 3_180_727_902));
        let rolls = |seed| { let mut d = Dice::new(seed); (0..50).map(|_| d.roll()).collect::<Vec<_>>() };
        assert_eq!(rolls(5), rolls(5));
        assert_ne!(rolls(5), rolls(6));
    }

    #[test]
    fn dice_are_fair_and_stay_within_their_limits() {
        for seed in [1, 77, 2037] {
            let mut d = Dice::new(seed);
            let mut seen = [0; 6];
            for _ in 0..12_000 { seen[d.below(6)] += 1 }
            assert!(seen.iter().all(|n| (1_800..2_200).contains(n)), "{seen:?}");
            assert!((0..5_000).all(|_| (2.0..5.0).contains(&d.between(2.0, 5.0)) && d.below(1) == 0 && *d.pick(&[8]) == 8));
        }
    }

    #[test]
    fn noise_runs_smoothly_through_the_numbers_of_its_corners() {
        for i in -20..20 {
            let (x, y) = (i as f32, (i * 3) as f32);
            assert_eq!(noise(x, y, 4), chance(i, i * 3, 4));
            for k in 0..100 { let u = x + k as f32 / 100.0; assert!((0.0..=1.0).contains(&cloud(u, y, 4, 5)) && (noise(u, y, 4) - noise(u + 0.01, y, 4)).abs() < 0.03) }
        }
    }
}
