//! The content: everything that `content/*.json` may say. Names are checked when it is read.

use serde::de::{DeserializeOwned, Error as _};
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap};
use std::sync::OnceLock;

type Names = HashMap<&'static str, HashMap<String, u16>>;
static NAMES: OnceLock<Names> = OnceLock::new();
static CONTENT: OnceLock<Content> = OnceLock::new();
thread_local!(static READING: RefCell<Names> = RefCell::new(Names::new()));

/// Number of a name of some kind: the one being read, or the one in use.
fn number(kind: &'static str, name: &str) -> Option<u16> {
    let find = |n: &Names| n.get(kind).and_then(|k| k.get(name)).copied();
    READING.with(|r| { let r = r.borrow(); if r.is_empty() { NAMES.get().and_then(find) } else { find(&r) } })
}

/// A name in JSON, a small number on the wire.
macro_rules! ids {
    ($($id:ident $kind:literal $list:ident $thing:ident),+ $(,)?) => {$(
        #[derive(Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord, Debug)]
        pub struct $id(pub u16);
        impl $id {
            pub fn get(self) -> &'static $thing { &content().$list[self.0 as usize] }
            pub fn find(name: &str) -> Option<$id> { number($kind, name).map($id) }
            /// For names written in code.
            pub fn of(name: &str) -> $id { $id::find(name).unwrap_or_else(|| panic!("no {} called {name}", $kind)) }
            pub fn all() -> impl Iterator<Item = $id> { (0..content().$list.len() as u16).map($id) }
        }
        impl Serialize for $id {
            fn serialize<S: Serializer>(&self, s: S) -> Result<S::Ok, S::Error> { if s.is_human_readable() { s.serialize_str(&self.get().id) } else { s.serialize_u16(self.0) } }
        }
        impl<'de> Deserialize<'de> for $id {
            fn deserialize<D: Deserializer<'de>>(d: D) -> Result<$id, D::Error> {
                if d.is_human_readable() { let name = String::deserialize(d)?; $id::find(&name).ok_or_else(|| D::Error::custom(format!("no {} called {name:?}", $kind))) }
                else { let n = u16::deserialize(d)?; if (n as usize) < content().$list.len() { Ok($id(n)) } else { Err(D::Error::custom(concat!("a number of ", $kind, " out of range"))) } }
            }
        }
    )+};
}

ids! {
    ItemId "item" items Item, RecipeId "recipe" recipes Recipe, TradeId "trade" trades Trade, StationId "station" stations Station,
    NodeId "node" nodes Node, ClassId "class" classes Class, SkillId "skill" skills Skill, MonsterId "monster" monsters Monster,
    LootId "loot" loot Loot, NpcId "npc" npcs Npc, QuestId "quest" quests Quest, PropId "prop" props Prop, MapId "map" maps MapInfo, NoteId "note" notes Note,
}

