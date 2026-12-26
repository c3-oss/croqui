//! What there is to hear, from `audio/names.txt`, and which sound goes with a ground, a creature or a prop.

use std::collections::HashMap;
use std::sync::LazyLock;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Bus { Effects, Interface, Ambience, Music }

/// A line of `audio/names.txt`.
#[derive(Clone, Copy, Debug)]
pub struct Entry {
    pub name: &'static str,
    /// Files `name_1` to `name_n`, or 0 for a single file called `name`.
    pub takes: u8,
    /// In decibels.
    pub level: f32,
    /// Who stays when voices run out, 0 to 9.
    pub rank: u8,
    /// Metres to silence. Zero for a sound without a place.
    pub reach: f32,
    /// Belongs to a stale machine and stops at 04:10.
    pub machine: bool,
    /// Rings in the room.
    pub rings: bool,
    /// Never twice within a few seconds.
    pub seldom: bool,
    /// Maps that need it, or `all`.
    pub maps: &'static str,
    pub bus: Bus,
}

impl Entry {
    /// Names to load, each a file `/audio/<name>.ogg`.
    pub fn files(&self) -> impl Iterator<Item = String> + use<> {
        let (name, takes) = (self.name, self.takes);
        (takes.min(1)..=takes).map(move |i| if i == 0 { name.to_string() } else { format!("{name}_{i}") })
    }
    pub fn needed(&self, map: &str) -> bool { self.maps == "all" || self.maps.split(',').any(|m| m == map) }
    /// Heard at every moment, so it comes before the rest.
    pub fn common(&self) -> bool { ["ui/", "step/", "hit/", "swing/"].iter().any(|f| self.name.starts_with(f)) }
    /// Read piece by piece while it sounds, and never held open.
    pub fn streams(&self) -> bool { matches!(self.bus, Bus::Music | Bus::Ambience) }
}

pub static LIST: LazyLock<Vec<Entry>> = LazyLock::new(|| {
    include_str!("../../audio/names.txt").lines().filter(|l| !l.starts_with('#') && !l.trim().is_empty()).map(|l| {
        let f: Vec<&'static str> = l.split_whitespace().collect();
        let bus = match f[0].split('/').next() { Some("ui") => Bus::Interface, Some("amb") => Bus::Ambience, Some("music") => Bus::Music, _ => Bus::Effects };
        Entry { name: f[0], takes: f[1].parse().unwrap(), level: f[2].parse().unwrap(), rank: f[3].parse().unwrap(), reach: f[4].parse().unwrap(), machine: f[5].contains('m'), rings: f[5].contains('r'), seldom: f[5].contains('s'), maps: f[6], bus }
    }).collect()
});
static BY_NAME: LazyLock<HashMap<&'static str, usize>> = LazyLock::new(|| LIST.iter().enumerate().map(|(i, e)| (e.name, i)).collect());

/// The place in `LIST` of a name.
pub fn find(name: &str) -> Option<usize> { BY_NAME.get(name).copied() }

/// The entry a file belongs to and its take, from 0.
pub fn file(name: &str) -> Option<(usize, usize)> {
    if let Some(i) = find(name) && LIST[i].takes == 0 { return Some((i, 0)) }
    let (base, take) = name.rsplit_once('_')?;
    let (i, take) = (find(base)?, take.parse::<usize>().ok()?);
    (1..=LIST[i].takes as usize).contains(&take).then_some((i, take - 1))
}

/// Everything to load for a map, what matters first: one take of the interface, of steps and blows, and of what warns, then the
/// ambience, one take of all else, the loops, the further takes and the music. One take is enough for a name to sound.
/// `title` is the screen before the game.
pub fn files_for(map: &str) -> Vec<String> {
    let mut all: Vec<(u8, usize, String)> = LIST.iter().filter(|e| if map == "title" { e.bus == Bus::Interface || e.maps == "title" } else { e.needed(map) }).flat_map(|e| e.files().enumerate().map(move |(take, file)| {
        let stage = match e.bus {
            Bus::Interface => 0,
            Bus::Ambience => 4,
            Bus::Music => 9,
            Bus::Effects if e.takes == 0 => 6,
            Bus::Effects if e.common() => [1, 3, 7][take.min(2)],
            Bus::Effects => if take > 0 { 8 } else if e.rank >= 5 { 2 } else { 5 },
        };
        (stage, take, file)
    })).collect();
    all.sort_by_key(|f| (f.0, f.1));
    all.into_iter().map(|f| f.2).collect()
}

