//! Things and skills: how they lie in a slot and what is said about them.

use crate::kit::*;
use crate::look::*;
use crate::state::*;
use egui::{Color32, Painter, Rect, Response, Sense, Stroke, Ui, Vec2, pos2, vec2};
use rules::Character;
use rules::content::{Act, Aim, Bonus, DamageKind, Given, ItemId, ItemKind, Quality, SkillId, Slot, Stat, WeaponKind, Who};
use rules::numbers::{self, slot_of, worth};
use rules::person::Stack;
use rules::wire::Place;

pub fn kind_name(k: ItemKind) -> &'static str {
    use ItemKind::*;
    match k { Material => "Raw material", Component => "Part", Commodity => "Goods", Consumable => "To use", Weapon => "Weapon", Offhand => "Off hand", Head => "Head", Body => "Body", Hands => "Hands", Feet => "Feet", Pack => "Pack", Device => "Device", Tool => "Tool", Key => "Yours to keep" }
}
pub fn weapon_name(k: WeaponKind) -> &'static str {
    use WeaponKind::*;
    match k { Baton => "Baton", Axe => "Axe", Sledge => "Sledge", Rifle => "Rifle", Pistol => "Pistol", Lance => "Lance", Injector => "Injector", Terminal => "Terminal", Blade => "Blade", Claw => "Claw" }
}
pub fn slot_name(s: Slot) -> &'static str {
    match s { Slot::Weapon => "Weapon", Slot::Offhand => "Off hand", Slot::Head => "Head", Slot::Body => "Body", Slot::Hands => "Hands", Slot::Feet => "Feet", Slot::Pack => "Pack", Slot::DeviceA | Slot::DeviceB => "Device", Slot::Tool => "Tool" }
}
/// Where a thing would go: an empty place for devices when there is one.
pub fn place_for(c: &Character, item: ItemId) -> Option<Slot> {
    let s = slot_of(item.get().kind)?;
    Some(if s == Slot::DeviceA && c.worn[s as usize].is_some() && c.worn[Slot::DeviceB as usize].is_none() { Slot::DeviceB } else { s })
}
/// Damage a second of the free strike.
pub fn force(s: &numbers::Sheet) -> f32 { (s.damage[0] + s.damage[1]) / 2.0 * s.speed * (1.0 + s.get(Stat::Damage)) * (1.0 + s.get(Stat::AttackSpeed)) * (1.0 + s.get(Stat::CritChance).min(1.0) * s.get(Stat::CritDamage)) }

fn gives(g: &[Given]) -> String {
    let one = |g: &Given| {
        let name = effect(g.effect).0.to_lowercase();
        let power = if g.power > 0.0 && g.power < 1.0 && !matches!(g.effect, rules::content::Effect::Regen) { format!(" {}%", (g.power * 100.0).round()) } else { String::new() };
        format!("{name}{power} for {}", if g.seconds >= 60.0 { format!("{} min", short(g.seconds / 60.0)) } else { format!("{} s", short(g.seconds)) })
    };
    g.iter().map(one).collect::<Vec<_>>().join(", ")
}
/// What a thing is good for, in one line of a shop.
pub fn serves(i: ItemId) -> String {
    use rules::content::Effect::{Fed, Regen};
    let i = i.get();
    let Some(u) = i.effect.as_ref().filter(|_| i.kind == ItemKind::Consumable) else {
        return match (i.kind, &i.weapon) { (ItemKind::Material | ItemKind::Component, _) => "Material for crafts".into(), (_, Some(w)) => weapon_name(w.kind).into(), (k, _) => kind_name(k).into() };
    };
    let mut all = vec![];
    if u.life > 0.0 { all.push(format!("{} life", short(u.life))) }
    if u.charge > 0.0 { all.push(format!("{} charge", short(u.charge))) }
    for g in &u.gives { match g.effect { Regen => all.push(format!("{} life in {} s", short(g.power * g.seconds), short(g.seconds))), Fed => {}, _ => all.push(gives(std::slice::from_ref(g))) } }
    if !u.ends.is_empty() { all.push(format!("ends {}", u.ends.iter().map(|e| effect(*e).0.to_lowercase()).collect::<Vec<_>>().join(", "))) }
    if all.is_empty() { kind_name(i.kind).into() } else { sentence(&all.join(", ")) }
}
/// What a thing does for whoever uses or wears it, line by line.
pub fn does(i: ItemId, me: &Character) -> Vec<(String, Color32)> {
    let k = i.get();
    let mut out = vec![];
    if let Some(w) = &k.weapon {
        out.push((format!("{}, {}\u{2013}{} {}", weapon_name(w.kind), w.damage[0].round(), w.damage[1].round(), harm_name(w.harm)), harm(w.harm)));
        out.push((format!("{} blows a second, reach {} m", short(w.speed), short(w.reach)), DIM));
    } else { out.push((serves(i), INK)) }
    out.extend(k.bonus.iter().map(|Bonus(s, v)| (format!("{} {}", amount(*s, *v, false), stat(*s).0), INK)));
    if slot_of(k.kind).is_some() {
        if !econ::bag::suits(me.class, i) { out.push((format!("No use to {}", one(&me.class.get().name)), RED)) }
        else if k.level > 1 { out.push((format!("To wear, level {}", k.level), if me.level < k.level { RED } else { DIM })) }
    }
    out
}
fn sentence(s: &str) -> String { let mut c = s.chars(); c.next().map_or(String::new(), |f| f.to_uppercase().collect::<String>() + c.as_str()) }

