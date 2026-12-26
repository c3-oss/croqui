//! The clock, 04:10, trade that goes on by itself, and what people of the holds mutter.

use crate::zone::What;
use crate::{Key, World, voices};
use econ::market::STAYS;
use econ::tale;
use rules::map::within;
use rules::numbers::{DAY, ELEVEN};
use rules::wire::{Channel, Down, News, Tone};
use rules::{STEP, TICKS, dist};

/// Hour at which the game begins, and that of the silence, in seconds since midnight.
const MORNING: f64 = 6.0 * 3600.0;
const TEN_PAST_FOUR: f64 = 4.0 * 3600.0 + 600.0;
/// The radios are silent around it, in seconds since midnight.
const HUSH: std::ops::Range<f32> = 4.0 * 3600.0 + 540.0..4.0 * 3600.0 + 1320.0;

/// Hours after which the road has evened out every price.
const SETTLED: f32 = 48.0;

impl World {
    /// Seconds since midnight.
    pub fn hour(&self) -> f32 { ((MORNING + self.clock / f64::from(DAY) * 86400.0) % 86400.0) as f32 }
    /// The hour in words.
    pub fn hour_words(&self) -> String { let m = (self.hour() / 60.0) as u32; format!("{:02}:{:02}", m / 60 % 24, m % 60) }

    pub fn pass_time(&mut self) {
        let before = f64::from(self.hour());
        self.clock += f64::from(STEP);
        let hour = f64::from(self.hour());
        if before < TEN_PAST_FOUR && hour >= TEN_PAST_FOUR { self.eleven() }
        if self.silence > 0.0 {
            self.silence -= STEP;
            if self.tick % TICKS == 0 { self.listen() }
        }
        if self.tick % TICKS == 0 { self.mind_crews(); self.mutter(); self.broadcast() }
        if self.tick % (60 * TICKS) == 0 {
            let (seconds, online) = (self.hour(), self.people.len() as u32);
            for k in self.people.keys() { self.out.push((*k, Down::Clock { seconds, online })) }
        }
        if self.tick % (10 * TICKS) == 0 { for e in self.exchanges.values_mut() { e.advance(10.0 / 3600.0); } }
        if self.tick % (60 * TICKS) == 0 { self.tend_stalls() }
    }

    /// What stayed too long goes back, and the town buys.
    fn tend_stalls(&mut self) {
        let gone: Vec<_> = self.stalls.values_mut().flat_map(|s| s.expire(self.now)).collect();
        for e in gone { if let Some(k) = self.find(&e.who) { self.note(k, format!("{} × {} came back from the stalls.", e.count, e.item.get().name), Tone::Trade) } }
        let mut sales = vec![];
        for (m, s) in &mut self.stalls {
            let Some(z) = self.at.get(m) else { continue };
            let people: Vec<_> = self.zones[*z].map.npcs.iter().map(|n| n.0).collect();
            sales.extend(self.town.visit(s, &people, self.now));
        }
        for s in sales { self.sold(&s) }
    }

    /// Trade goes on while nobody runs the world: `from` and `to` are in Unix seconds. Everything else stands still.
    pub fn away(&mut self, from: u64, to: u64) {
        if from >= to { self.now = to; return }
        for e in self.exchanges.values_mut() { e.advance((to.saturating_sub(from) as f32 / 3600.0).min(SETTLED)); }
        self.now = from;
        // Nothing is left at the stalls after `STAYS`. Until then the days count, because the town buys so much on each.
        while self.now < to { self.now = if self.now < from.saturating_add(STAYS) { self.now.saturating_add(1800).min(to) } else { to }; self.tend_stalls() }
    }

    /// Every speaker clicks on.
    pub fn eleven(&mut self) {
        self.silence = ELEVEN;
        for z in &mut self.zones { z.quiet(ELEVEN) }
        for k in self.people.keys().copied().collect::<Vec<_>>() {
            let voice = voices::hour(&self.people[&k].c);
            self.hear(k, voice.clone().unwrap_or_else(|| "04:10. Every speaker clicks on. Silence.".into()));
            self.out.push((k, Down::Eleven { voice }));
        }
        self.listen();
    }

    /// Those who stand where one listens hear it.
    fn listen(&mut self) {
        let mut heard: Vec<(Key, rules::content::MapId, String)> = vec![];
        for (k, p) in &self.people { let m = &self.zones[p.zone].map; for q in m.places.iter().filter(|q| within(&q.area, p.c.at[0], p.c.at[1])) { heard.push((*k, m.id, q.name.clone())) } }
        for (k, map, place) in heard { self.happen(k, tale::Event::Listen(map, &place)) }
    }

