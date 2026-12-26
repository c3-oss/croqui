//! Messages between the clients and the server, in `postcard`.

use crate::content::{ClassId, Desk, Effect, ItemId, MapId, MonsterId, NodeId, NpcId, QuestId, RecipeId, SkillId, Slot, StationId};
use crate::person::{Character, Stack};
use serde::{Deserialize, Serialize, de::DeserializeOwned};

/// Goes up when the messages change.
pub const VERSION: u32 = 3;

pub fn pack<T: Serialize>(t: &T) -> Vec<u8> { postcard::to_stdvec(t).expect("a message can be written") }
pub fn open<T: DeserializeOwned>(bytes: &[u8]) -> Option<T> { postcard::from_bytes(bytes).ok() }

/// Someone or something in a map, for as long as it is there.
pub type Eid = u32;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Up {
    Hello { version: u32, mark: u64, token: Option<String> },
    Register { name: String, pass: String },
    Login { name: String, pass: String },
    Logout,
    Make { name: String, class: ClassId, body: u8 },
    Forget { name: String },
    Enter { name: String },
    /// Back to the list of characters.
    Leave,
    /// Sends a hand of the account to rest. A new `Open` answers.
    Rest { name: String },
    /// A key for an agent, for all hands of the account. The last one stops working.
    AgentKey,

    /// One step of walking, twenty times a second while moving. The way is a unit vector times 100.
    Step { seq: u32, dx: i8, dy: i8 },
    /// Faces somewhere without walking.
    Face { x: f32, y: f32 },
    /// The skill, the point it is aimed at and who is there.
    Do { skill: SkillId, x: f32, y: f32, target: Option<Eid> },
    /// Ends something held, such as a guard.
    Stop,
    /// Talks, takes, works, opens, raises or goes through.
    Touch { who: Eid },
    /// Gives up while down and wakes at home.
    GiveUp,
    Say { on: Channel, text: String },

    Learn { skill: SkillId },
    Raise { attribute: u8 },
    Bar { at: u8, skill: Option<SkillId> },

    Move { from: Place, to: Place, count: u16 },
    Use { at: Place },
    Drop { at: Place, count: u16 },
    /// Into the stash of another character of the account, at the lockers.
    Pass { to: String, at: Place, count: u16 },
    Sort,

    Craft { recipe: RecipeId, count: u16 },
    /// Ends the work that is being done.
    Halt,

    Answer { answer: u8 },
    Buy { item: ItemId, count: u16 },
    Sell { at: Place, count: u16 },
    Mend { at: Option<Place> },
    Respec,
    /// The exchange of the hold.
    Trade { item: ItemId, count: u16, buy: bool },
    Stalls(Stalls),
    Supply { item: ItemId, count: u16 },
    Follow { quest: Option<QuestId> },
    Drop_ { quest: QuestId },
    Crew(Crew),
    Close,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Channel { Near, Hold, Crew, World }

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum Place { Bag(u8), Worn(Slot), Stash(u8) }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Stalls {
    /// What is on offer in this hold, of one item or of all, and what is asked for.
    Look { item: Option<ItemId>, page: u16 },
    Mine,
    /// Leaves a thing for sale. The price is for each.
    Offer { at: Place, count: u16, price: u32 },
    /// Asks for a thing and leaves the cells.
    Ask { item: ItemId, count: u16, price: u32 },
    Buy { id: u64, count: u16 },
    Fill { id: u64, count: u16 },
    Cancel { id: u64 },
    /// Takes what was sold or bought meanwhile.
    Collect,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Crew { Invite { name: String }, Accept, Refuse, Leave, Remove { name: String } }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Down {
    Welcome { version: u32, mark: u64, online: u32 },
    /// The account is open. The token opens it again.
    Open { account: String, token: String, people: Vec<Person> },
    Closed,
    Refused { why: String },
    AgentKey { key: String, address: String },

    /// A new map. The client loads `/maps/<id>.json` and its pictures, and plays when it is ready.
    Enter { map: MapId, me: Eid, at: [f32; 2], clock: f32 },
    /// The whole character. Comes when one enters and when anything in it changes, at most ten times a second.
    Me(Box<Character>),
    Frame(Frame),
    News(Vec<News>),
    Said { on: Channel, who: String, from: Option<Eid>, text: String },
    /// A line for the log.
    Note { text: String, kind: Tone },

    Talk { npc: NpcId, says: Vec<String>, answers: Vec<String>, more: bool },
    /// A desk of the hold opens.
    Desk { desk: Desk, npc: Option<NpcId> },
    /// A station opens and lists every recipe it knows.
    Station { station: StationId },
    Working { recipe: RecipeId, left: u16, seconds: f32 },
    Worked { recipe: RecipeId, made: Stack, xp: u32 },
    Exchange { rows: Vec<Rate> },
    Offers { rows: Vec<Offer>, asks: Vec<Offer>, page: u16, pages: u16 },
    /// `town` says what townspeople bought last and still buy today.
    Mine { rows: Vec<Offer>, asks: Vec<Offer>, cells: u32, things: Vec<Stack>, town: String },
    Intake(Intake),
    Shut,

    Crew { people: Vec<Mate> },
    Invited { by: String },
    /// Hour of the game in seconds since midnight, sent every minute, and people in the world.
    Clock { seconds: f32, online: u32 },
    /// The silence of 04:10 began. It lasts `numbers::ELEVEN` seconds.
    Eleven { voice: Option<String> },
    /// The characters of the account, while one of them plays.
    People { people: Vec<Person> },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Tone { Plain, Good, Bad, Loot, Quest, Trade, World }

/// A row in the list of characters.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Person { pub name: String, pub class: ClassId, pub body: u8, pub level: u8, pub map: MapId, pub cells: u32, pub played: u32, pub awake: bool, /** What a hand last did, in a few words. */ pub did: String }

/// What changed around one character. Things out of sight are `gone`.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Frame { pub tick: u32, /** Last step that was walked. */ pub ack: u32, pub me: Now, pub seen: Vec<Seen>, pub gone: Vec<Eid> }

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Now { pub x: f32, pub y: f32, pub life: f32, pub charge: f32, /** Seconds until each skill may be used again. */ pub rests: Vec<(SkillId, f32)>, pub effects: Vec<Cling>, /** Seconds left before one wakes at home. */ pub down: Option<f32>, pub stuck: bool }
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Cling { pub effect: Effect, pub power: f32, pub left: f32 }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Seen { pub id: Eid, pub x: f32, pub y: f32, pub face: u8, pub doing: Doing, /** 0 to 255. */ pub life: u8, /** One bit for each `Effect`. */ pub effects: u32, pub intro: Option<Box<Intro>> }

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub enum Doing { Stand, Walk, Run, /** Raises a skill that lands after this many seconds. */ Act { skill: SkillId, seconds: f32 }, Work, Rest, Down, Dead }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Intro {
    Player { name: String, class: ClassId, body: u8, level: u8, crew: bool, agent: bool, /** Whose hand it is: the first person of the account. */ of: Option<String> },
    Monster { kind: MonsterId, level: u8, /** A better one of its kind, with a name. */ named: Option<String>, boss: bool },
    /// A creature that fights for someone.
    Helper { kind: MonsterId, level: u8, of: String },
    Npc { npc: NpcId },
    Loot { item: Option<ItemId>, quality: crate::content::Quality, name: String, count: u16, cells: u32 },
    Node { node: NodeId, look: u8, left: u8 },
    Station { station: StationId },
    Portal { to: MapId, open: bool },
}

/// Something that happened and is shown once.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum News {
    /// `amount` below zero is healing.
    Hit { who: Eid, by: Option<Eid>, amount: i32, kind: crate::content::DamageKind, crit: bool, stopped: bool },
    /// A skill lands. `x, y` is where it is aimed.
    Lands { who: Eid, skill: SkillId, x: f32, y: f32 },
    /// Where a skill will land, for everyone to see.
    Warns { who: Eid, skill: SkillId, x: f32, y: f32, seconds: f32 },
    /// A shot that flies until it ends or a `ShotEnds` comes.
    Shot { id: u32, who: Eid, skill: SkillId, x: f32, y: f32, dx: f32, dy: f32, speed: f32, range: f32 },
    ShotEnds { id: u32, x: f32, y: f32, hit: bool },
    /// Something that stays on the ground, and when it goes.
    Field { id: u32, skill: SkillId, x: f32, y: f32, radius: f32, seconds: f32 },
    FieldEnds { id: u32 },
    Beam { who: Eid, skill: SkillId, dx: f32, dy: f32, length: f32, seconds: f32, sweep: f32 },
    Chain { skill: SkillId, points: Vec<[f32; 2]> },
    Dies { who: Eid },
    Rises { who: Eid },
    Level { who: Eid, level: u8 },
    /// A line above someone.
    Line { who: Eid, text: String },
    Took { who: Eid, item: Option<ItemId>, count: u16, cells: u32 },
    Xp { amount: u32 },
    TradeXp { trade: crate::content::TradeId, amount: u32, level: u8 },
    Quest { quest: QuestId, done: bool },
    /// A burst of the renderer, somewhere.
    Burst { look: String, x: f32, y: f32, size: f32 },
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Rate { pub item: ItemId, pub stock: u32, /** What one pays and what one gets for one. */ pub buy: u32, pub sell: u32, /** Change since an hour ago, as a share. */ pub trend: f32 }
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Offer { pub id: u64, pub who: String, pub thing: Stack, pub price: u32, /** Hours left. */ pub left: f32 }
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Mate { pub name: String, pub class: ClassId, pub level: u8, pub life: u8, pub charge: u8, pub map: MapId, pub at: [f32; 2], pub online: bool }

/// The container that the holds are waking.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Intake { pub number: u32, pub needs: Vec<(ItemId, u32, u32)>, /** Share done. */ pub done: f32, pub people: u32, /** Points of this character and the best of all. */ pub mine: u32, pub best: Vec<(String, u32)> }

impl Default for Place { fn default() -> Place { Place::Bag(0) } }