impl Kit<'_> {
    /// Everything about a thing. `lines` go to the end: a price, what a click does.
    pub fn thing_tip(&mut self, t: &Stack, beside: Rect, lines: &[(String, Color32)]) {
        let i = t.item.get();
        let c = quality(t.quality);
        let mut tip = Tip::new().at(beside).head(t.name(), c, if t.count > 1 { format!("×{}", t.count) } else { String::new() });
        tip.edge = (t.quality > Quality::Plain).then_some(c);
        let mut what = i.weapon.as_ref().map_or(kind_name(i.kind).to_string(), |w| format!("{}{}", weapon_name(w.kind), if w.two_hands { ", two hands" } else { "" }));
        if slot_of(i.kind).is_some() && t.quality != Quality::Plain { what = format!("{} · {what}", quality_name(t.quality)) }
        tip = tip.text(what, SMALL, DIM);
        let gear = slot_of(i.kind).is_some();
        let times = if gear { worth(t.quality).0 * if t.wear >= 100 { 0.5 } else { 1.0 } } else { 1.0 };
        if let Some(w) = &i.weapon {
            let d = w.damage.map(|d| (d * times).round());
            tip = tip.gap(6.0).text(format!("{}\u{2013}{} {}", d[0], d[1], harm_name(w.harm)), Type(Face::Figures, 24.0), harm(w.harm)).text(format!("{} blows a second, reach {} m", short(w.speed), short(w.reach)), SMALL, DIM);
        }
        if !i.bonus.is_empty() || !t.extra.is_empty() { tip = tip.gap(6.0) }
        for Bonus(s, v) in &i.bonus { tip = tip.text(format!("{} {}", amount(*s, v * times, false), stat(*s).0), SMALL_STRONG, INK) }
        for Bonus(s, v) in &t.extra { tip = tip.text(format!("{} {}", amount(*s, *v, false), stat(*s).0), SMALL_STRONG, TEAL) }
        if let Some(u) = &i.effect {
            tip = tip.gap(6.0);
            if u.life > 0.0 { tip = tip.text(format!("Life +{}", short(u.life)), SMALL_STRONG, INK) }
            if u.charge > 0.0 { tip = tip.text(format!("Charge +{}", short(u.charge)), SMALL_STRONG, TEAL) }
            if !u.gives.is_empty() { tip = tip.text(sentence(&gives(&u.gives)), SMALL_STRONG, INK) }
            if !u.ends.is_empty() { tip = tip.text(format!("Ends: {}", u.ends.iter().map(|e| effect(*e).0.to_lowercase()).collect::<Vec<_>>().join(", ")), SMALL_STRONG, INK) }
            if u.rest > 0.0 { tip = tip.text(format!("Again after {}", seconds(u.rest)), SMALL, DIM) }
        }
        tip = tip.gap(5.0).text(i.note.clone(), NOTE, DIM);
        let me = self.view.me.as_deref();
        if gear && i.level > 1 || !i.classes.is_empty() || i.bound { tip = tip.gap(4.0) }
        if gear && i.level > 1 { tip = tip.text(format!("Level {}", i.level), SMALL, if me.is_some_and(|m| m.level < i.level) { RED } else { DIM }) }
        if gear && me.is_some_and(|m| !econ::bag::suits(m.class, t.item)) { tip = tip.text(format!("No use to {}", one(me.map_or("", |m| &m.class.get().name))), SMALL, RED) }
        if let Some(m) = &t.maker { tip = tip.text(format!("Made by {m}"), SMALL, AMBER) }
        if i.bound { tip = tip.text("Cannot be sold or dropped", SMALL, DIM) }
        tip = tip.rule();
        if gear { tip = tip.pair("Wear", if t.wear >= 100 { "worn out: half as good".into() } else { format!("{}%", t.wear) }, if t.wear >= 80 { RED } else if t.wear >= 50 { AMBER } else { INK }) }
        tip = tip.pair("Weight", format!("{} kg{}", short(i.weight * f32::from(t.count)), if t.count > 1 { format!(" ({} each)", short(i.weight)) } else { String::new() }), INK);
        if i.value > 0 && !i.bound { tip = tip.pair("Usual price", format!("{}{}", thousands(econ::make::value(t).round() as u32), if t.count > 1 { " each" } else { "" }), INK) }
        let mut worn = None;
        if let Some((me, slot)) = me.and_then(|m| Some((m, place_for(m, t.item)?))) {
            let on = me.worn[slot as usize].as_ref();
            if on != Some(t) && econ::bag::suits(me.class, t.item) {
                let mut with = me.clone();
                with.worn[slot as usize] = Some(Stack { count: 1, ..t.clone() });
                let (a, b) = (numbers::sheet(me), numbers::sheet(&with));
                let mut lines = vec![];
                let d = force(&b) - force(&a);
                if d.abs() >= 0.05 { lines.push((format!("{}{} damage a second", if d < 0.0 { "\u{2212}" } else { "+" }, short(d.abs())), d > 0.0)) }
                for s in Stat::ALL { let d = b.get(*s) - a.get(*s); if d.abs() > 0.004 { lines.push((format!("{} {}", amount(*s, d, false), stat(*s).0.to_lowercase()), d > 0.0)) } }
                if !lines.is_empty() { tip = tip.rule().text(if on.is_some() { "In place of what you wear" } else { "If you wear it" }, SMALL, DIM) }
                for (s, good) in lines.into_iter().take(9) { tip = tip.text(s, SMALL_STRONG, if good { GREEN } else { RED }) }
                worn = on.cloned();
            }
        }
        if !lines.is_empty() { tip = tip.rule() }
        for (s, c) in lines { tip = tip.text(s.clone(), SMALL, *c) }
        self.tip(tip);
        if let Some(w) = worn {
            let i = w.item.get();
            let mut tip = Tip::new().text("Worn now", SMALL, DIM).head(w.name(), quality(w.quality), "");
            tip.wide = 230.0;
            let times = worth(w.quality).0 * if w.wear >= 100 { 0.5 } else { 1.0 };
            if let Some(k) = &i.weapon { let d = k.damage.map(|d| (d * times).round()); tip = tip.text(format!("{}\u{2013}{} {}", d[0], d[1], harm_name(k.harm)), FIGURE, harm(k.harm)).text(format!("{} blows a second", short(k.speed)), SMALL, DIM) }
            for Bonus(s, v) in &i.bonus { tip = tip.text(format!("{} {}", amount(*s, v * times, false), stat(*s).0), SMALL, INK) }
            for Bonus(s, v) in &w.extra { tip = tip.text(format!("{} {}", amount(*s, *v, false), stat(*s).0), SMALL, TEAL) }
            self.tip(tip);
        }
    }

    /// The picture of a thing alone.
    pub fn thing_icon(&mut self, p: &Painter, item: ItemId, r: Rect, tint: Color32) {
        let i = item.get();
        if self.art.icon(p, &i.icon, r, tint) || self.art.coming(&i.icon) { return }
        // Two letters on a scrap of tape where there is no picture.
        let hue = match i.kind { ItemKind::Weapon | ItemKind::Tool => Color32::from_rgb(98, 88, 74), ItemKind::Consumable => Color32::from_rgb(110, 58, 46), ItemKind::Material => Color32::from_rgb(78, 84, 68), ItemKind::Component | ItemKind::Commodity => Color32::from_rgb(62, 84, 92), _ => Color32::from_rgb(82, 78, 86) };
        let a = f32::from(tint.a()) / 255.0;
        p.rect_filled(r.shrink(r.width() * 0.12), 3, fade(hue, a));
        let s: String = i.name.split_whitespace().take(2).filter_map(|w| w.chars().next()).collect();
        self.text(p, r.center(), C, s.to_uppercase(), Type(Face::Label, r.height() * 0.42), fade(INK, a));
    }

    /// A slot and what lies in it. Everything that a click means is up to the caller.
    pub fn slot(&mut self, ui: &Ui, salt: impl std::hash::Hash + std::fmt::Debug, r: Rect, thing: Option<&Stack>, empty: &str) -> Response {
        self.name(ui, &salt, r);
        let a = ui.interact(r, ui.scope_id().with(salt), Sense::click_and_drag());
        let p = ui.painter().clone();
        let over = self.over_with(ui, r);
        self.nine(&p, if (a.hovered() && self.mem.carry.is_none()) || over { "slot_hover" } else { "slot" }, r);
        match thing {
            Some(t) => {
                if self.mem.carry.is_none() { self.lively(&a); if a.hovered() { self.cursor = Cursor::Hand } }
                let i = t.item.get();
                let unfit = self.view.me.as_ref().is_some_and(|m| slot_of(i.kind).is_some() && (m.level < i.level || !econ::bag::suits(m.class, t.item)));
                if t.quality > Quality::Plain { p.rect_filled(r.shrink(5.0), 2, fade(quality(t.quality), 0.12)); }
                if unfit { p.rect_filled(r.shrink(5.0), 2, Color32::from_rgba_unmultiplied(120, 24, 16, 90)); }
                self.thing_icon(&p, t.item, r.shrink(r.width() * 0.1), if a.dragged() { Color32::from_white_alpha(60) } else { Color32::WHITE });
                if t.quality != Quality::Plain { self.art.nine(&p, quality_frame(t.quality), r, if a.hovered() { Color32::WHITE } else { Color32::from_white_alpha(225) }) }
                if t.count > 1 { self.text(&p, r.right_bottom() - vec2(6.0, 4.0), egui::Align2::RIGHT_BOTTOM, t.count.to_string(), SMALL_FIGURE, INK); }
                if t.wear >= 50 { self.gauge(&p, Rect::from_min_max(pos2(r.left() + 7.0, r.bottom() - 9.0), pos2(r.right() - 7.0, r.bottom() - 6.0)), 1.0 - f32::from(t.wear) / 100.0, if t.wear >= 80 { RED } else { AMBER }) }
            }
            None if !empty.is_empty() => { self.fit(&p, r.shrink(5.0), C, empty, TINY, fade(FAINT, 0.75)); }
            None => {}
        }
        a
    }

    /// What hangs from the pointer. Dropped over nothing, a thing falls to the ground.
    pub fn show_carry(&mut self) -> Option<Carry> {
        let carry = self.mem.carry.clone()?;
        let at = self.ctx.pointer_latest_pos()?;
        let p = self.above("carry");
        let r = Rect::from_center_size(at, Vec2::splat(54.0));
        self.shade(&p, r.shrink(8.0));
        match &carry {
            Carry::Thing { stack, count, .. } => { self.thing_icon(&p, stack.item, r, Color32::WHITE); if *count > 1 { self.text(&p, r.right_bottom() - vec2(4.0, 2.0), egui::Align2::RIGHT_BOTTOM, count.to_string(), SMALL_FIGURE, INK); } }
            Carry::Skill { skill, .. } => self.skill_icon(&p, *skill, r, Color32::WHITE),
        }
        self.cursor = Cursor::Grab;
        if self.ctx.input(|i| i.pointer.any_down()) { None } else { self.mem.carry.take() }
    }

    // Skills.

    pub fn skill_icon(&mut self, p: &Painter, skill: SkillId, r: Rect, tint: Color32) {
        let s = skill.get();
        if self.art.icon(p, &s.icon, r, tint) || self.art.coming(&s.icon) { return }
        let hue = s.class.map_or(Color32::from_rgb(90, 90, 84), |c| hex(&c.get().accent));
        let a = f32::from(tint.a()) / 255.0;
        p.rect_filled(r, 3, fade(mix(hue, DARK, 0.72), a));
        p.rect_stroke(r.shrink(1.0), 3, Stroke::new(1.0, fade(hue, 0.5 * a)), egui::StrokeKind::Inside);
        let letters: String = s.name.split_whitespace().take(2).filter_map(|w| w.chars().next()).collect();
        self.text(p, r.center(), C, letters.to_uppercase(), Type(Face::Label, r.height() * 0.46), fade(mix(hue, INK, 0.45), a));
    }

    /// What a skill does, in words. Alone it is about oneself.
    pub fn skill_note(&self, skill: SkillId) -> String {
        let s = skill.get();
        match s.id.as_str() {
            "medic_bottle" if self.view.alone.is_some() => "Breaks a bottle. It mends you and makes everyone else in it sick.",
            "medic_call" if self.view.alone.is_some() => "A needle, for yourself. A fifth of a life, at once.",
            "medic_rush" if self.view.alone.is_some() => "You move and hit faster. You will feel it tomorrow.",
            "medic_line" if self.view.alone.is_some() => "Pushes everything out and draws a ring. Inside it you take less damage for seven seconds.",
            "medic_raise" if self.view.alone.is_some() => "A third of a life at once, and a shield for a moment.",
            "warden_hold" if self.view.alone.is_some() => "You take less damage. Everything near goes for you.",
            _ => &s.note,
        }.into()
    }
    pub fn skill_tip(&mut self, skill: SkillId, beside: Rect, why_not: Option<String>) {
        let s = skill.get();
        let me = self.view.me.as_deref();
        let strike = me.is_some_and(|m| m.class.get().strike == skill) || s.class.is_none();
        let rank = if strike { 1 } else { me.map_or(0, |m| m.rank(skill)) };
        let passive = s.acts.is_empty();
        let mut tip = Tip::new().at(beside).head(s.name.clone(), INK, if strike { "known".into() } else { format!("{rank} of {}", s.ranks) });
        tip.wide = 330.0;
        tip.edge = s.class.map(|c| hex(&c.get().accent));
        let (now, next) = (rank.max(1), if rank == 0 || rank >= s.ranks { None } else { Some(rank + 1) });
        let turn = |f: &dyn Fn(u8) -> String| { let a = f(now); match next.map(f) { Some(b) if b != a => format!("{a} → {b}"), _ => a } };
        if passive { tip = tip.text("Always on", SMALL, DIM) } else {
            let mut line = vec![];
            if s.cost[0] > 0.0 { line.push(turn(&|r| short(s.cost[0] + s.cost[1] * f32::from(r - 1)))  + " charge") }
            if s.rest > 0.0 { line.push(format!("every {} s", short(s.rest))) }
            match s.aim { Aim::Own => line.push("around you".into()), _ if s.range > 0.0 => line.push(format!("up to {} m", short(s.range))), _ => {} }
            if !line.is_empty() { tip = tip.text(sentence(&line.join(", ")), SMALL, TEAL) }
        }
        tip = tip.gap(4.0).text(self.skill_note(skill), BODY, INK).gap(4.0);
        let share = |p: f32, m: f32| turn(&|r| format!("{}%", ((p + m * f32::from(r - 1)) * 100.0).round()));
        let kind = |h: &Option<DamageKind>| h.map_or(String::new(), |h| format!(" {}", harm_name(h)));
        for act in s.acts.iter().take(5) {
            let mut lines = vec![];
            describe(act, &share, &kind, &mut lines);
            for (n, l) in lines.into_iter().enumerate() { tip = tip.text(sentence(&l), SMALL, if n == 0 { INK } else { DIM }) }
        }
        for Bonus(st, v) in &s.always { tip = tip.text(format!("{} {}", turn(&|r| amount(*st, v * f32::from(r), false)), stat(*st).0), SMALL_STRONG, TEAL) }
        if s.windup >= 0.4 { tip = tip.text(format!("Takes {} s to land", short(s.windup)), SMALL, DIM) }
        if let Some(w) = why_not { tip = tip.rule().text(w, SMALL, AMBER) }
        self.tip(tip);
    }
}