    /// Now and then somebody of a hold says something to nobody.
    fn mutter(&mut self) {
        for z in self.zones.iter_mut().filter(|z| !z.sleeps()) {
            let spoken: Vec<_> = z.things.iter().filter_map(|t| match t.what { What::Npc { npc, .. } if !npc.get().barks.is_empty() => Some((t.id, t.x, t.y, npc)), _ => None }).collect();
            for (who, x, y, npc) in spoken {
                if z.dice.roll() > 0.022 || !z.bodies.iter().any(|b| b.person() && dist(b.x, b.y, x, y) < 12.0) { continue }
                let text = z.dice.pick(&npc.get().barks).clone();
                z.say(x, y, News::Line { who, text });
            }
        }
    }

    /// Now and then a radio says something to whoever stands near it.
    fn broadcast(&mut self) {
        if self.silence > 0.0 || HUSH.contains(&self.hour()) { return }
        let tick = self.tick;
        for (k, p) in &mut self.people {
            let z = &self.zones[p.zone];
            if tick < p.tuned || z.radios.is_empty() { continue }
            let Some(b) = z.find(p.eid).map(|a| &z.bodies[a]) else { continue };
            if !z.radios.iter().any(|r| dist(r[0], r[1], b.x, b.y) < 8.0) || self.dice.roll() > 0.2 { continue }
            let Some((text, band)) = voices::air(&p.c, p.aired, &mut self.dice) else { continue };
            let who = band.map_or_else(|| "Radio".to_string(), |b| format!("Radio {b}"));
            (p.tuned, p.aired) = (tick + (180.0 + self.dice.roll() * 60.0) as u32 * TICKS, Some(text));
            self.out.push((*k, Down::Said { on: Channel::Near, who: who.clone(), from: None, text: text.into() }));
            p.heard.push_back(format!("{who}: {text}"));
        }
    }

    /// Moves the clock, for tests and for whoever runs the server.
    pub fn set_hour(&mut self, seconds: f32) { let day = (self.clock / f64::from(DAY)).floor(); self.clock = (day + 1.0) * f64::from(DAY) + (f64::from(seconds) - MORNING).rem_euclid(86400.0) / 86400.0 * f64::from(DAY) }
}

#[cfg(test)]
mod tests {
    use crate::{Hand, Saved, World};
    use rules::content::{ClassId, ItemId, MapId};
    use rules::person::Stack;
    use rules::wire::{Down, Place};
    use rules::{Character, Map};

    #[test]
    fn somebody_from_the_town_buys_and_the_seller_hears_of_it() {
        let map = Map::read(&std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../maps/out/halfway.json")).unwrap()).unwrap();
        let hold = MapId::of("halfway");
        let item = ItemId::of("pocket_radio");
        let ines = || Character::new("Ines".into(), ClassId::all().next().unwrap(), 0, hold, map.start);
        let mut now = 86_400;
        let mut w = World::new(vec![map.clone()], None, 7, now);
        let key = w.enter(ines(), Hand::Person);
        w.account(key, 3);
        let lay = |w: &mut World, now: u64| {
            let mut c = ines();
            c.bag[0] = Some(Stack { maker: Some("Ines".into()), ..Stack::new(item, 1) });
            w.stalls.entry(hold).or_default().offer_of(Some(3), &mut c, Place::Bag(0), 1, item.get().value, now).unwrap();
        };
        lay(&mut w, now);
        let notes = |w: &mut World| -> Vec<String> { w.take().into_iter().filter_map(|o| if let Down::Note { text, .. } = o.1 { Some(text) } else { None }).collect() };
        notes(&mut w);
        now += 3600;
        for _ in 0..60 * rules::TICKS { w.step(now) }
        let heard = notes(&mut w);
        assert!(heard.iter().any(|n| n.contains(" bought 1 × Pocket radio from you for ")), "{heard:?}");
        // The next one of the kind stays for tomorrow, also after a restart, and what the first one brought is told at the door.
        lay(&mut w, now);
        let saved: Saved = serde_json::from_str(&serde_json::to_string(&w.save()).unwrap()).unwrap();
        now += 7200;
        let mut w = World::new(vec![map.clone()], Some(saved), 7, now);
        w.enter(ines(), Hand::Person);
        for _ in 0..60 * rules::TICKS { w.step(now) }
        let heard = notes(&mut w);
        assert!(heard.iter().any(|n| n.ends_with(" for you at the stalls of Halfway.")) && !heard.iter().any(|n| n.contains("bought")), "{heard:?}");
        now += 86_400;
        for _ in 0..60 * rules::TICKS { w.step(now) }
        assert!(notes(&mut w).iter().any(|n| n.contains("bought 1 × Pocket radio")));
    }
}
