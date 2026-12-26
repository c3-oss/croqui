//! What people say, and what one has promised them.

use crate::{Res, attempt, bag, earn, grow, is_hand, make, no, pay};
use rules::Character;
use rules::content::{Answer, Deed, Desk, Goal, ItemId, MapId, MonsterId, NodeId, NpcId, Page, QuestId, TradeId, When};
use rules::person::{Progress, Stack};

/// Something that a promise may wait for. `Reach`, `Listen` and `Touch` may be told again and again.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Event<'a> {
    Slay(MonsterId), Make(ItemId, u16), Gather(NodeId),
    /// Walked into a named place, or into the map itself when the name is empty.
    Reach(MapId, &'a str),
    /// Units sold, to anyone.
    Sell(u16),
    /// Stands in a named place while it is 04:10.
    Listen(MapId, &'a str),
    Touch(MapId, &'a str),
    /// Units given to the Intake.
    Supply(u16),
}

/// What happened to a character, already done unless it says otherwise. For the log and for whoever runs the world.
#[derive(Clone, Debug, PartialEq)]
pub enum Turn {
    Started(QuestId),
    /// The step that waits now.
    Step(QuestId, u8),
    Ended(QuestId),
    Xp(u32), Level(u8),
    TradeXp { trade: TradeId, amount: u32, level: Option<u8> },
    Got(Stack), Took(ItemId, u16),
    /// Below zero is paid.
    Cells(i64),
    /// Found no room anywhere. To do: lay it at their feet.
    Left(Stack),
    Flag(String, i32),
    /// Life and charge are full in the character. To do: end what ails them.
    Healed,
    /// To do.
    Open(Desk),
    /// To do.
    Go(MapId),
}

pub fn flag(c: &Character, name: &str) -> i32 { c.flags.get(name).copied().unwrap_or(0) }

pub fn holds(c: &Character, w: &When, now: u64) -> bool {
    match w {
        When::Level(l) => c.level >= *l,
        When::New(q) => can_start(c, *q, now),
        When::At(q, n) => matches!(c.quests.get(q), Some(Progress::On { step, .. }) if step == n),
        When::Done(q) => matches!(c.quests.get(q), Some(Progress::Done { .. })),
        When::Has(i, n) => c.holds(*i) >= u32::from(*n),
        When::Cells(n) => c.cells >= *n,
        When::Flag(f, n) => flag(c, f) == *n,
        When::NoFlag(f) => flag(c, f) == 0,
        When::Class(k) => c.class == *k,
        When::Hand(b) => c.class.get().hand == *b,
        When::Trade(t, l) => make::level(c, *t) >= *l,
        When::Not(w) => !holds(c, w, now),
    }
}
fn all(c: &Character, when: &[When], now: u64) -> bool { when.iter().all(|w| holds(c, w, now)) }

// Promises.

/// Whether a quest is for someone like this at all. Hands take jobs and nothing of the story.
pub fn is_for(c: &Character, q: QuestId) -> bool { q.get().act == "work" || !is_hand(c) }

/// Whether a quest is new, or can be done again by now.
pub fn can_start(c: &Character, q: QuestId, now: u64) -> bool {
    is_for(c, q) && match c.quests.get(&q) { None => true, Some(Progress::On { .. }) => false, Some(Progress::Done { .. }) => q.get().again > 0.0 && rests(c, q, now) == 0 }
}

/// Seconds until a quest can be done again.
pub fn rests(c: &Character, q: QuestId, now: u64) -> u64 {
    match c.quests.get(&q) { Some(Progress::Done { at }) => (at + (f64::from(q.get().again) * 3600.0) as u64).saturating_sub(now), _ => 0 }
}

/// Jobs outside the story that can be taken now, for a board. Those far above the level stay off it.
pub fn work(c: &Character, now: u64) -> Vec<QuestId> { QuestId::all().filter(|q| q.get().act == "work" && q.get().level <= c.level + 3 && can_start(c, *q, now)).collect() }

/// The goal of the step that waits, with how much of it is done and how much it takes. Things to hold are counted in the bag.
pub fn progress(c: &Character, q: QuestId) -> Option<(&'static Goal, u16, u16)> {
    let Some(Progress::On { step, count }) = c.quests.get(&q) else { return None };
    let goal = &q.get().steps.get(*step as usize)?.goal;
    let of = match goal { Goal::Slay(_, n) | Goal::Hold(_, n) | Goal::Make(_, n) | Goal::Gather(_, n) | Goal::Sell(n) | Goal::Supply(n) => *n, _ => 1 }.max(1);
    let done = if let Goal::Hold(i, _) = goal { c.holds(*i).min(u32::from(of)) as u16 } else { (*count).min(of) };
    Some((goal, done, of))
}
/// How many of a good the open quests want to be held, until they are handed over.
pub fn wants(c: &Character, item: ItemId) -> u32 {
    running(c).flat_map(|(q, step)| q.get().steps.iter().take(usize::from(step) + 1)).map(|s| if let Goal::Hold(i, n) = s.goal && i == item { u32::from(n) } else { 0 }).sum()
}
/// Whether a step that waits still lacks some of a good in the bag.
pub fn asks_for(c: &Character, item: ItemId) -> bool { running(c).any(|(q, _)| matches!(progress(c, q), Some((Goal::Hold(i, _), done, of)) if *i == item && done < of)) }
/// Whether a step of the story that waits lacks some of a good, with the locker counted in. Never for a hand.
pub fn seeks(c: &Character, item: ItemId) -> bool {
    let has = || c.holds(item) + c.stash.iter().flatten().filter(|s| s.item == item).map(|s| u32::from(s.count)).sum::<u32>();
    !is_hand(c) && running(c).any(|(q, step)| q.get().act != "work" && matches!(q.get().steps.get(usize::from(step)).map(|s| &s.goal), Some(Goal::Hold(i, n)) if *i == item && has() < u32::from(*n)))
}
fn running(c: &Character) -> impl Iterator<Item = (QuestId, u8)> { c.quests.iter().filter_map(|(q, p)| if let Progress::On { step, .. } = p { Some((*q, *step)) } else { None }) }

pub fn start(c: &mut Character, q: QuestId, now: u64) -> Res<Vec<Turn>> {
    if matches!(c.quests.get(&q), Some(Progress::On { .. })) { return no("You already said you would.") }
    if !is_for(c, q) { return no("That is for a person to promise.") }
    if !can_start(c, q, now) { return no(if q.get().again > 0.0 { "There is nothing to do there yet. Come back later." } else { "That is done." }) }
    let mut out = vec![Turn::Started(q)];
    c.quests.insert(q, Progress::On { step: 0, count: 0 });
    // The story goes before a job.
    if c.follows.is_none_or(|f| f.get().act == "work" && q.get().act != "work") { c.follows = Some(q) }
    if q.get().steps.is_empty() { finish(c, q, now, &mut out) }
    out.extend(check(c, now));
    Ok(out)
}

/// Lets a job go. The story does not let go.
pub fn give_up(c: &mut Character, q: QuestId) -> Res {
    if !matches!(c.quests.get(&q), Some(Progress::On { .. })) { return no("You never said you would.") }
    if q.get().act != "work" { return no("You gave your word.") }
    c.quests.remove(&q);
    if c.follows == Some(q) { c.follows = next_to_follow(c) }
    Ok(())
}

pub fn follow(c: &mut Character, q: Option<QuestId>) -> Res {
    if let Some(q) = q && !matches!(c.quests.get(&q), Some(Progress::On { .. })) { return no("You never said you would.") }
    c.follows = q;
    Ok(())
}
fn next_to_follow(c: &Character) -> Option<QuestId> {
    running(c).map(|r| r.0).find(|q| q.get().act != "work").or_else(|| running(c).map(|r| r.0).next())
}

fn end_step(c: &mut Character, q: QuestId, now: u64, out: &mut Vec<Turn>) {
    let Some(Progress::On { step, .. }) = c.quests.get(&q) else { return };
    let step = step + 1;
    if step as usize >= q.get().steps.len() { return finish(c, q, now, out) }
    c.quests.insert(q, Progress::On { step, count: 0 });
    out.push(Turn::Step(q, step));
}

fn finish(c: &mut Character, q: QuestId, now: u64, out: &mut Vec<Turn>) {
    let quest = q.get();
    c.quests.insert(q, Progress::Done { at: now });
    if c.follows == Some(q) { c.follows = next_to_follow(c) }
    out.push(Turn::Ended(q));
    if quest.cells > 0 { earn(c, quest.cells); out.push(Turn::Cells(i64::from(quest.cells))) }
    for s in &quest.gives { hand(c, s.0, s.1, out) }
    if let Some((trade, amount)) = quest.trade { let level = make::practise(c, trade, amount); out.push(Turn::TradeXp { trade, amount, level }) }
    if quest.xp > 0 { gain(c, quest.xp, out) }
}

fn gain(c: &mut Character, xp: u32, out: &mut Vec<Turn>) { out.push(Turn::Xp(xp)); if let Some(l) = grow::xp(c, xp) { out.push(Turn::Level(l)) } }

/// Into the bag, then into the stash, then at the feet.
fn hand(c: &mut Character, item: ItemId, count: u16, out: &mut Vec<Turn>) {
    let left = bag::give(c, Stack::new(item, count)).and_then(|s| bag::put(&mut c.stash, s));
    let n = count - left.as_ref().map_or(0, |l| l.count);
    if n > 0 { out.push(Turn::Got(Stack::new(item, n))) }
    out.extend(left.map(Turn::Left));
}

/// Moves every promise that waits for this.
pub fn event(c: &mut Character, e: Event, now: u64) -> Vec<Turn> {
    let mut out = vec![];
    for (q, _) in running(c).collect::<Vec<_>>() {
        let Some((goal, done, of)) = progress(c, q) else { continue };
        let here = |m: &MapId, p: &str, map: MapId, place: &str| *m == map && (p.is_empty() || p == place);
        let n = match (goal, e) {
            (Goal::Slay(g, _), Event::Slay(m)) if *g == m => 1,
            (Goal::Make(g, _), Event::Make(i, n)) if *g == i => n,
            (Goal::Gather(g, _), Event::Gather(i)) if *g == i => 1,
            (Goal::Sell(_), Event::Sell(n)) | (Goal::Supply(_), Event::Supply(n)) => n,
            (Goal::Reach(m, p), Event::Reach(map, place)) | (Goal::Listen(m, p), Event::Listen(map, place)) | (Goal::Touch(m, p), Event::Touch(map, place)) if here(m, p, map, place) => 1,
            _ => continue,
        };
        let done = done.saturating_add(n).min(of);
        if let Some(Progress::On { count, .. }) = c.quests.get_mut(&q) { *count = done }
        if done >= of { end_step(c, q, now, &mut out) }
    }
    if !out.is_empty() { out.extend(check(c, now)) }
    out
}

/// Ends the steps that only wait for things to be in the bag. Call it when the bag has changed.
pub fn check(c: &mut Character, now: u64) -> Vec<Turn> {
    let mut out = vec![];
    loop {
        let next = running(c).map(|r| r.0).find(|q| matches!(progress(c, *q), Some((Goal::Hold(..), done, of)) if done >= of));
        match next { Some(q) => end_step(c, q, now, &mut out), None => return out }
    }
}

// Talk.

/// A page that is being read. Keep it while the talk lasts.
#[derive(Clone, Debug, PartialEq)]
pub struct Talk { pub npc: NpcId, page: usize, pub says: Vec<String>, /** Those that can be given now. */ pub answers: Vec<String>, which: Vec<usize> }

impl Talk {
    fn new(c: &Character, npc: NpcId, page: usize, now: u64) -> Talk {
        let talk = &npc.get().talk;
        let p = &talk[page];
        let which = shown(c, talk, page, &ways(c, talk, now), now);
        Talk { npc, page, says: p.says.iter().map(|s| fill(c, s)).collect(), answers: which.iter().map(|&i| fill(c, &p.answers[i].text)).collect(), which }
    }
    pub fn down(&self) -> rules::wire::Down { rules::wire::Down::Talk { npc: self.npc, says: self.says.clone(), answers: self.answers.clone(), more: !self.answers.is_empty() } }
}

/// An answer shows when its `when` holds and it neither starts nor advances what cannot be.
fn visible(c: &Character, a: &Answer, now: u64) -> bool { all(c, &a.when, now) && possible(c, a, now) }
fn possible(c: &Character, a: &Answer, now: u64) -> bool {
    a.deeds.iter().all(|d| match d { Deed::Start(q) => can_start(c, *q, now), Deed::Advance(q) => is_for(c, *q) && matches!(c.quests.get(q), Some(Progress::On { .. })), _ => true })
}

/// Whether something holds now, or would once someone has brought things, earned cells or learned more.
fn could(c: &Character, w: &When, now: u64) -> bool {
    let brings = |w: &When| matches!(w, When::Has(..) | When::Cells(_) | When::Level(_) | When::Trade(..));
    brings(w) || matches!(w, When::Not(n) if brings(n)) || holds(c, w, now)
}

/// For a hand, the pages that leave it something to say, now or once it has brought what is asked. `None` for people, who may go anywhere.
fn ways(c: &Character, talk: &[Page], now: u64) -> Option<Vec<bool>> {
    if !is_hand(c) { return None }
    let mut open: Vec<bool> = talk.iter().map(|p| p.answers.is_empty() || p.id == "hub").collect();
    loop {
        let more: Vec<usize> = (0..talk.len()).filter(|&i| !open[i] && talk[i].answers.iter().any(|a| a.when.iter().all(|w| could(c, w, now)) && possible(c, a, now) && leads(talk, a).is_none_or(|t| open[t]))).collect();
        if more.is_empty() { return Some(open) }
        for i in more { open[i] = true }
    }
}
fn leads(talk: &[Page], a: &Answer) -> Option<usize> { a.to.as_ref().and_then(|to| page_called(talk, to)) }

/// The answers of a page that can be given now. A hand does not see those that only lead into the story.
fn shown(c: &Character, talk: &[Page], page: usize, ways: &Option<Vec<bool>>, now: u64) -> Vec<usize> {
    let blind = |a: &Answer| a.deeds.is_empty() && ways.as_ref().is_some_and(|w| leads(talk, a).is_some_and(|t| !w[t]));
    talk[page].answers.iter().enumerate().filter(|(_, a)| visible(c, a, now) && !blind(a)).map(|(i, _)| i).collect()
}

/// The page that opens a talk. One without `when` that answers lead to is the middle of a talk and does not open it, but for `hub`.
/// Where there is a `hub`, a hand passes over pages that leave it nothing to answer.
fn first_page(c: &Character, talk: &[Page], ways: &Option<Vec<bool>>, now: u64) -> Option<usize> {
    let picky = ways.is_some() && page_called(talk, "hub").is_some();
    (0..talk.len()).find(|&i| {
        let p = &talk[i];
        p.id == "hub" || if p.when.is_empty() { !led_to(talk, &p.id) } else { all(c, &p.when, now) } && !(picky && shown(c, talk, i, ways, now).is_empty())
    })
}
fn led_to(talk: &[Page], id: &str) -> bool { talk.iter().flat_map(|p| &p.answers).any(|a| a.to.as_deref() == Some(id)) }
fn page_called(talk: &[Page], id: &str) -> Option<usize> { talk.iter().position(|p| p.id == id) }

/// Whether this person is there for this character.
pub fn present(c: &Character, npc: NpcId, now: u64) -> bool { all(c, &npc.get().when, now) }

fn fill(c: &Character, s: &str) -> String { s.replace("{name}", &c.name).replace("{class}", &c.class.get().name.to_lowercase()) }

/// The short line of somebody whom an answer from page `from` leads back to `hub`.
fn greeting<'a>(to: &str, again: &'a [String], from: usize) -> Option<&'a String> { if to == "hub" && !again.is_empty() { Some(&again[from % again.len()]) } else { None } }

/// Opens a talk at the first page whose `when` holds, or at `hub`. `None` when they have nothing to say or are not there.
pub fn open(c: &Character, npc: NpcId, now: u64) -> Option<Talk> {
    if !present(c, npc, now) { return None }
    let talk = &npc.get().talk;
    first_page(c, talk, &ways(c, talk, now), now).map(|p| Talk::new(c, npc, p, now))
}

/// Gives one of the answers shown. The talk goes on when there is a next page. A refusal leaves the talk where it was.
pub fn answer(c: &mut Character, talk: &Talk, n: u8, now: u64) -> Res<(Option<Talk>, Vec<Turn>)> {
    let pages = &talk.npc.get().talk;
    let Some(a) = talk.which.get(n as usize).and_then(|&i| pages.get(talk.page)?.answers.get(i)) else { return no("Nobody asked that.") };
    let turns = run(c, a, now)?;
    let ways = ways(c, pages, now);
    let next = leads(pages, a).filter(|p| ways.as_ref().is_none_or(|w| w[*p])).map(|p| {
        let mut t = Talk::new(c, talk.npc, p, now);
        if let Some(line) = greeting(&pages[p].id, &talk.npc.get().again, talk.page) { t.says = vec![fill(c, line)] }
        t
    });
    Ok((next, turns))
}

/// Does the deeds of an answer in their order, all of them or none.
fn run(c: &mut Character, a: &Answer, now: u64) -> Res<Vec<Turn>> {
    attempt(c, |c| {
        if !visible(c, a, now) { return no("That was a moment ago.") }
        let mut out = vec![];
        for d in &a.deeds { deed(c, d, now, &mut out)? }
        out.extend(check(c, now));
        Ok(out)
    })
}

fn deed(c: &mut Character, d: &Deed, now: u64, out: &mut Vec<Turn>) -> Res {
    match d {
        Deed::Start(q) => out.extend(start(c, *q, now)?),
        Deed::Advance(q) if !is_for(c, *q) => return no("That is for a person to promise."),
        Deed::Advance(q) => { if !running(c).any(|r| r.0 == *q) { return no("That is done.") } end_step(c, *q, now, out) }
        Deed::Give(i, n) => hand(c, *i, *n, out),
        Deed::Take(i, n) => { bag::take_item(c, *i, u32::from(*n))?; out.push(Turn::Took(*i, *n)) }
        Deed::Cells(n) if *n < 0 => { pay(c, n.unsigned_abs())?; out.push(Turn::Cells(i64::from(*n))) }
        Deed::Cells(n) => { earn(c, *n as u32); out.push(Turn::Cells(i64::from(*n))) }
        Deed::Xp(n) => gain(c, *n, out),
        Deed::Flag(f, n) => { c.flags.insert(f.clone(), *n); out.push(Turn::Flag(f.clone(), *n)) }
        Deed::Heal => { grow::heal(c); out.push(Turn::Healed) }
        Deed::Open(desk) => out.push(Turn::Open(*desk)),
        Deed::Go(map) => out.push(Turn::Go(*map)),
    }
    Ok(())
}

/// What someone carries over their head.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Mark { /** Waits for something that was promised. */ Waits, /** Has something new. */ News, /** A step can be ended with them now. */ Ends }

/// The mark of a person for this character, from what a talk with them would hold now.
pub fn mark(c: &Character, npc: NpcId, now: u64) -> Option<Mark> { if present(c, npc, now) { mark_in(c, npc, &npc.get().talk, now) } else { None } }

fn mark_in(c: &Character, npc: NpcId, talk: &[Page], now: u64) -> Option<Mark> {
    let mine = |g: &Goal| matches!(g, Goal::Talk(n) if *n == npc);
    let mut best = None;
    let ways = ways(c, talk, now);
    let (mut todo, mut seen) = (Vec::from_iter(first_page(c, talk, &ways, now)), vec![]);
    while let Some(p) = todo.pop() {
        if seen.contains(&p) { continue }
        seen.push(p);
        for a in shown(c, talk, p, &ways, now).into_iter().map(|i| &talk[p].answers[i]) {
            for d in &a.deeds {
                best = best.max(match d { Deed::Advance(q) if progress(c, *q).is_some_and(|(g, ..)| mine(g)) => Some(Mark::Ends), Deed::Start(q) if q.get().level <= c.level + 3 => Some(Mark::News), _ => None });
            }
            todo.extend(leads(talk, a));
        }
    }
    let starts = |q: QuestId| talk.iter().flat_map(|p| &p.answers).flat_map(|a| &a.deeds).any(|d| matches!(d, Deed::Start(s) if *s == q));
    if running(c).any(|(q, step)| q.get().steps.iter().skip(step as usize).any(|s| mine(&s.goal)) || starts(q)) { best = best.max(Some(Mark::Waits)) }
    best
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trial::*;
    use rules::chance::Dice;
    use rules::content::ClassId;
    use std::collections::{BTreeMap, BTreeSet};

    const NOW: u64 = 2_000_000_000;

    fn say(deeds: Vec<Deed>) -> Answer { Answer { text: "Yes.".into(), when: vec![], deeds, to: None } }
    fn page(id: &str, when: Vec<When>, answers: Vec<Answer>) -> Page { Page { id: id.into(), when, says: vec!["Well.".into()], answers } }
    fn quest(which: impl Fn(&rules::content::Quest) -> bool) -> Option<QuestId> { QuestId::all().find(|q| which(q.get())) }
    fn step(c: &Character, q: QuestId) -> Option<u8> { if let Some(Progress::On { step, .. }) = c.quests.get(&q) { Some(*step) } else { None } }
    fn lay(c: &mut Character, item: ItemId, count: u32) {
        while c.holds(item) < count {
            if c.bag.iter().filter(|b| b.is_none()).count() < 4 { for b in &mut c.bag { if b.as_ref().is_some_and(|s| s.item != item && s.item.get().kind != rules::content::ItemKind::Key) { *b = None } } }
            assert_eq!(bag::give(c, Stack::new(item, 1)), None);
        }
    }

    /// Does what a goal asks for, in two halves where it can be counted.
    fn fulfil(c: &mut Character, goal: &Goal, now: u64) -> Vec<Turn> {
        let many = |c: &mut Character, n: u16, e: Event| (0..n).flat_map(|_| event(c, e, now)).collect::<Vec<_>>();
        match goal {
            Goal::Talk(_) => vec![],
            Goal::Slay(m, n) => many(c, *n, Event::Slay(*m)),
            Goal::Gather(g, n) => many(c, *n, Event::Gather(*g)),
            Goal::Make(i, n) => many(c, *n, Event::Make(*i, 1)),
            Goal::Sell(n) => event(c, Event::Sell(*n + 3), now),
            Goal::Supply(n) => many(c, *n, Event::Supply(1)),
            Goal::Reach(m, p) => event(c, Event::Reach(*m, p), now),
            Goal::Listen(m, p) => event(c, Event::Listen(*m, p), now),
            Goal::Touch(m, p) => event(c, Event::Touch(*m, p), now),
            Goal::Hold(i, n) => { lay(c, *i, u32::from(*n)); check(c, now) }
        }
    }

    #[test]
    fn every_quest_runs_from_its_first_step_to_its_pay() {
        for q in QuestId::all() {
            let quest = q.get();
            let mut c = bare("Ines");
            c.cells = 0;
            let mut turns = start(&mut c, q, NOW).unwrap();
            assert!(turns.contains(&Turn::Started(q)) && start(&mut c, q, NOW).is_err() && c.follows == Some(q));
            for (i, s) in quest.steps.iter().enumerate() {
                assert_eq!(step(&c, q), Some(i as u8), "{}", quest.id);
                if let Goal::Slay(_, n) | Goal::Supply(n) | Goal::Gather(_, n) = s.goal && n > 1 {
                    let other = MonsterId::all().find(|m| !matches!(s.goal, Goal::Slay(g, _) if g == *m)).unwrap();
                    assert!(event(&mut c, Event::Slay(other), NOW).is_empty() && progress(&c, q).unwrap().1 == 0);
                }
                let more = if matches!(s.goal, Goal::Talk(_)) { run(&mut c, &say(vec![Deed::Advance(q)]), NOW).unwrap() } else { fulfil(&mut c, &s.goal, NOW) };
                assert!(!more.is_empty(), "{} stays at step {i}", quest.id);
                turns.extend(more);
            }
            assert_eq!(turns.iter().filter(|t| **t == Turn::Ended(q)).count(), 1);
            assert_eq!((c.quests.get(&q), c.cells, c.follows), (Some(&Progress::Done { at: NOW }), quest.cells, None));
            assert!(quest.xp == 0 || turns.contains(&Turn::Xp(quest.xp)));
            for g in &quest.gives { assert!(c.holds(g.0) >= u32::from(g.1), "{} does not pay {}", quest.id, g.0.get().id) }
            let later = NOW + (quest.again * 3600.0) as u64;
            assert!(!can_start(&c, q, NOW) && !can_start(&c, q, later.saturating_sub(1)));
            assert_eq!(can_start(&c, q, later), quest.again > 0.0);
        }
    }

    #[test]
    fn deeds_run_in_order_or_not_at_all() {
        let Some(q) = quest(|q| q.steps.len() >= 3 && matches!(q.steps[0].goal, Goal::Talk(_)) && !matches!(q.steps[1].goal, Goal::Hold(..)) && !matches!(q.steps[2].goal, Goal::Hold(..))) else { return };
        let thing = item(|i| i.stack >= 10 && !i.bound).unwrap();
        let mut c = bare("Teo");
        c.cells = 10;
        assert!(run(&mut c, &say(vec![Deed::Advance(q)]), NOW).is_err());
        run(&mut c, &say(vec![Deed::Start(q), Deed::Flag("told".into(), 2)]), NOW).unwrap();
        assert!(run(&mut c, &say(vec![Deed::Start(q)]), NOW).is_err());
        let before = c.clone();
        assert!(run(&mut c, &say(vec![Deed::Cells(-10), Deed::Advance(q), Deed::Take(thing, 3)]), NOW).unwrap_err().contains("short"));
        assert!(run(&mut c, &say(vec![Deed::Xp(500), Deed::Cells(-11)]), NOW).is_err());
        assert_eq!(c, before);
        lay(&mut c, thing, 4);
        let turns = run(&mut c, &say(vec![Deed::Cells(-10), Deed::Advance(q), Deed::Take(thing, 3), Deed::Advance(q)]), NOW).unwrap();
        assert_eq!((c.cells, c.holds(thing), step(&c, q)), (0, 1, Some(2)));
        assert_eq!(turns, [Turn::Cells(-10), Turn::Step(q, 1), Turn::Took(thing, 3), Turn::Step(q, 2)]);
        for (w, yes) in [(When::Flag("told".into(), 2), true), (When::Flag("told".into(), 1), false), (When::Flag("never".into(), 0), true), (When::NoFlag("told".into()), false), (When::At(q, 2), true), (When::At(q, 1), false), (When::New(q), false), (When::Done(q), false), (When::Has(thing, 1), true), (When::Not(Box::new(When::Has(thing, 2))), true), (When::Cells(1), false), (When::Level(2), false), (When::Class(c.class), true)] { assert_eq!(holds(&c, &w, NOW), yes, "{w:?}") }
    }

    #[test]
    fn what_finds_no_room_is_laid_down() {
        let one = item(|i| i.stack == 1 && !i.bound).unwrap();
        let mut c = bare("Dov");
        c.bag.fill(Some(Stack::new(one, 1)));
        assert_eq!(run(&mut c, &say(vec![Deed::Give(one, 1)]), NOW).unwrap(), [Turn::Got(Stack::new(one, 1))]);
        assert_eq!(c.stash[0], Some(Stack::new(one, 1)));
        c.stash.fill(Some(Stack::new(one, 1)));
        assert_eq!(run(&mut c, &say(vec![Deed::Give(one, 2)]), NOW).unwrap(), [Turn::Left(Stack::new(one, 2))]);
    }

    #[test]
    fn marks_tell_what_a_talk_would_bring() {
        let Some(q) = quest(|q| q.level <= 4 && q.steps.len() >= 2 && matches!(q.steps[0].goal, Goal::Talk(_)) && !matches!(q.steps[1].goal, Goal::Talk(_) | Goal::Hold(..))) else { return };
        let Goal::Talk(npc) = q.get().steps[0].goal else { return };
        let to = |mut a: Answer, id: &str| { a.to = Some(id.into()); a };
        let talk = [
            page("end", vec![When::At(q, 0)], vec![to(say(vec![]), "more")]),
            page("hello", vec![When::New(q)], vec![to(say(vec![]), "job"), to(say(vec![]), "hello")]),
            page("idle", vec![], vec![]),
            page("job", vec![When::Level(99)], vec![say(vec![Deed::Start(q)])]),
            page("more", vec![], vec![say(vec![Deed::Advance(q)])]),
        ];
        let mut c = person("Pilar");
        assert_eq!(mark_in(&c, npc, &talk, NOW), Some(Mark::News));
        start(&mut c, q, NOW).unwrap();
        assert_eq!(mark_in(&c, npc, &talk, NOW), Some(Mark::Ends));
        run(&mut c, &say(vec![Deed::Advance(q)]), NOW).unwrap();
        assert_eq!(mark_in(&c, npc, &talk, NOW), Some(Mark::Waits));
        c.quests.insert(q, Progress::Done { at: NOW });
        assert_eq!(mark_in(&c, npc, &talk, NOW), None);
    }

    #[test]
    fn a_talk_does_not_open_in_its_middle() {
        let c = person("Joss");
        let to = |id: &str| { let mut a = say(vec![]); a.to = Some(id.into()); a };
        let never = || vec![When::Level(99)];
        let mut talk = vec![page("ask", never(), vec![to("ask_b")]), page("ask_b", vec![], vec![to("hub")]), page("hub", vec![], vec![]), page("late", vec![], vec![])];
        assert_eq!(first_page(&c, &talk, &None, NOW), Some(2));
        talk[0].when = vec![When::Level(1)];
        assert_eq!(first_page(&c, &talk, &None, NOW), Some(0));
        assert_eq!(first_page(&c, &[page("hello", vec![], vec![])], &None, NOW), Some(0));
        assert_eq!(first_page(&c, &[page("a", never(), vec![to("b")]), page("b", vec![], vec![])], &None, NOW), None);
    }

    #[test]
    fn work_can_be_given_up_and_the_story_cannot() {
        let mut c = person("Wick");
        let (Some(work), Some(story)) = (quest(|q| q.act == "work" && q.level < 4), quest(|q| q.act != "work")) else { return };
        assert!(work_list(&c).contains(&work) && give_up(&mut c, work).is_err() && follow(&mut c, Some(work)).is_err());
        start(&mut c, work, NOW).unwrap();
        assert!(!work_list(&c).contains(&work) && c.follows == Some(work));
        start(&mut c, story, NOW).unwrap();
        assert!(c.follows == Some(story) && give_up(&mut c, story).is_err());
        follow(&mut c, Some(work)).unwrap();
        give_up(&mut c, work).unwrap();
        assert_eq!(c.follows, Some(story));
        // A job taken later does not push the story aside.
        start(&mut c, work, NOW).unwrap();
        assert_eq!(c.follows, Some(story));
        follow(&mut c, None).unwrap();
        assert_eq!(c.follows, None);
    }
    fn work_list(c: &Character) -> Vec<QuestId> { work(c, NOW) }

    fn deeds_of(npc: NpcId) -> impl Iterator<Item = &'static Deed> { npc.get().talk.iter().flat_map(|p| &p.answers).flat_map(|a| &a.deeds) }
    fn given() -> BTreeSet<QuestId> { NpcId::all().flat_map(deeds_of).filter_map(|d| if let Deed::Start(q) = d { Some(*q) } else { None }).collect() }

    #[derive(Default)]
    struct Played { ended: BTreeSet<QuestId>, /** Where a quest stopped for the last one who did not finish it. */ stops: BTreeMap<QuestId, String>, notes: BTreeSet<String> }

    fn words(w: &When) -> String {
        match w {
            When::New(q) => format!("new {}", q.get().id),
            When::Done(q) => format!("done {}", q.get().id),
            When::At(q, n) => format!("at {} {n}", q.get().id),
            When::Class(k) => format!("class {}", k.get().id),
            When::Not(w) => format!("not {}", words(w)),
            When::Flag(f, n) => format!("flag {f} {n}"),
            When::NoFlag(f) => format!("no_flag {f}"),
            w => format!("{w:?}").to_lowercase(),
        }
    }
    fn opens(talk: &[Page], i: usize) -> bool { !talk[i].when.is_empty() || talk[i].id == "hub" || !led_to(talk, &talk[i].id) }

    /// The first thing that keeps this character from an answer with such a deed, on the way with the fewest obstacles. `None` when there is no such answer.
    fn stop(c: &Character, npc: NpcId, want: &dyn Fn(&Deed) -> bool, now: u64) -> Option<(usize, String)> {
        let (name, talk) = (&npc.get().id, &npc.get().talk);
        let lacks = |what: String, when: &[When]| when.iter().filter(|w| !could(c, w, now)).map(|w| format!("{what} wants {}", words(w))).collect::<Vec<_>>();
        let gone = lacks(format!("{name} is not there:"), &npc.get().when);
        let mut best: Vec<Option<Vec<String>>> = talk.iter().enumerate().map(|(i, p)| opens(talk, i).then(|| [gone.clone(), lacks(format!("{name}, page {:?}:", p.id), &p.when)].concat())).collect();
        let through = |way: &[String], p: &Page, a: &Answer| [way.to_vec(), lacks(format!("{name}, page {:?}: answer {:?}", p.id, a.text), &a.when)].concat();
        loop {
            let mut better = false;
            for (i, p) in talk.iter().enumerate() {
                let Some(way) = best[i].clone() else { continue };
                for a in &p.answers {
                    let (Some(t), way) = (leads(talk, a), through(&way, p, a)) else { continue };
                    if best[t].as_ref().is_none_or(|b| way.len() < b.len()) { best[t] = Some(way); better = true }
                }
            }
            if !better { break }
        }
        let ways = talk.iter().zip(&best).filter_map(|(p, b)| b.as_ref().map(|b| (p, b))).flat_map(|(p, b)| p.answers.iter().filter(|a| a.deeds.iter().any(want)).map(|a| through(b, p, a)).collect::<Vec<_>>());
        let way = ways.min_by_key(Vec::len)?;
        let first = first_page(c, talk, &ways_of(c, npc, now), now).map_or("nothing".into(), |p| format!("page {:?}", talk[p].id));
        Some((way.len(), way.first().cloned().unwrap_or_else(|| format!("{name}: nothing is in the way, but {first} opens the talk"))))
    }
    fn ways_of(c: &Character, npc: NpcId, now: u64) -> Option<Vec<bool>> { ways(c, &npc.get().talk, now) }

    fn where_it_stops(c: &Character, q: QuestId, now: u64) -> String {
        let nearest = |want: &dyn Fn(&Deed) -> bool, who: &dyn Fn(NpcId) -> bool| NpcId::all().filter(|n| who(*n)).filter_map(|n| stop(c, n, want, now)).min().map(|s| s.1);
        let Some(n) = step(c, q) else { return nearest(&|d| matches!(d, Deed::Start(s) if *s == q), &|_| true).map_or("nobody offers it".into(), |s| format!("not begun. {s}")) };
        let goal = &q.get().steps[n as usize];
        let why = if let Goal::Talk(npc) = goal.goal { nearest(&|d| matches!(d, Deed::Advance(s) if *s == q), &|n| n == npc).unwrap_or_else(|| format!("{} never advances it", npc.get().id)) } else { "the goal is not reached".into() };
        format!("step {n}, {:?}. {why}", goal.text)
    }

    fn barred(when: &[When]) -> bool { when.iter().any(|w| matches!(w, When::Hand(false)) || matches!(w, When::Not(n) if matches!(**n, When::Hand(true)))) }
    /// Whether the pages lead to the offer of a quest at all, or, with `heed`, without passing a mark `{"hand": false}`.
    fn offers(talk: &[Page], q: QuestId, heed: bool) -> bool {
        let (mut todo, mut seen): (Vec<usize>, _) = ((0..talk.len()).filter(|&i| opens(talk, i)).collect(), BTreeSet::new());
        while let Some(p) = todo.pop() {
            if (heed && barred(&talk[p].when)) || !seen.insert(p) { continue }
            for a in talk[p].answers.iter().filter(|a| !(heed && barred(&a.when))) {
                if a.deeds.iter().any(|d| matches!(d, Deed::Start(s) if *s == q)) { return true }
                todo.extend(leads(talk, a));
            }
        }
        false
    }
    /// Whether every way to the offer of a job is marked for people only.
    fn people_only(q: QuestId) -> bool {
        let any = |heed: bool| NpcId::all().any(|n| !(heed && barred(&n.get().when)) && offers(&n.get().talk, q, heed));
        any(false) && !any(true)
    }

    #[test]
    fn a_job_is_for_people_only_when_every_way_says_so() {
        let Some(job) = quest(|q| q.act == "work") else { return };
        let to = |id: &str, when: Vec<When>| { let mut a = say(vec![]); a.to = Some(id.into()); a.when = when; a };
        let offer = |when: Vec<When>| page("job", when, vec![say(vec![Deed::Start(job)])]);
        let hub = |answers: Vec<Answer>| page("hub", vec![], answers);
        let read = |talk: &[Page]| (offers(talk, job, false), offers(talk, job, true));
        assert_eq!(read(&[hub(vec![to("job", vec![When::Hand(false)])]), offer(vec![])]), (true, false));
        assert_eq!(read(&[hub(vec![to("job", vec![When::Not(Box::new(When::Hand(true)))])]), offer(vec![])]), (true, false));
        assert_eq!(read(&[hub(vec![to("job", vec![When::Hand(false)]), to("job", vec![When::Level(3)])]), offer(vec![])]), (true, true));
        assert_eq!(read(&[hub(vec![to("job", vec![When::Hand(true)])]), offer(vec![])]), (true, true));
        assert_eq!(read(&[hub(vec![]), offer(vec![When::Hand(false)])]), (true, false));
        assert_eq!(read(&[hub(vec![to("hub", vec![])])]), (false, false));
    }

    /// Talks to everyone and does whatever is asked, in an order that the dice choose. Steps over what nobody has words for yet.
    fn play(class: ClassId, seed: u32, played: &mut Played) {
        let given = given();
        let mut dice = Dice::new(seed);
        let mut c = of_class("Hollis", class);
        (c.level, c.cells) = (30, 4_000_000);
        for t in TradeId::all() { c.trades.insert(t, 1_000_000); }
        let (mut now, mut ended, mut still) = (NOW, BTreeSet::new(), 0);
        while still < 60 {
            now += 9 * 3600;
            let before = ended.len();
            for (q, n) in running(&c).collect::<Vec<_>>() {
                let goal = &q.get().steps[n as usize].goal;
                if let Goal::Talk(npc) = goal && !deeds_of(*npc).any(|d| matches!(d, Deed::Advance(a) if *a == q)) {
                    played.notes.insert(format!("{} has no words for {} at step {n}", npc.get().id, q.get().id));
                    let mut out = vec![];
                    end_step(&mut c, q, now, &mut out);
                    note(&mut ended, out);
                } else { note(&mut ended, fulfil(&mut c, goal, now)) }
            }
            for q in QuestId::all().filter(|q| !given.contains(q)) { if can_start(&c, q, now) && dice.roll() < 0.05 { start(&mut c, q, now).unwrap(); } }
            for (q, n) in running(&c) {
                if let Goal::Talk(npc) = q.get().steps[n as usize].goal && mark(&c, npc, now) != Some(Mark::Ends) { played.notes.insert(format!("{} shows {:?} for {} at step {n}", npc.get().id, mark(&c, npc, now), q.get().id)); }
            }
            for npc in NpcId::all() {
                let Some(mut talk) = open(&c, npc, now) else { continue };
                for _ in 0..12 {
                    if talk.answers.is_empty() { break }
                    let deeds = |i: usize| &npc.get().talk[talk.page].answers[talk.which[i]].deeds;
                    let busy: Vec<usize> = (0..talk.answers.len()).filter(|i| deeds(*i).iter().any(|d| matches!(d, Deed::Start(_) | Deed::Advance(_)))).collect();
                    let n = if !busy.is_empty() && dice.roll() < 0.8 { *dice.pick(&busy) } else { dice.below(talk.answers.len()) };
                    for d in deeds(n) { if let Deed::Take(i, k) = d { lay(&mut c, *i, u32::from(*k)) } }
                    let (next, turns) = answer(&mut c, &talk, n as u8, now).unwrap_or_else(|e| panic!("{} at {:?}: {e}", npc.get().id, talk.answers[n]));
                    note(&mut ended, turns);
                    let Some(next) = next else { break };
                    talk = next;
                }
            }
            still = if before == ended.len() { still + 1 } else { 0 };
            if QuestId::all().all(|q| ended.contains(&q) || !is_for(&c, q)) { break }
        }
        for q in QuestId::all().filter(|q| is_for(&c, *q) && !ended.contains(q)) { played.stops.insert(q, where_it_stops(&c, q, now)); }
        played.ended.extend(ended);
    }
    /// What of these was never finished, a line each, for whoever writes the talk.
    fn unfinished(played: &Played, quests: impl Iterator<Item = QuestId>) -> Vec<String> {
        quests.filter(|q| !played.ended.contains(q)).map(|q| format!("{}: {}", q.get().id, played.stops.get(&q).map_or("", |s| s))).collect()
    }
    fn note(ended: &mut BTreeSet<QuestId>, turns: Vec<Turn>) { ended.extend(turns.iter().filter_map(|t| if let Turn::Ended(q) = t { Some(*q) } else { None })) }

    #[test]
    fn every_quest_that_someone_gives_can_be_finished() {
        let given = given();
        for q in QuestId::all().filter(|q| !given.contains(q)) { println!("nobody gives {}", q.get().id) }
        let mut played = Played::default();
        for seed in 0..12 { play(people()[seed as usize % people().len()], seed, &mut played) }
        for n in &played.notes { println!("{n}") }
        println!("{} quests, {} given, {} finished", QuestId::all().count(), given.len(), played.ended.len());
        let open = unfinished(&played, given.iter().copied());
        assert!(open.is_empty(), "never finished:\n{}", open.join("\n"));
    }

    #[test]
    fn a_hand_finishes_every_job_and_nothing_else() {
        let mut played = Played::default();
        let hands = hands();
        for seed in 0..9 { play(hands[seed as usize % hands.len()], seed, &mut played) }
        for n in &played.notes { println!("{n}") }
        let story: Vec<&str> = played.ended.iter().filter(|q| q.get().act != "work").map(|q| q.get().id.as_str()).collect();
        assert!(story.is_empty(), "a hand has a part in the story: {story:?}");
        let (closed, jobs): (Vec<QuestId>, Vec<QuestId>) = QuestId::all().filter(|q| q.get().act == "work").partition(|q| people_only(*q));
        let names: Vec<&str> = closed.iter().map(|q| q.get().id.as_str()).collect();
        println!("{} jobs for hands, {} finished, for people only: {names:?}", jobs.len(), played.ended.len());
        assert!(closed.iter().all(|q| !played.ended.contains(q)), "a hand finished a job for people only");
        let open = unfinished(&played, jobs.into_iter());
        assert!(open.is_empty(), "{} jobs that a hand never finished:\n{}", open.len(), open.join("\n"));
        assert!(closed.len() <= 4, "{} jobs are for people only, four may be: {names:?}", closed.len());
    }

    #[test]
    fn the_story_is_closed_to_hands() {
        let c0 = of_class("Porter Nine", hands()[0]);
        for q in QuestId::all().filter(|q| q.get().act != "work") {
            let mut c = c0.clone();
            assert!(!can_start(&c, q, NOW) && !holds(&c, &When::New(q), NOW) && start(&mut c, q, NOW).is_err());
            c.quests.insert(q, Progress::On { step: 0, count: 0 });
            assert!(run(&mut c, &say(vec![Deed::Advance(q)]), NOW).is_err() && step(&c, q) == Some(0));
        }
        let mut other = person("Ines");
        other.class = people().into_iter().find(|k| *k != c0.class).unwrap();
        assert!(QuestId::all().all(|q| can_start(&other, q, NOW)));
    }

    #[test]
    fn a_hand_is_never_left_without_a_way_on() {
        let (Some(story), Some(job)) = (quest(|q| q.act != "work"), quest(|q| q.act == "work")) else { return };
        let c = of_class("Porter Nine", hands()[0]);
        let to = |mut a: Answer, id: &str| { a.to = Some(id.into()); a };
        let talk = [
            page("greet", vec![When::Flag("met".into(), 0)], vec![say(vec![Deed::Start(story)])]),
            page("mute", vec![When::Hand(true)], vec![]),
            page("hub", vec![], vec![to(say(vec![]), "plea"), to(say(vec![]), "job"), to(say(vec![]), "round")]),
            page("plea", vec![], vec![to(say(vec![]), "plea_b")]),
            page("plea_b", vec![], vec![say(vec![Deed::Start(story)])]),
            page("job", vec![], vec![say(vec![Deed::Start(job)])]),
            page("round", vec![], vec![to(say(vec![]), "hub")]),
        ];
        let w = ways(&c, &talk, NOW);
        assert_eq!(first_page(&c, &talk, &w, NOW), Some(2));
        assert_eq!(shown(&c, &talk, 2, &w, NOW), [1, 2]);
        let mut held = talk.clone();
        held[1].answers.push(to(say(vec![]), "hub"));
        assert_eq!(first_page(&c, &held, &ways(&c, &held, NOW), NOW), Some(1));
        let mut other = person("Ines");
        other.class = people().into_iter().find(|k| *k != c.class).unwrap();
        assert_eq!((first_page(&other, &talk, &None, NOW), shown(&other, &talk, 2, &None, NOW).len()), (Some(0), 3));
        let again = ["Yes?".to_string(), "And?".to_string()];
        assert_eq!([greeting("hub", &again, 6), greeting("hub", &again, 5), greeting("job", &again, 5), greeting("hub", &[], 5)], [Some(&again[0]), Some(&again[1]), None, None]);
        for class in hands() {
            let mut c = of_class("Porter Nine", class);
            c.level = 30;
            for npc in NpcId::all().filter(|n| present(&c, *n, NOW)) {
                let pages = &npc.get().talk;
                let w = ways(&c, pages, NOW);
                let Some(p) = first_page(&c, pages, &w, NOW) else { println!("{} says nothing to a hand", npc.get().id); continue };
                assert!(pages[p].answers.is_empty() || !shown(&c, pages, p, &w, NOW).is_empty(), "{} leaves a hand at {}", npc.get().id, pages[p].id);
            }
        }
    }
}