macro_rules! words {
    ($($(#[$note:meta])* $name:ident { $($item:ident),+ $(,)? })+) => {$(
        $(#[$note])*
        #[derive(Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord, Debug, Serialize, Deserialize)]
        #[serde(rename_all = "snake_case")]
        #[repr(u8)]
        pub enum $name { $($item),+ }
        impl $name { pub const ALL: &'static [$name] = &[$($name::$item),+]; }
    )+};
}

words! {
    ItemKind { Material, Component, Commodity, Consumable, Weapon, Offhand, Head, Body, Hands, Feet, Pack, Device, Tool, Key }
    /// Where a thing is worn. `Device` has two places.
    Slot { Weapon, Offhand, Head, Body, Hands, Feet, Pack, DeviceA, DeviceB, Tool }
    WeaponKind { Baton, Axe, Sledge, Rifle, Pistol, Lance, Injector, Terminal, Blade, Claw }
    DamageKind { Blunt, Pierce, Fire, Shock, Toxin, Cold }
    Quality { Scrap, Plain, Sound, Fine, Master, Named }
    Stat {
        Might, Reflex, Grit, Wit, Life, Charge, LifeRegen, ChargeRegen, Armor, Damage, AttackSpeed, CritChance, CritDamage, MoveSpeed,
        FireDamage, ShockDamage, ToxinDamage, ColdDamage, ResistFire, ResistShock, ResistToxin, ResistCold,
        Carry, Light, Find, LifeOnHit, Cooldown, Healing, Yield,
    }
    /// What clings to someone for a while.
    Effect { Burn, Poison, Bleed, Chill, Slow, Root, Stun, Shocked, Weak, Exposed, Silence, Dark, Haste, Fury, Guard, Regen, Shield, Hidden, Marked, Fed, Warm, Hacked, Taunted }
    Family { Beast, Person, Stale, Glass }
    Brain { Rush, Pack, Skirmish, Hover, Ambush, Sentinel, Caster, Swarm, Stampede, Boss }
    Motion { Attack, Cast, Shoot, Work, Run, Idle }
    Who { Me, Foes, Friends }
    MapKind { Hold, Field, Inside }
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Bonus(pub Stat, pub f32);
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Some_(pub ItemId, pub u16);

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Item {
    pub id: String,
    pub name: String,
    /// One dry line.
    pub note: String,
    /// `pack/name` under `art/icons`.
    pub icon: String,
    pub kind: ItemKind,
    /// 1 raw to 5 rare.
    pub tier: u8,
    #[serde(default)] pub level: u8,
    pub weight: f32,
    pub stack: u16,
    /// What it is worth in cells when nobody is short of it.
    pub value: u32,
    #[serde(default)] pub weapon: Option<Weapon>,
    #[serde(default)] pub bonus: Vec<Bonus>,
    #[serde(default, rename = "use")] pub effect: Option<Use>,
    /// Empty means anyone.
    #[serde(default)] pub classes: Vec<ClassId>,
    /// Bound things cannot be sold or dropped.
    #[serde(default)] pub bound: bool,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Weapon { pub kind: WeaponKind, pub damage: [f32; 2], pub harm: DamageKind, /** Blows a second. */ pub speed: f32, pub reach: f32, #[serde(default)] pub two_hands: bool }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Use {
    #[serde(default)] pub life: f32,
    #[serde(default)] pub charge: f32,
    #[serde(default)] pub gives: Vec<Given>,
    /// Effects it ends.
    #[serde(default)] pub ends: Vec<Effect>,
    /// Seconds before another of the same kind.
    pub rest: f32,
}
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Given { pub effect: Effect, pub seconds: f32, #[serde(default)] pub power: f32 }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trade { pub id: String, pub name: String, pub note: String, pub icon: String }
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Station { pub id: String, pub name: String, pub prop: PropId }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Recipe {
    pub id: String,
    pub station: StationId,
    pub trade: TradeId,
    /// Level of the trade.
    pub level: u8,
    pub takes: Vec<Some_>,
    pub gives: Some_,
    pub seconds: f32,
    pub xp: u32,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Node {
    pub id: String,
    pub name: String,
    pub props: Vec<PropId>,
    pub trade: TradeId,
    pub level: u8,
    pub seconds: f32,
    pub loot: LootId,
    /// Times it can be worked before it is empty, and seconds until it is full again.
    pub charges: u8,
    pub respawn: f32,
    pub xp: u32,
}
impl Node {
    /// The picture of the node that stands here, and whether it is mirrored. The maps keep the ground of that prop solid.
    pub fn shown(&self, x: f32, y: f32) -> (PropId, bool) {
        let n = x.floor() as usize * 7 + y.floor() as usize * 13;
        (self.props[n % self.props.len()], (n / self.props.len()) % 2 == 1)
    }
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Class {
    pub id: String,
    pub name: String,
    pub note: String,
    /// Sheets under `art/people`: one body, or two.
    pub sheets: Vec<String>,
    /// Might, reflex, grit, wit at level 1.
    pub attributes: [u16; 4],
    pub life: [f32; 2],
    pub charge: [f32; 2],
    pub weapons: Vec<WeaponKind>,
    /// The blow of the left button.
    pub strike: SkillId,
    pub gear: Vec<ItemId>,
    pub bag: Vec<Some_>,
    /// `#rrggbb`.
    pub accent: String,
    /// A robot that only agents drive.
    #[serde(default)] pub hand: bool,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Skill {
    pub id: String,
    pub name: String,
    pub note: String,
    #[serde(default)] pub icon: String,
    /// `None` for creatures.
    #[serde(default)] pub class: Option<ClassId>,
    /// Place in the tree: column 0 to 2, row 0 to 4.
    #[serde(default)] pub place: [u8; 2],
    /// Level of the character that may learn it.
    #[serde(default)] pub level: u8,
    #[serde(default)] pub needs: Option<SkillId>,
    #[serde(default = "one")] pub ranks: u8,
    /// Bonuses of each rank, always on. A skill without `acts` is passive.
    #[serde(default)] pub always: Vec<Bonus>,
    /// Charge at rank one, and more for each rank.
    #[serde(default)] pub cost: [f32; 2],
    #[serde(default)] pub rest: f32,
    /// Seconds before it lands and after. `windup` is what the other side can see and dodge.
    #[serde(default)] pub windup: f32,
    #[serde(default)] pub recover: f32,
    #[serde(default = "attack")] pub motion: Motion,
    #[serde(default)] pub aim: Aim,
    #[serde(default)] pub range: f32,
    #[serde(default)] pub acts: Vec<Act>,
    /// Shown while it winds up, and when it lands. Names of bursts in the renderer.
    #[serde(default)] pub fx: Vec<String>,
    #[serde(default)] pub sound: String,
}
fn one() -> u8 { 1 }
fn attack() -> Motion { Motion::Attack }

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Aim { /** Around or on oneself. */ Own, /** Towards the pointer. */ #[default] Way, /** A point on the ground within range. */ Point, /** A creature or a person within range. */ Target }

/// `power` is a share of the weapon's damage for people, and plain damage at level one for creatures. Each rank adds `more`.
#[derive(Clone, Debug, Deserialize)]
#[serde(tag = "do", rename_all = "snake_case", deny_unknown_fields)]
pub enum Act {
    /// A swing in front.
    Strike { arc: f32, reach: f32, power: f32, #[serde(default)] more: f32, harm: Option<DamageKind>, #[serde(default)] gives: Vec<Given>, #[serde(default)] push: f32 },
    Shoot {
        speed: f32, range: f32, #[serde(default = "thin")] width: f32, power: f32, #[serde(default)] more: f32, harm: Option<DamageKind>,
        #[serde(default = "one")] count: u8, /** Degrees. */ #[serde(default)] spread: f32, #[serde(default)] pierce: u8,
        /** Metres of the burst where it ends. */ #[serde(default)] burst: f32, #[serde(default)] gives: Vec<Given>, #[serde(default)] push: f32, #[serde(default)] look: String,
    },
    /// At once, around the aim.
    Blast { radius: f32, #[serde(default)] delay: f32, power: f32, #[serde(default)] more: f32, harm: Option<DamageKind>, #[serde(default)] gives: Vec<Given>, #[serde(default)] push: f32, #[serde(default)] look: String },
    /// Something that stays on the ground.
    Field { radius: f32, seconds: f32, every: f32, #[serde(default)] power: f32, #[serde(default)] more: f32, harm: Option<DamageKind>, #[serde(default)] heals: f32, #[serde(default)] gives: Vec<Given>, who: Who, #[serde(default)] look: String },
    /// Moves the one who acts. Hits what it crosses when it has power.
    Dash { distance: f32, speed: f32, #[serde(default)] power: f32, #[serde(default)] more: f32, #[serde(default)] gives: Vec<Given>, #[serde(default)] push: f32 },
    Heal { amount: f32, #[serde(default)] more: f32, #[serde(default)] radius: f32, who: Who },
    Give { gives: Vec<Given>, /** Added to the power of each rank. */ #[serde(default)] more: f32, #[serde(default)] radius: f32, who: Who },
    /// Negative pulls.
    Push { distance: f32, radius: f32 },
    Chain { jumps: u8, range: f32, power: f32, #[serde(default)] more: f32, harm: DamageKind, #[serde(default)] gives: Vec<Given> },
    /// A line that burns while it lasts.
    Beam { length: f32, width: f32, seconds: f32, /** Damage a second. */ power: f32, #[serde(default)] more: f32, harm: DamageKind, /** Degrees it sweeps. */ #[serde(default)] sweep: f32 },
    Summon { monster: MonsterId, count: u8, seconds: f32 },
    Trap { trigger: f32, seconds: f32, acts: Vec<Act>, #[serde(default)] look: String },
    /// A stale machine works for you.
    Hack { seconds: f32, #[serde(default)] more: f32 },
    /// Gets up the fallen in reach.
    Raise { radius: f32, /** Share of life. */ life: f32 },
}
fn thin() -> f32 { 0.25 }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Monster {
    pub id: String,
    pub name: String,
    pub note: String,
    /// Under `art/`, such as `beasts/stray`.
    pub sheet: String,
    #[serde(default = "whole")] pub scale: f32,
    pub family: Family,
    pub brain: Brain,
    pub level: [u8; 2],
    /// At level one. Numbers grow by `numbers::grown`.
    pub life: f32,
    #[serde(default)] pub armor: f32,
    #[serde(default)] pub resists: BTreeMap<DamageKind, f32>,
    /// Metres a second: when calm and when it hunts.
    pub speed: [f32; 2],
    pub radius: f32,
    pub height: f32,
    pub sight: f32,
    #[serde(default)] pub flies: bool,
    pub skills: Vec<Trick>,
    pub xp: u32,
    pub loot: LootId,
    #[serde(default)] pub lamps: Vec<Lamp>,
    #[serde(default)] pub fx: Vec<Emits>,
    #[serde(default)] pub sound: String,
    /// What it says when it notices someone.
    #[serde(default)] pub lines: Vec<String>,
    /// A boss has phases: below this share of life, these skills join.
    #[serde(default)] pub phases: Vec<Phase>,
}
fn whole() -> f32 { 1.0 }
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trick { pub skill: SkillId, /** Distances at which it is used. */ pub near: f32, pub far: f32, #[serde(default = "whole")] pub weight: f32 }
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Phase { pub below: f32, pub skills: Vec<Trick>, #[serde(default)] pub says: String, #[serde(default)] pub gives: Vec<Given> }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Loot { pub id: String, #[serde(default)] pub cells: [u32; 2], #[serde(default)] pub rolls: Vec<Roll> }
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Roll {
    pub chance: f32,
    #[serde(default)] pub item: Option<ItemId>,
    #[serde(default)] pub table: Option<LootId>,
    /// Any gear between these levels.
    #[serde(default)] pub gear: Option<[u8; 2]>,
    #[serde(default = "single")] pub count: [u16; 2],
}
fn single() -> [u16; 2] { [1, 1] }

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Lamp { /** Right-down, left-down and up, in metres from the foot. */ pub at: [f32; 3], pub color: String, pub radius: f32, #[serde(default = "whole")] pub power: f32, #[serde(default)] pub flicker: Flicker }
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Flicker { #[default] Steady, Failing, Fire, Strobe, Pulse, Beacon }
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Emits { /** Name of an emitter in the renderer, such as `fire` or `smoke`. */ pub kind: String, pub at: [f32; 3], #[serde(default = "whole")] pub size: f32 }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Prop {
    pub id: String,
    /// Under `art/`, such as `props/roadside`.
    pub sheet: String,
    /// A name in the sheet, or an animation.
    pub frame: String,
    /// Rectangles that stop people: x0, y0, x1, y1 in metres from the foot.
    #[serde(default)] pub blocks: Vec<[f32; 4]>,
    /// Height that stops light and sight. Zero lets both through.
    #[serde(default)] pub tall: f32,
    /// Height that throws the shadow of the sun, `tall` when it is missing.
    #[serde(default)] pub high: Option<f32>,
    /// Parts that throw the shadow of the sun in place of `high`: the shaft of a tower, the beam of a crane.
    #[serde(default)] pub casts: Vec<Cast>,
    #[serde(default)] pub lamps: Vec<Lamp>,
    #[serde(default)] pub fx: Vec<Emits>,
    /// Lies on the ground, under everything.
    #[serde(default)] pub flat: bool,
    /// Bends with the wind, 0 to 1.
    #[serde(default)] pub sway: f32,
    #[serde(default)] pub sound: String,
}

/// `at` is x0, y0, x1, y1 in metres from the foot, `from` and `to` are heights.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Cast { pub at: [f32; 4], #[serde(default)] pub from: f32, pub to: f32, #[serde(default)] pub round: bool }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Npc {
    pub id: String,
    pub name: String,
    /// What people call their work.
    pub title: String,
    /// Under `art/`, such as `people/ines`.
    pub sheet: String,
    /// `ui/portraits/<id>` when empty.
    #[serde(default)] pub portrait: String,
    /// The first page whose `when` holds opens the talk. Pages without `when` that an answer leads to are follow-ups, except `hub`.
    pub talk: Vec<Page>,
    /// Said in turn in place of the lines of `hub` when an answer leads back there.
    #[serde(default)] pub again: Vec<String>,
    /// The world shows this person only to those for whom all of this holds.
    #[serde(default)] pub when: Vec<When>,
    #[serde(default)] pub sells: Vec<ItemId>,
    /// Said aloud now and then.
    #[serde(default)] pub barks: Vec<String>,
}
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Page { #[serde(default)] pub id: String, #[serde(default)] pub when: Vec<When>, pub says: Vec<String>, #[serde(default)] pub answers: Vec<Answer> }
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Answer { pub text: String, #[serde(default)] pub when: Vec<When>, #[serde(default)] pub deeds: Vec<Deed>, /** Page that follows. The talk ends without one. */ #[serde(default)] pub to: Option<String> }

#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum When { Level(u8), New(QuestId), /** The quest waits at this step, from 0. */ At(QuestId, u8), Done(QuestId), Has(ItemId, u16), Cells(u32), Flag(String, i32), NoFlag(String), Class(ClassId), Trade(TradeId, u8), Hand(bool), Not(Box<When>) }
#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Deed { Start(QuestId), /** Ends the step that waits. */ Advance(QuestId), Give(ItemId, u16), Take(ItemId, u16), Cells(i32), Xp(u32), Flag(String, i32), Heal, Open(Desk), Go(MapId) }
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Desk { Shop, Exchange, Stalls, Stash, Intake, Repair, Respec, Board }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Quest {
    pub id: String,
    pub name: String,
    /// `prologue`, `one` to `four`, or `work` for jobs outside the story.
    pub act: String,
    pub level: u8,
    /// Paragraph for the journal.
    pub note: String,
    pub steps: Vec<Goal_>,
    #[serde(default)] pub xp: u32,
    #[serde(default)] pub cells: u32,
    #[serde(default)] pub gives: Vec<Some_>,
    #[serde(default)] pub trade: Option<(TradeId, u32)>,
    /// Hours until it can be done again. Zero is once.
    #[serde(default)] pub again: f32,
}
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Goal_ { /** Line in the tracker. */ pub text: String, pub goal: Goal, /** Where to point the map. */ #[serde(default)] pub map: Option<MapId>, #[serde(default)] pub place: String }
#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Goal { Talk(NpcId), Slay(MonsterId, u16), Hold(ItemId, u16), Reach(MapId, String), Make(ItemId, u16), Gather(NodeId, u16), Sell(u16), /** Stand in a named place while it is 04:10. */ Listen(MapId, String), /** Act on a named place. */ Touch(MapId, String), Supply(u16) }

/// What an exchange deals in.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Exchange { pub map: MapId, pub goods: Vec<Good> }
#[derive(Clone, Copy, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Good { pub item: ItemId, /** Stock at which the price is the value of the item. */ pub fair: u32, /** Made and used in an hour. */ #[serde(default)] pub makes: f32, #[serde(default)] pub uses: f32 }

/// Named and enchanted gear: words that a found thing may carry.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Affix { pub word: String, /** What saves may still call it. */ #[serde(default)] pub was: Vec<String>, /** Before or after the name. */ #[serde(default)] pub after: bool, pub bonus: Stat, /** At level 1 and at level 30. */ pub amount: [f32; 2], pub kinds: Vec<ItemKind>, #[serde(default = "whole")] pub weight: f32 }

/// Number of the word that is called so, or was.
pub fn affix(word: &str) -> Option<u16> {
    let all = &content().affixes;
    all.iter().position(|a| a.word == word).or_else(|| all.iter().position(|a| a.was.iter().any(|w| w == word))).map(|i| i as u16)
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MapInfo { pub id: String, pub name: String, pub note: String, pub kind: MapKind, pub level: [u8; 2], /** Place on the chart, 0 to 1. */ pub at: [f32; 2] }

/// Something to read that lies about. Reading it is between the client and the player.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Note { pub id: String, /** Where it belongs, for whoever draws the maps. */ pub map: MapId, #[serde(default)] pub spot: String, pub print: Print, pub text: String }
words! {
    /// What a note is written on, and by whom. A sight is only seen: nobody wrote it.
    Print { Paper, Board, Wall, Screen, Receipt, Underwriter, Attendant, Sight }
}

macro_rules! content {
    ($($list:ident $kind:literal $thing:ident),+ ; $($plain:ident $other:ident),+) => {
        /// Everything that was read. The lists keep the order of their names.
        #[derive(Debug, Default)]
        pub struct Content { $(pub $list: Vec<$thing>,)+ $(pub $plain: Vec<$other>,)+ pub mark: u64 }
        const LISTS: &[(&str, &str)] = &[$((stringify!($list), $kind)),+];
        impl Content {
            fn fill(all: &mut Lists, faults: &mut Vec<String>) -> Content {
                Content { $($list: read(all, stringify!($list), faults),)+ $($plain: read(all, stringify!($plain), faults),)+ mark: 0 }
            }
        }
    };
}
content! {
    items "item" Item, recipes "recipe" Recipe, trades "trade" Trade, stations "station" Station, nodes "node" Node, classes "class" Class,
    skills "skill" Skill, monsters "monster" Monster, loot "loot" Loot, npcs "npc" Npc, quests "quest" Quest, props "prop" Prop, maps "map" MapInfo, notes "note" Note ;
    exchanges Exchange, affixes Affix
}

type Lists = BTreeMap<String, Vec<serde_json::Value>>;

fn name_of(v: &serde_json::Value) -> String { v.get("id").or_else(|| v.get("word")).or_else(|| v.get("map")).and_then(|i| i.as_str()).unwrap_or("?").to_string() }

fn read<T: DeserializeOwned>(all: &mut Lists, list: &str, faults: &mut Vec<String>) -> Vec<T> {
    let Some(things) = all.get_mut(list) else { return vec![] };
    let mut good = vec![];
    things.retain(|v| match T::deserialize(v) { Ok(t) => { good.push(t); true } Err(e) => { faults.push(format!("{list}/{}: {e}", name_of(v))); false } });
    good
}

impl Content {
    /// Reads files that each hold an object of lists, such as `{"items": [...], "recipes": [...]}`.
    /// Things with faults are left out, and so is what needs them.
    pub fn read<'a>(files: impl IntoIterator<Item = (&'a str, &'a str)>) -> (Content, Vec<String>) {
        let (mut all, mut faults) = (Lists::new(), vec![]);
        let mut mark = 0xcbf2_9ce4_8422_2325u64;
        for (file, text) in files {
            for b in text.bytes() { mark = (mark ^ u64::from(b)).wrapping_mul(0x100_0000_01b3) }
            let lists: BTreeMap<String, Vec<serde_json::Value>> = match serde_json::from_str(text) { Ok(l) => l, Err(e) => { faults.push(format!("{file}: {e}")); continue } };
            for (list, things) in lists {
                if !LISTS.iter().any(|l| l.0 == list) && !["exchanges", "affixes", "voices"].contains(&&*list) { faults.push(format!("{file}: no list is called {list}")); continue }
                all.entry(list).or_default().extend(things);
            }
        }
        for (list, _) in LISTS {
            let Some(things) = all.get_mut(*list) else { continue };
            things.sort_by_key(name_of);
            things.dedup_by(|b, a| { let same = name_of(a) == name_of(b); if same { faults.push(format!("{list}: two things are called {}", name_of(a))) } same });
        }
        loop {
            let names: Names = LISTS.iter().map(|(list, kind)| (*kind, all.get(*list).map(|l| l.iter().enumerate().map(|(i, t)| (name_of(t), i as u16)).collect()).unwrap_or_default())).collect();
            READING.with(|r| *r.borrow_mut() = names.clone());
            let before = faults.len();
            let mut content = Content::fill(&mut all, &mut faults);
            READING.with(|r| r.borrow_mut().clear());
            if faults.len() == before { content.mark = mark; NAMES.set(names).ok(); return (content, faults) }
        }
    }
}

include!(concat!(env!("OUT_DIR"), "/files.rs"));

/// The content in use. What has faults is left out and named on the console. A dev build with `ERMO_TRY=<folder>` reads that
/// folder when it runs.
pub fn content() -> &'static Content {
    CONTENT.get_or_init(|| {
        let own = std::env::var("ERMO_TRY").ok().filter(|_| cfg!(debug_assertions)).map(|f| folder(f.as_ref()));
        let (c, faults) = match &own { Some(files) => Content::read(files.iter().map(|f| (f.0.as_str(), f.1.as_str()))), None => Content::read(FILES.iter().copied()) };
        for f in faults { eprintln!("content: {f}") }
        c
    })
}

/// Every JSON file under a folder, by name. The program ends when one cannot be read.
fn folder(root: &std::path::Path) -> Vec<(String, String)> {
    fn gather(at: &std::path::Path, out: &mut Vec<(String, String)>) -> std::io::Result<()> {
        for e in std::fs::read_dir(at)? { let p = e?.path(); if p.is_dir() { gather(&p, out)? } else if p.extension().is_some_and(|e| e == "json") { out.push((p.display().to_string(), std::fs::read_to_string(&p)?)) } }
        Ok(())
    }
    let mut out = vec![];
    let why = match gather(root, &mut out) { Ok(()) if out.is_empty() => "it holds no JSON".to_string(), Ok(()) => { out.sort(); return out } Err(e) => e.to_string() };
    eprintln!("ERMO_TRY: the content in {} cannot be read: {why}.", root.display());
    std::process::exit(1)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Reads one file as if it were all the content there is.
    fn small(text: &str) -> (Content, Vec<String>) { content(); Content::read([("small.json", text)]) }
    const ROD: &str = r#"{"id": "rod", "name": "Rod", "note": "", "icon": "raw/rod", "kind": "material", "tier": 1, "weight": 1, "stack": 9, "value": 2}"#;

    #[test]
    fn what_has_faults_goes_with_all_that_needs_it() {
        let loot = r#"{"id": "heap", "rolls": [{"chance": 1, "item": "rod"}]}, {"id": "pile", "rolls": [{"chance": 1, "table": "hole"}]}, {"id": "hole", "rolls": [{"chance": 1, "item": "gold"}]}"#;
        let (c, faults) = small(&format!(r#"{{"items": [{ROD}], "loot": [{loot}]}}"#));
        assert_eq!((c.items.len(), c.loot.iter().map(|l| l.id.as_str()).collect::<Vec<_>>()), (1, vec!["heap"]));
        assert!(faults.len() == 2 && faults[0].contains("loot/hole") && faults[0].contains("gold") && faults[1].contains("loot/pile"), "{faults:?}");
    }

    #[test]
    fn names_of_the_content_in_use_do_not_help_another() {
        let known = &content().items[0].id;
        let (c, faults) = small(&format!(r#"{{"items": [{ROD}], "loot": [{{"id": "heap", "rolls": [{{"chance": 1, "item": "{known}"}}]}}]}}"#));
        assert!(c.loot.is_empty() && faults.len() == 1, "{faults:?}");
        assert!(ItemId::find(known).is_some() && ItemId::find("rod").is_none());
    }

    #[test]
    fn strange_files_are_named() {
        for (text, word) in [("{", "small.json"), (r#"{"itmes": []}"#, "itmes"), (&format!(r#"{{"items": [{ROD}, {ROD}]}}"#), "two things"), (r#"{"items": [{"id": "rod", "colour": 1}]}"#, "items/rod")] {
            let (_, faults) = small(text);
            assert!(faults.len() == 1 && faults[0].contains(word), "{text}: {faults:?}");
        }
        assert_ne!(small(r#"{"items": []}"#).0.mark, small(r#"{"items":  []}"#).0.mark);
    }

    #[test]
    fn names_stand_in_files_and_numbers_on_the_wire() {
        for i in ItemId::all() {
            assert_eq!(serde_json::from_str::<ItemId>(&serde_json::to_string(&i).unwrap()).unwrap(), i);
            assert_eq!(postcard::from_bytes::<ItemId>(&postcard::to_stdvec(&i).unwrap()).unwrap(), i);
        }
        assert_eq!(serde_json::to_string(&ItemId(0)).unwrap(), format!("{:?}", content().items[0].id));
        assert!(serde_json::from_str::<ItemId>(r#""no_such_thing""#).is_err());
        assert!(postcard::from_bytes::<ItemId>(&postcard::to_stdvec(&(content().items.len() as u16)).unwrap()).is_err());
    }

    #[test]
    fn old_words_lead_to_new_ones() {
        let all = &content().affixes;
        for (i, a) in all.iter().enumerate() {
            assert_eq!(affix(&a.word), Some(i as u16));
            for w in &a.was { assert!(affix(w) == Some(i as u16) && all.iter().all(|b| b.word != *w), "{w} is two words") }
        }
        assert!(all.iter().any(|a| !a.was.is_empty()) && affix("no such word").is_none());
    }
}
