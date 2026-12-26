//! Colors, letters and words.

use egui::{Color32, FontData, FontDefinitions, FontFamily, FontId};
use rules::content::{DamageKind, Effect, Quality, Stat};
use rules::wire::Tone;
use std::sync::Arc;

pub const INK: Color32 = Color32::from_rgb(0xdd, 0xd6, 0xc2);
pub const DIM: Color32 = Color32::from_rgb(0xa9, 0xa8, 0x9a);
pub const FAINT: Color32 = Color32::from_rgb(0x84, 0x88, 0x7e);
pub const DARK: Color32 = Color32::from_rgb(0x0b, 0x0d, 0x0c);
pub const AMBER: Color32 = Color32::from_rgb(0xe8, 0xa9, 0x3a);
pub const RED: Color32 = Color32::from_rgb(0xe0, 0x5a, 0x43);
pub const GREEN: Color32 = Color32::from_rgb(0x8c, 0xc2, 0x6a);
pub const TEAL: Color32 = Color32::from_rgb(0x67, 0xcf, 0xc0);
pub const BLUE: Color32 = Color32::from_rgb(0x74, 0xa9, 0xe0);

/// The faces: running text, strong text, notes, figures of one width, titles and small headings. The last five are for what others wrote.
#[derive(Clone, Copy, PartialEq)]
pub enum Face { Text, Strong, Note, Figures, Title, Label, Hand, Brush, Typed, Terminal, Receipt }
use Face::*;

#[derive(Clone, Copy, PartialEq)]
pub struct Type(pub Face, pub f32);
pub const BODY: Type = Type(Text, 18.0);
pub const STRONG: Type = Type(Strong, 18.0);
pub const SMALL: Type = Type(Text, 16.0);
pub const SMALL_STRONG: Type = Type(Strong, 16.0);
pub const NOTE: Type = Type(Note, 17.0);
pub const FIGURE: Type = Type(Figures, 18.0);
pub const SMALL_FIGURE: Type = Type(Figures, 16.0);
/// Pixels of the smallest letters, whatever the window.
pub const LEAST: f32 = 13.0;
pub const TINY: Type = Type(Strong, 14.0);
pub const LABEL: Type = Type(Strong, 18.0);
pub const HEAD: Type = Type(Label, 22.0);
pub const TITLE: Type = Type(Title, 30.0);

impl Type {
    /// Stencils fall apart when they are small: the text face stands in for them.
    pub fn stencil(self) -> bool { matches!(self.0, Label | Title) && self.1 >= 21.0 }
}
impl From<Type> for FontId {
    fn from(t: Type) -> FontId {
        let name = match if t.0 == Label && !t.stencil() { Strong } else { t.0 } { Text => return FontId::proportional(t.1), Strong => "strong", Note => "note", Figures => "figures", Title => "title", Label => "label", Hand => "hand", Brush => "brush", Typed => "typed", Terminal => "terminal", Receipt => "receipt" };
        FontId::new(t.1, FontFamily::Name(name.into()))
    }
}