/// The sound of a foot on a ground of `art/ground`.
pub fn step(ground: &str) -> &'static str {
    match ground {
        "water" | "deep_water" | "algae_floor" | "silt" | "mud" => "step/water",
        "asphalt" | "asphalt_broken" | "concrete" | "concrete_wet" | "tiles_street" | "stone_paving" | "rock_ridge" | "epoxy_floor" | "epoxy_frost" => "step/asphalt",
        "gravel" | "rubbish" | "brine_crust" => "step/gravel",
        "steel_grate" | "raised_floor" | "cables_floor" => "step/metal",
        "planks" => "step/wood",
        "salt" | "salt_cracked" | "snow_ash" | "ash" | "ash_ember" | "soot" => "step/snow",
        "glass_ground" => "step/glass",
        "grass_dead" | "grass_dry" | "field_furrows" | "forest_floor" | "moss_black" => "step/grass",
        _ => "step/dirt",
    }
}

/// What a creature is doing when it is heard.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Beast { /** Now and then, while calm. */ Idle, /** It noticed someone. */ Notice, Step, /** Raises a blow. */ Windup, /** The blow lands or flies. */ Strike, Hurt, Die }

/// The voice of a creature by the id in `content`. Empty when it makes no sound of that kind.
pub fn beast(kind: &str, does: Beast) -> &'static str {
    use Beast::*;
    let person = |windup, strike| match does { Idle => "human/breath", Notice => "human/shout", Step => "step/dirt", Windup => windup, Strike => strike, Hurt => "human/hurt", Die => "human/die" };
    let machine = |idle, notice, step, windup, strike| match does { Idle => idle, Notice => notice, Step => step, Windup => windup, Strike => strike, Hurt => "machine/hurt", Die => "machine/die" };
    match kind {
        "stray" | "cinderhound" => match does { Notice => "dog/bark", Idle | Step => "step/paw", Windup => "dog/growl", Strike => "dog/bark", Hurt => "dog/hurt", Die => "dog/die" },
        "courier" => machine("machine/servo", "carrier/chime", "", "carrier/scan", "machine/stomp"),
        "collector" => person("metal/drag", "swing/heavy"),
        "lienman" => person("gun/prime", "gun/nail"),
        "van" => machine("carrier/chime", "van/horn", "", "van/rev", "van/door"),
        "compactor" => machine("machine/servo", "machine/alert", "", "machine/windup", "machine/claw"),
        "raker" | "picker" => machine("machine/servo", "machine/alert", "machine/leg", "machine/arm", "machine/claw"),
        "foreman" => machine("machine/servo", "machine/alert", "machine/stomp", "machine/windup", "machine/claw"),
        "wader" => match does { Idle => "wader_idle", Notice => "diver/breath", Step => "step/water", Windup => "chain/whirl", Strike => "diver/hook", Hurt => "human/hurt", Die => "human/die" },
        "lamprey" => match does { Idle | Step => "lamprey/crawl", Notice => "lamprey/notice", Windup => "lamprey/spin", Strike => "lamprey/bite", Hurt => "hit/metal", Die => "lamprey/die" },
        "attendant" => match does { Step => "step/asphalt", Hurt => "human/hurt", Die => "human/die", Idle => "attendant/mumble", Notice => "attendant/greet", Windup => "phone/ring", Strike => "attendant/script" },
        "pumpsix" => machine("machine/servo", "machine/alert", "machine/stomp", "machine/windup", "machine/stomp"),
        "tote" => match does { Idle => "machine/tote", Notice => "carrier/chime", Step => "", Windup => "machine/tote", Strike | Die => "machine/burst", Hurt => "hit/metal" },
        "shiftlead" => machine("machine/servo", "machine/alert", "machine/stomp", "machine/windup", "machine/claw"),
        "tracker" | "noon" => machine("mirror/turn", "machine/alert", "machine/stomp", "mirror/focus", "underwriter/strobe"),
        "bleached" => match does { Idle | Notice => "cattle/low", Step => "step/hoof", Windup => "cattle/snort", Strike => "hit/flesh", Hurt => "cattle_hurt", Die => "cattle/die" },
        "adjuster" => machine("machine/servo", "underwriter/click", "machine/stomp", "machine/charge", "underwriter/strobe"),
        "lossadjuster" => machine("machine/servo", "loss_notice", "step/heavy", "machine/charge", "underwriter/strobe"),
        "glassdeer" => match does { Idle => "glass/chime", Notice => "deer/bark", Windup => "deer/snort", Strike => "swing/heavy", Step => "step/hoof", Hurt => "glass/crack", Die => "deer/die" },
        "bloomed" => match does { Idle => "glass/breath", Notice => "glass/chime", Windup => "glass/stress", Step => "step/glass", Strike | Hurt => "glass/crack", Die => "glass/shatter" },
        "orchard" => match does { Idle => "glass/breath", Notice => "orchard_notice", Step => "", Windup => "glass/groan", Strike | Hurt => "glass/crack", Die => "glass/shatter" },
        "unlit" => match does { Step => "step/dirt", Strike => "swing/light", Hurt => "human/hurt", Die => "human/die", Idle => "unlit/whisper", Notice => "unlit_notice", Windup => "blade/draw" },
        "splice" => match does { Step => "", Die => "cable/die", Hurt => "hit/metal", Idle => "world/cable", Notice => "splice_notice", Windup => "cable/drag", Strike => "cable/lash" },
        _ => "",
    }
}

