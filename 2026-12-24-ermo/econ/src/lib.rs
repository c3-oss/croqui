//! What people own, make, sell, promise and say. Pure functions over a character, without clock or network.
//!
//! - A refusal is a sentence to show to the player, and leaves everything as it was.
//! - `now` is in unix seconds. Hours are real hours.
//! - A count above what is there takes all of it when moving, and is refused when cells are involved. Zero is refused.
//! - Life and charge in the `Character` are kept within their limits. Whoever simulates copies them from there.

pub mod bag;
pub mod grow;
pub mod intake;
pub mod make;
pub mod market;
pub mod tale;

use rules::Character;
use rules::content::Stat;

/// The error is a sentence for the player.
pub type Res<T = ()> = Result<T, String>;

pub(crate) fn no<T>(why: impl Into<String>) -> Res<T> { Err(why.into()) }

/// Changes a character only when all of `f` goes well.
pub(crate) fn attempt<T>(c: &mut Character, f: impl FnOnce(&mut Character) -> Res<T>) -> Res<T> {
    let mut trial = c.clone();
    let done = f(&mut trial)?;
    *c = trial;
    Ok(done)
}

/// Whether this is a hand, a robot that an agent drives. Hands take jobs and have no part in the story.
pub fn is_hand(c: &Character) -> bool { c.class.get().hand }

/// Keeps life and charge within what gear, skills and attributes allow. Moving gear, learning and `respec` call it.
pub fn settle(c: &mut Character) {
    let sheet = rules::numbers::sheet(c);
    c.life = c.life.min(sheet.get(Stat::Life));
    c.charge = c.charge.min(sheet.get(Stat::Charge));
}

pub fn pay(c: &mut Character, cells: u32) -> Res {
    if c.cells < cells { return no(format!("You are {} short.", cells_of(cells - c.cells))) }
    c.cells -= cells;
    Ok(())
}

pub fn earn(c: &mut Character, cells: u32) { c.cells = c.cells.saturating_add(cells) }

pub fn cells_of(n: u32) -> String { if n == 1 { "1 cell".into() } else { format!("{n} cells") } }

pub(crate) fn an(word: &str) -> String {
    let word = word.to_lowercase();
    if word.starts_with(['a', 'e', 'i', 'o', 'u']) { format!("an {word}") } else { format!("a {word}") }
}

#[cfg(test)]
pub(crate) mod trial;
