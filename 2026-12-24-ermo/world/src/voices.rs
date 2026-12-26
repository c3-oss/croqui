//! What speaks without a face. The texts are in `content/voices.json`.

use econ::tale;
use rules::Character;
use rules::chance::Dice;
use rules::content::QuestId;
use rules::person::Progress;
use serde::Deserialize;
use std::sync::OnceLock;

#[derive(Deserialize)]
#[serde(tag = "when", rename_all = "snake_case", deny_unknown_fields)]
enum Voice {
    /// At 04:10. A quest that waits at a step, or is done without one, and a flag. The first that holds counts. Without a text
    /// there is silence, and so there is when none holds.
    Hour { quest: String, step: Option<u8>, flag: Option<(String, i32)>, text: Option<String> },
    /// What one reads or finds where a step of a quest ends with a touch.
    Found { quest: String, step: u8, text: String },
    Down { text: String },
    Waking { text: String },
    /// Of those who walk out of a container.
    Hundred { text: String },
    /// Of a radio. Everywhere without a map, and to everybody without a quest and a flag.
    Air { text: String, band: Option<String>, map: Option<String>, quest: Option<String>, step: Option<u8>, flag: Option<(String, i32)> },
    /// Of an attendant that notices somebody.
    Attendant { text: String },
    /// For the client.
    Loading {},
}
#[derive(Deserialize)]
struct File { voices: Vec<serde_json::Value> }

fn all() -> &'static [Voice] {
    static ALL: OnceLock<Vec<Voice>> = OnceLock::new();
    ALL.get_or_init(|| read(include_str!("../../content/voices.json")))
}
/// A row with a fault is left out and named on the console.
fn read(text: &str) -> Vec<Voice> {
    let rows = match serde_json::from_str::<File>(text) { Ok(f) => f.voices, Err(e) => { eprintln!("voices: {e}"); vec![] } };
    rows.into_iter().filter(|v| v["when"] != "loading").filter_map(|v| { let row = v.to_string(); Voice::deserialize(v).map_err(|e| eprintln!("voices: {e} in {row}")).ok() }).collect()
}
fn any(dice: &mut Dice, which: impl Fn(&'static Voice) -> Option<&'static str>) -> &'static str {
    let texts: Vec<&str> = all().iter().filter_map(which).collect();
    if texts.is_empty() { "" } else { dice.pick(&texts) }
}

/// Whether a quest waits at a step, or is done without one, and a flag has its number.
fn holds(c: &Character, quest: &str, step: Option<u8>, flag: &Option<(String, i32)>) -> bool {
    let there = match QuestId::find(quest).and_then(|q| c.quests.get(&q)) {
        Some(Progress::On { step: at, .. }) => step == Some(*at),
        Some(Progress::Done { .. }) => step.is_none(),
        None => false,
    };
    there && marked(c, flag)
}
fn marked(c: &Character, flag: &Option<(String, i32)>) -> bool { flag.as_ref().is_none_or(|(f, n)| tale::flag(c, f) == *n) }

pub fn hour(c: &Character) -> Option<String> {
    all().iter().find_map(|v| if let Voice::Hour { quest, step, flag, text } = v { holds(c, quest, *step, flag).then_some(text) } else { None })?.as_ref().map(|t| t.replace("{name}", &c.name))
}
pub fn found(quest: QuestId, step: u8) -> Option<&'static str> { all().iter().find_map(|v| match v { Voice::Found { quest: q, step: s, text } if *q == quest.get().id && *s == step => Some(text.as_str()), _ => None }) }
pub fn down(dice: &mut Dice) -> &'static str { any(dice, |v| if let Voice::Down { text } = v { Some(text) } else { None }) }
pub fn waking(dice: &mut Dice) -> &'static str { any(dice, |v| if let Voice::Waking { text } = v { Some(text) } else { None }) }
pub fn hundred(dice: &mut Dice) -> &'static str { any(dice, |v| if let Voice::Hundred { text } = v { Some(text) } else { None }) }