fn describe(act: &Act, share: &dyn Fn(f32, f32) -> String, kind: &dyn Fn(&Option<DamageKind>) -> String, out: &mut Vec<String>) {
    let also = |g: &[Given]| if !g.is_empty() { Some(gives(g)) } else { None };
    match act {
        Act::Strike { reach, power, more, harm, gives, .. } => { out.push(format!("{}{} damage in front of you, {} m", share(*power, *more), kind(harm), short(*reach))); out.extend(also(gives)) }
        Act::Shoot { power, more, harm, count, burst, gives, pierce, .. } => {
            let many = if *count > 1 { format!("{count} shots, each {}", share(*power, *more)) } else { share(*power, *more) };
            out.push(format!("{many}{} damage{}{}", kind(harm), if *burst > 0.0 { format!(" within {} m", short(*burst)) } else { String::new() }, if *pierce > 0 { ", goes through" } else { "" }));
            out.extend(also(gives));
        }
        Act::Blast { radius, delay, power, more, harm, gives, .. } => { if *power > 0.0 { out.push(format!("{}{} damage within {} m{}", share(*power, *more), kind(harm), short(*radius), if *delay > 0.0 { format!(", after {} s", short(*delay)) } else { String::new() })) } out.extend(also(gives).map(|g| if *power > 0.0 { g } else { format!("{g}, within {} m", short(*radius)) })) }
        Act::Field { radius, seconds, every, power, more, harm, heals, gives, .. } => {
            if *power > 0.0 { out.push(format!("{}{} damage every {} s within {} m, for {} s", share(*power, *more), kind(harm), short(*every), short(*radius), short(*seconds))) }
            if *heals > 0.0 { out.push(format!("Heals {} of life every {} s within {} m, for {} s", share(*heals, if *power > 0.0 { 0.0 } else { *more }), short(*every), short(*radius), short(*seconds))) }
            out.extend(also(gives));
        }
        Act::Dash { distance, power, more, gives, .. } => { out.push(if *power > 0.0 { format!("Moves {} m, {} damage on the way", short(distance.abs()), share(*power, *more)) } else { format!("Moves {} m{}", short(distance.abs()), if *distance < 0.0 { " back" } else { "" }) }); out.extend(also(gives)) }
        Act::Heal { amount, more, radius, .. } if *amount >= 0.0 => out.push(format!("Heals {} of life{}", share(*amount, *more), if *radius > 0.0 { format!(" within {} m", short(*radius)) } else { String::new() })),
        Act::Heal { amount, more, .. } => out.push(format!("Costs {} of your life", share(-amount, -more))),
        Act::Give { gives: g, radius, who, .. } => { let near = if *radius > 0.0 { format!(", within {} m", short(*radius)) } else { String::new() }; out.push(format!("{}{near}{}", gives(g), match who { Who::Me => ", yourself", Who::Foes => "", Who::Friends => ", for your side" })) }
        Act::Push { distance, radius } => out.push(format!("{} everyone within {} m by {} m", if *distance < 0.0 { "Pulls" } else { "Pushes" }, short(*radius), short(distance.abs()))),
        Act::Chain { jumps, power, more, harm, gives, .. } => { out.push(format!("{} {} damage, jumps {jumps} times", share(*power, *more), harm_name(*harm))); out.extend(also(gives)) }
        Act::Beam { length, seconds, power, more, harm, .. } => out.push(format!("{} {} damage a second along {} m, for {} s", share(*power, *more), harm_name(*harm), short(*length), short(*seconds))),
        Act::Summon { monster, count, seconds } => out.push(format!("Calls {}{} for {} s", if *count > 1 { format!("{count} × ") } else { String::new() }, monster.get().name, short(*seconds))),
        Act::Trap { trigger, seconds, acts, .. } => { out.push(format!("Lies in wait for {} s, springs within {} m", short(*seconds), short(*trigger))); for a in acts { describe(a, share, kind, out) } }
        Act::Hack { seconds, more } => out.push(format!("A machine fights for you for {} s{}", short(*seconds), if *more > 0.0 { format!(", {} s more with each rank", short(*more)) } else { String::new() })),
        Act::Raise { radius, life } => out.push(format!("Gets the fallen up within {} m, with {}% of their life", short(*radius), (life * 100.0).round())),
    }
}

/// A place in the bag, by its number.
pub fn bag(i: usize) -> Place { Place::Bag(i as u8) }