pub fn fonts() -> FontDefinitions {
    let mut f = FontDefinitions::empty();
    let all: [(&str, &'static [u8]); 11] = [
        ("text", include_bytes!("../../art/fonts/text.ttf")), ("strong", include_bytes!("../../art/fonts/strong.ttf")), ("note", include_bytes!("../../art/fonts/note.ttf")),
        ("figures", include_bytes!("../../art/fonts/figures.ttf")), ("title", include_bytes!("../../art/fonts/title.ttf")), ("label", include_bytes!("../../art/fonts/label.ttf")),
        ("hand", include_bytes!("../../art/fonts/hand.ttf")), ("brush", include_bytes!("../../art/fonts/brush.ttf")), ("typed", include_bytes!("../../art/fonts/typed.ttf")), ("terminal", include_bytes!("../../art/fonts/terminal.ttf")), ("receipt", include_bytes!("../../art/fonts/receipt.ttf")),
    ];
    for (name, bytes) in all {
        f.font_data.insert(name.into(), Arc::new(FontData::from_static(bytes)));
        // Arrows are only in the stencil.
        f.families.insert(FontFamily::Name(name.into()), vec![name.into(), "text".into(), "label".into()]);
    }
    f.families.insert(FontFamily::Proportional, vec!["text".into(), "label".into()]);
    f.families.insert(FontFamily::Monospace, vec!["figures".into(), "text".into(), "label".into()]);
    f
}

pub fn hex(s: &str) -> Color32 { let v = u32::from_str_radix(s.trim_start_matches('#'), 16).unwrap_or(0x0088_8888); Color32::from_rgb((v >> 16) as u8, (v >> 8) as u8, v as u8) }
pub fn mix(a: Color32, b: Color32, t: f32) -> Color32 { a.lerp_to_gamma(b, t.clamp(0.0, 1.0)) }
pub fn fade(c: Color32, a: f32) -> Color32 { c.gamma_multiply(a.clamp(0.0, 1.0)) }

pub fn quality(q: Quality) -> Color32 {
    match q { Quality::Scrap => Color32::from_rgb(0x99, 0x99, 0x91), Quality::Plain => INK, Quality::Sound => Color32::from_rgb(0x90, 0xcc, 0x7c), Quality::Fine => Color32::from_rgb(0x79, 0xb4, 0xec), Quality::Master => Color32::from_rgb(0xf0, 0xbd, 0x44), Quality::Named => Color32::from_rgb(0xf4, 0x83, 0x4a) }
}
pub fn quality_name(q: Quality) -> &'static str { match q { Quality::Scrap => "Scrap", Quality::Plain => "Plain", Quality::Sound => "Solid", Quality::Fine => "Fine", Quality::Master => "Masterwork", Quality::Named => "Named" } }
pub fn quality_frame(q: Quality) -> &'static str { match q { Quality::Scrap => "quality_scrap", Quality::Plain => "quality_plain", Quality::Sound => "quality_sound", Quality::Fine => "quality_fine", Quality::Master => "quality_master", Quality::Named => "quality_named" } }

pub fn harm(k: DamageKind) -> Color32 { match k { DamageKind::Blunt | DamageKind::Pierce => INK, DamageKind::Fire => Color32::from_rgb(0xff, 0x8d, 0x3c), DamageKind::Shock => Color32::from_rgb(0x9f, 0xd8, 0xff), DamageKind::Toxin => Color32::from_rgb(0xb4, 0xd6, 0x4c), DamageKind::Cold => Color32::from_rgb(0x8f, 0xf0, 0xe4) } }
pub fn harm_name(k: DamageKind) -> &'static str { match k { DamageKind::Blunt => "blunt", DamageKind::Pierce => "piercing", DamageKind::Fire => "fire", DamageKind::Shock => "shock", DamageKind::Toxin => "toxin", DamageKind::Cold => "cold" } }

pub fn tone(t: Tone) -> Color32 { match t { Tone::Plain => DIM, Tone::Good => GREEN, Tone::Bad => RED, Tone::Loot => INK, Tone::Quest => AMBER, Tone::Trade => BLUE, Tone::World => TEAL } }

/// What a stat is called, and whether it is a share.
pub fn stat(s: Stat) -> (&'static str, bool) {
    use Stat::*;
    match s {
        Might => ("Might", false), Reflex => ("Reflex", false), Grit => ("Grit", false), Wit => ("Wit", false), Life => ("Life", false), Charge => ("Charge", false),
        LifeRegen => ("Life a second", false), ChargeRegen => ("Charge a second", false), Armor => ("Armor", false), Damage => ("Damage", true), AttackSpeed => ("Attack speed", true),
        CritChance => ("Critical chance", true), CritDamage => ("Critical damage", true), MoveSpeed => ("Walking speed", true), FireDamage => ("Fire damage", true), ShockDamage => ("Shock damage", true),
        ToxinDamage => ("Toxin damage", true), ColdDamage => ("Cold damage", true), ResistFire => ("Fire resistance", true), ResistShock => ("Shock resistance", true), ResistToxin => ("Toxin resistance", true),
        ResistCold => ("Cold resistance", true), Carry => ("Load", false), Light => ("Light", false), Find => ("Better finds", true), LifeOnHit => ("Life on hit", false), Cooldown => ("Skills ready sooner", true),
        Healing => ("Healing", true), Yield => ("More from gathering", true),
    }
}
/// `+12` or `+8%`, without a sign when `plain`.
pub fn amount(s: Stat, v: f32, plain: bool) -> String {
    let sign = if plain { "" } else if v < 0.0 { "\u{2212}" } else { "+" };
    let v = if plain { v } else { v.abs() };
    match s {
        _ if stat(s).1 => format!("{sign}{}%", short(v * 100.0)),
        Stat::Light => format!("{sign}{} m", short(v)),
        Stat::Carry => format!("{sign}{} kg", short(v)),
        _ => format!("{sign}{}", short(v)),
    }
}
/// At most one decimal, and none when it is zero.
pub fn short(v: f32) -> String { let r = (v * 10.0).round() / 10.0; if (r - r.round()).abs() < 0.05 || r.abs() >= 100.0 { format!("{}", r.round()) } else { format!("{r:.1}") } }
pub fn cells(n: u32) -> String { if n == 1 { "1 cell".into() } else { format!("{} cells", thousands(n)) } }
/// `12,340`.
pub fn thousands(n: u32) -> String {
    let s = n.to_string();
    let mut out = String::new();
    for (i, c) in s.chars().enumerate() { if i > 0 && (s.len() - i) % 3 == 0 { out.push(',') } out.push(c) }
    out
}
pub fn seconds(s: f32) -> String { if s >= 3600.0 { format!("{} h", (s / 3600.0).round()) } else if s >= 60.0 { format!("{}:{:02}", s as u32 / 60, s as u32 % 60) } else if s >= 10.0 { format!("{} s", s.ceil()) } else { format!("{s:.1} s") } }
pub fn waits(s: f32) -> String { if s >= 9.95 { format!("{}", s.ceil()) } else { format!("{s:.1}") } }

/// What an effect is called, and whether it is good to have.
pub fn effect(e: Effect) -> (&'static str, bool) {
    use Effect::*;
    match e {
        Burn => ("Burning", false), Poison => ("Poisoned", false), Bleed => ("Bleeding", false), Chill => ("Chilled", false), Slow => ("Slowed", false), Root => ("Held", false), Stun => ("Stunned", false), Shocked => ("Shocked", false),
        Weak => ("Weakened", false), Exposed => ("Exposed", false), Silence => ("Silenced", false), Dark => ("In the dark", false), Haste => ("Quick", true), Fury => ("Furious", true), Guard => ("On guard", true), Regen => ("Mending", true),
        Shield => ("Shielded", true), Hidden => ("Hidden", true), Marked => ("Marked", false), Fed => ("Fed", true), Warm => ("Warm", true), Hacked => ("Turned", true), Taunted => ("Taunted", false),
    }
}
pub fn effect_note(e: Effect) -> &'static str {
    use Effect::*;
    match e {
        Burn | Poison | Bleed => "Loses life every second.", Chill | Slow => "Walks and strikes slower.", Root => "Cannot walk.", Stun => "Cannot do anything.", Shocked => "Takes more shock damage.", Weak => "Strikes for less.", Exposed => "Armor stops less.",
        Silence => "Cannot use skills.", Dark => "Cannot see as far.", Haste => "Walks and strikes faster.", Fury => "Strikes harder.", Guard => "Stops part of every blow.", Regen => "Gets life back every second.", Shield => "Takes blows before life does.",
        Hidden => "Creatures do not notice.", Marked => "Everyone hits it harder.", Fed => "Gets life back faster.", Warm => "The cold does less.", Hacked => "Fights for someone else.", Taunted => "Only sees the one who called.",
    }
}
/// `a baton`, `an axe`.
pub fn one(s: &str) -> String { format!("{} {s}", if s.starts_with(['a', 'e', 'i', 'o', 'u', 'A', 'E', 'I', 'O', 'U']) { "an" } else { "a" }) }
/// Word of an effect as the content writes it, for its picture.
pub fn word<T: std::fmt::Debug>(t: T) -> String { let mut out = String::new(); for c in format!("{t:?}").chars() { if c.is_uppercase() && !out.is_empty() { out.push('_') } out.extend(c.to_lowercase()) } out }

pub const ATTRIBUTES: [(&str, &str); 4] = [
    ("Might", "Harder blows up close, and a heavier load."), ("Reflex", "Harder shots, more critical blows, quicker hands."),
    ("Grit", "Life, armor and faster healing."), ("Wit", "Charge, how fast it comes back, and stronger skills."),
];
