//! What an agent reads and what it can ask for. Written so that it makes sense as JSON.

use rules::content::{ClassId, Desk, Effect, ItemId, MapId, MonsterId, NpcId, RecipeId, SkillId};
use rules::wire::{Channel, Eid, Mate};
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Errand {
    /// Walks to a point of this map.
    Go { x: f32, y: f32 },
    /// Walks up to somebody or something and stands beside it.
    Reach { who: Eid },
    /// Walks to a named place of this map.
    Place { name: String },
    /// Walks into the way that leads to another map.
    Travel { to: MapId },
    /// Stays near somebody until told otherwise.
    Follow { who: Eid },
    /// Fights one creature until it falls, with the skills of the bar.
    Fight { who: Eid },
    /// Looks for creatures of a kind, or of any, and fights them until so many fell.
    Hunt { monster: Option<MonsterId>, count: u16 },
    /// Works a node until it is empty. Without a number, the nearest one.
    Gather { who: Option<Eid> },
    /// Walks to the station of the recipe on this map and makes things.
    Work { recipe: RecipeId, count: u16 },
    /// Walks up to somebody of the hold and talks.
    Talk { who: Eid },
    /// One of the answers of the talk that is open, from 0.
    Answer { answer: u8 },
    /// Says something to those near, the hold, the crew or everyone.
    Say { on: Channel, text: String },
    /// Takes one thing from the ground, or everything one may take near here.
    PickUp { who: Option<Eid> },
    /// Uses a skill now.
    Skill { skill: SkillId, x: f32, y: f32, target: Option<Eid> },
    /// Walks to a fallen person and gets them up.
    Help { who: Eid },
    /// Acts on the named place where one stands.
    Touch,
    /// Uses the best medicine of the bag now.
    Drink,
    /// Stands still.
    Stop,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum State { Going, Done, Failed }

/// The errand in hand or the last one.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Task { pub errand: Errand, pub state: State, /** Why it failed, or how far it is. */ pub note: String }

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind { Person, Creature, Helper, Npc, Loot, Node, Station, Way }

/// Somebody or something in view, nearest first.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Near {
    pub id: Eid,
    pub kind: Kind,
    pub name: String,
    /// What it is and what it does now, in a few words.
    pub note: String,
    pub at: [f32; 2],
    pub distance: f32,
    pub level: u8,
    /// Share of life, 0 to 1.
    pub life: f32,
    pub hostile: bool,
    /// It hunts the one who looks.
    pub after_me: bool,
    pub effects: Vec<Effect>,
}

/// A skill that one has.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Ready { pub skill: SkillId, pub name: String, pub note: String, pub rank: u8, pub range: f32, pub cost: f32, /** Seconds until it can be used. */ pub rest: f32 }

#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Way { pub to: MapId, pub name: String, pub at: [f32; 2], pub distance: f32, pub open: bool }

#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Talk { pub npc: NpcId, pub name: String, pub says: Vec<String>, pub answers: Vec<String> }

#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Glance {
    pub name: String,
    pub class: ClassId,
    pub level: u8,
    /// Experience now and what the next level needs.
    pub xp: [u32; 2],
    pub map: MapId,
    /// Label of the named place, when there is one here.
    pub place: String,
    pub at: [f32; 2],
    /// Hour of the game, such as `04:10`.
    pub hour: String,
    /// Now and at most.
    pub life: [f32; 2],
    pub charge: [f32; 2],
    pub cells: u32,
    /// Kilos carried, and what one carries without slowing.
    pub weight: [f32; 2],
    /// Seconds left before one wakes at home, when down.
    pub down: Option<f32>,
    pub effects: Vec<(Effect, f32)>,
    pub skills: Vec<Ready>,
    pub around: Vec<Near>,
    /// Blows and burning ground that are about to hurt here: x, y, radius and seconds.
    pub danger: Vec<[f32; 4]>,
    pub ways: Vec<Way>,
    /// Named places of the map: name, label and middle.
    pub places: Vec<(String, String, [f32; 2])>,
    pub crew: Vec<Mate>,
    pub talk: Option<Talk>,
    pub desk: Option<Desk>,
    /// What is in the bag.
    pub bag: Vec<(ItemId, u16)>,
    /// Lines of the quests at hand.
    pub quests: Vec<String>,
    /// The last lines that were said or noted, oldest first.
    pub heard: Vec<String>,
    pub task: Option<Task>,
}