/// What a radio says to somebody, other than the last thing they heard from one, and its band.
pub fn air(c: &Character, last: Option<&'static str>, dice: &mut Dice) -> Option<(&'static str, Option<&'static str>)> {
    air_of(all(), c, last, dice)
}
fn air_of<'a>(all: &'a [Voice], c: &Character, last: Option<&str>, dice: &mut Dice) -> Option<(&'a str, Option<&'a str>)> {
    let here = &c.map.get().id;
    let texts: Vec<(&str, Option<&str>)> = all.iter().filter_map(|v| match v {
        Voice::Air { text, band, map, quest, step, flag } if map.as_ref().is_none_or(|m| m == here) && quest.as_ref().map_or_else(|| marked(c, flag), |q| holds(c, q, *step, flag)) && last != Some(text) => Some((text.as_str(), band.as_deref())),
        _ => None,
    }).collect();
    if texts.is_empty() { None } else { Some(*dice.pick(&texts)) }
}
pub fn attendants() -> impl Iterator<Item = &'static str> { all().iter().filter_map(|v| if let Voice::Attendant { text } = v { Some(text.as_str()) } else { None }) }

#[cfg(test)]
mod tests {
    use super::*;
    use rules::content::{ClassId, Goal, MapId};

    #[test]
    fn every_text_belongs_to_a_step_that_ends_with_a_touch() {
        rules::content();
        let quest = |q: &str| QuestId::find(q).unwrap_or_else(|| panic!("no quest {q}")).get();
        let mut kinds = [0; 5];
        let rows = serde_json::from_str::<File>(include_str!("../../content/voices.json")).unwrap().voices;
        assert_eq!(rows.iter().filter(|v| v["when"] != "loading").count(), all().len(), "a row has a fault");
        for v in all() {
            match v {
                Voice::Found { quest: q, step, .. } => { kinds[0] += 1; assert!(quest(q).steps.get(*step as usize).is_some_and(|s| matches!(s.goal, Goal::Touch(..))), "{q} {step}") }
                Voice::Hour { quest: q, step, .. } => { kinds[1] += 1; assert!(step.is_none_or(|s| (s as usize) < quest(q).steps.len()), "{q} {step:?}") }
                Voice::Down { .. } => kinds[2] += 1,
                Voice::Waking { .. } => kinds[3] += 1,
                Voice::Hundred { .. } => kinds[4] += 1,
                Voice::Air { map, quest: q, step, .. } => {
                    assert!(map.as_ref().is_none_or(|m| MapId::find(m).is_some()), "no map {map:?}");
                    if let Some(q) = q { assert!(step.is_none_or(|s| (s as usize) < quest(q).steps.len()), "{q} {step:?}") }
                }
                Voice::Attendant { .. } | Voice::Loading {} => {}
            }
        }
        assert!(kinds.iter().all(|n| *n > 0), "{kinds:?}");
    }

    #[test]
    fn the_air_follows_the_story_and_never_says_the_same_twice() {
        rules::content();
        let hold = MapId::find("halfway").unwrap();
        let rows = read(r#"{"voices": [{"when": "air", "band": "4.1", "text": "one"}, {"when": "air", "text": "two", "map": "halfway"}, {"when": "air", "text": "three", "map": "relay"}, {"when": "air", "text": "four", "quest": "p5_dark"}, {"when": "air", "text": "five", "flag": ["signature", 2]}, {"when": "later", "text": "six"}, {"when": "loading", "text": "seven"}]}"#);
        assert_eq!(rows.len(), 5);
        let mut c = Character::new("Wick".into(), ClassId(0), 0, hold, [0.0; 2]);
        let mut dice = Dice::new(3);
        let mut heard = |c: &Character| { let mut last = None; let mut all = std::collections::BTreeSet::new(); for _ in 0..200 { let (t, _) = air_of(&rows, c, last, &mut dice).unwrap(); assert_ne!(last, Some(t)); all.insert(t); last = Some(t) } all.into_iter().collect::<Vec<_>>().join(" ") };
        assert_eq!(heard(&c), "one two");
        c.quests.insert(QuestId::find("p5_dark").unwrap(), Progress::Done { at: 1 });
        c.flags.insert("signature".into(), 2);
        assert_eq!(heard(&c), "five four one two");
    }

    #[test]
    fn the_hour_follows_the_story() {
        let mut c = Character::new("Wick".into(), ClassId(0), 0, MapId(0), [0.0; 2]);
        assert_eq!(hour(&c), None);
        let on = |quest: &str| QuestId::find(quest).unwrap();
        c.quests.insert(on("p5_dark"), Progress::Done { at: 1 });
        assert!(hour(&c).unwrap().starts_with("Inbound."));
        c.quests.insert(on("a3_dish"), Progress::On { step: 5, count: 0 });
        c.flags.insert("signed_for".into(), 1);
        assert!(hour(&c).unwrap().contains("Wick, we have your signature"));
        c.quests.insert(on("a4_sign"), Progress::Done { at: 2 });
        assert_eq!(hour(&c), None);
    }
}
