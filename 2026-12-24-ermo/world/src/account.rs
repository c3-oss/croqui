//! What holds for the people of an account, whoever keeps them.

use rules::content::ClassId;
use rules::numbers::{HANDS, PEOPLE};
use rules::wire::{Person, Up};
use rules::{Character, content};

/// Letters, digits, spaces, hyphens and apostrophes, 16 at most.
pub fn clean(name: &str) -> String {
    let kept: String = name.chars().filter(|c| c.is_alphanumeric() || " '-".contains(*c)).collect();
    kept.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(16).collect::<String>().trim().to_string()
}

/// The name of somebody new as it is kept, or why nobody may be called or look like that.
pub fn newcomer(name: &str, class: ClassId, body: u8) -> Result<String, String> {
    let name = clean(name);
    if name.chars().count() < 2 { return Err("The name needs 2 to 16 letters or numbers".into()) }
    if content().classes.get(class.0 as usize).is_none_or(|k| body as usize >= k.sheets.len().max(1)) { return Err("Nobody looks like that".into()) }
    let low = name.to_lowercase();
    if content().npcs.iter().any(|n| { let n = n.name.to_lowercase(); n == low || n.split(' ').next() == Some(low.as_str()) }) { return Err("Someone in the valley already goes by that name".into()) }
    Ok(name)
}

/// Whether an account with so many people and hands has room for one more.
pub fn room(class: ClassId, people: usize, hands: usize) -> Result<(), String> {
    if class.get().hand {
        if people == 0 { return Err("A hand belongs to somebody. Make a person first, in the game".into()) }
        if hands >= HANDS { return Err(format!("An account keeps up to {HANDS} hands. A person can let one go, in the game")) }
    } else if people >= PEOPLE { return Err(format!("An account keeps up to {PEOPLE} people")) }
    Ok(())
}

/// A row in the list of characters.
pub fn card(c: &Character, awake: bool, did: String) -> Person { Person { name: c.name.clone(), class: c.class, body: c.body, level: c.level, map: c.map, cells: c.cells, played: c.played, awake, did } }

/// What a client that means no harm could send: real numbers and one line of words.
pub fn sane(up: Up) -> Option<Up> {
    match up {
        Up::Face { x, y } | Up::Do { x, y, .. } if !(x.abs() < 1e4 && y.abs() < 1e4) => None,
        Up::Say { on, text } => { let text = text.chars().filter(|c| !c.is_control()).take(200).collect::<String>().trim().to_string(); (!text.is_empty()).then_some(Up::Say { on, text }) }
        up => Some(up),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use rules::wire::Channel;

    #[test]
    fn strange_numbers_and_words_stay_outside() {
        for x in [f32::NAN, f32::INFINITY, 1e9] { assert!(sane(Up::Face { x, y: 0.0 }).is_none()) }
        assert!(sane(Up::Face { x: 12.0, y: 90.0 }).is_some());
        let say = |t: &str| sane(Up::Say { on: Channel::Near, text: t.into() });
        assert_eq!(say(" a\nb\u{7} "), Some(Up::Say { on: Channel::Near, text: "ab".into() }));
        assert!(say(" \n ").is_none());
    }
}