/// A thing on the map, for `stands`.
#[derive(Clone, Copy, Debug, Default)]
pub struct Stand<'a> {
    /// The `sound` in the registry.
    pub sound: &'a str,
    /// One of its lamps fails.
    pub fails: bool,
    /// One of its lamps burns.
    pub burns: bool,
    /// It throws embers or black smoke.
    pub smokes: bool,
    pub sparks: bool,
    /// Any number that stays with the place.
    pub seed: u32,
}

/// The loops a thing lets hear, for `Sound::around`. Empty names are silent.
pub fn stands(s: Stand) -> [&'static str; 2] {
    let main = match s.sound {
        "" if s.smokes => "heap",
        "" if s.burns => "fire",
        "" if s.fails && !s.sparks => "tube",
        "generator" | "generator_small" if s.fails => "generator_failing",
        "radio" => ["radio", "radio_song", "radio_count"][s.seed as usize % 3],
        name => find(&format!("loop/{name}")).map_or("", |i| &LIST[i].name[5..]),
    };
    [main, if s.sparks { "spark" } else if s.fails && !["tube", "strip_light", "generator_failing"].contains(&main) { "tube" } else { "" }]
}

/// The sound of a creature's foot on a ground: people and those that were people tread like anybody.
pub fn tread(kind: &str, ground: &str) -> &'static str { if matches!(kind, "collector" | "lienman" | "attendant" | "unlit") { step(ground) } else { beast(kind, Beast::Step) } }

/// The loop a creature carries with it, for `Sound::around`. Empty when it has none.
pub fn hum(kind: &str) -> &'static str {
    match kind { "courier" => "rotor", "van" => "van", "compactor" => "tracks", "pumpsix" => "pump", "noon" => "mirror", "tote" => "conveyor", _ => "" }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_are_whole() {
        assert!(LIST.len() > 200);
        assert_eq!(BY_NAME.len(), LIST.len(), "a name is there twice");
        for e in LIST.iter() { for f in e.files() { assert_eq!(file(&f).map(|(i, _)| LIST[i].name), Some(e.name), "{f}") } }
        assert_eq!(file("step/dirt_9"), None);
        for map in crate::scene::MAPS { assert!(files_for(map).len() > 100 && files_for(map).contains(&format!("amb/{map}_a"))) }
    }

    #[test]
    fn every_creature_has_a_voice() {
        use Beast::*;
        for kind in ["stray", "courier", "collector", "lienman", "van", "cinderhound", "compactor", "raker", "foreman", "wader", "lamprey", "attendant", "pumpsix", "tote", "picker", "shiftlead", "tracker", "bleached", "adjuster", "noon", "glassdeer", "bloomed", "orchard", "unlit", "splice", "lossadjuster"] {
            for does in [Idle, Notice, Step, Windup, Strike, Hurt, Die] {
                let name = beast(kind, does);
                assert!(crate::known(name) || (name.is_empty() && does == Step), "{kind} {does:?} asks for {name:?}");
            }
            let hum = hum(kind);
            assert!(hum.is_empty() || find(&format!("loop/{hum}")).is_some());
        }
        for ground in ["asphalt", "water", "steel_grate", "planks", "salt", "glass_ground", "gravel", "grass_dry", "dirt", "never heard of"] { assert!(find(step(ground)).is_some()) }
    }
}
