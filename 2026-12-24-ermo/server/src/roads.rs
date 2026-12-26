//! The ways between maps and the named places of each.

use crate::game::safe;
use rules::content::{Deed, Desk, ItemId, LootId, MapId, MonsterId, NodeId, NpcId};
use std::collections::{BTreeMap, BTreeSet, HashMap, VecDeque};

type Flags = BTreeMap<String, i32>;

#[derive(Default)]
pub struct Roads { ways: HashMap<MapId, Vec<(MapId, Option<String>)>>, /** Name and label. */ places: HashMap<MapId, Vec<(String, String)>>, /** What yields a thing, and where. */ from: HashMap<ItemId, BTreeSet<(MapId, String)>>, lives: HashMap<MapId, BTreeSet<MonsterId>>, grows: HashMap<MapId, BTreeSet<NodeId>>, keeps: HashMap<MapId, Vec<(Desk, NpcId)>> }

/// What a table can give, with the tables in it.
fn yields(table: LootId, deep: u8, into: &mut BTreeSet<ItemId>) {
    for r in &table.get().rolls {
        into.extend(r.item);
        if let Some(t) = r.table.filter(|_| deep > 0) { yields(t, deep - 1, into) }
    }
}

impl Roads {
    pub fn new(maps: &[rules::Map]) -> Roads {
        Roads {
            ways: maps.iter().map(|m| (m.id, m.portals.iter().map(|p| (p.to, p.needs.clone())).collect())).collect(),
            from: {
                let mut from: HashMap<ItemId, BTreeSet<(MapId, String)>> = HashMap::new();
                for m in maps {
                    let nodes: BTreeSet<_> = m.nodes.iter().map(|n| (n.0.get().loot, n.0.get().name.as_str())).collect();
                    let beasts: BTreeSet<_> = m.spawns.iter().map(|s| (s.monster.get().loot, s.monster.get().name.as_str())).collect();
                    for (loot, name) in nodes.into_iter().chain(beasts) {
                        let mut all = BTreeSet::new();
                        yields(loot, 3, &mut all);
                        for i in all { from.entry(i).or_default().insert((m.id, name.to_string())); }
                    }
                }
                from
            },
            lives: maps.iter().map(|m| (m.id, m.spawns.iter().map(|s| s.monster).collect())).collect(),
            grows: maps.iter().map(|m| (m.id, m.nodes.iter().map(|n| n.0).collect())).collect(),
            keeps: maps.iter().map(|m| (m.id, m.npcs.iter().flat_map(|n| n.0.get().talk.iter().flat_map(|p| &p.answers).flat_map(|a| &a.deeds).filter_map(|d| if let Deed::Open(desk) = d { Some((*desk, n.0)) } else { None })).collect())).collect(),
            places: maps.iter().map(|m| (m.id, m.places.iter().map(|p| (p.name.clone(), p.label.clone())).collect())).collect(),
        }
    }

    pub fn places(&self, map: MapId) -> &[(String, String)] { self.places.get(&map).map_or(&[], Vec::as_slice) }

    pub fn lives(&self, map: MapId) -> impl Iterator<Item = MonsterId> { self.lives.get(&map).into_iter().flatten().copied() }

    /// Who opens a desk on this map.
    pub fn keeper(&self, map: MapId, desk: Desk) -> Option<&'static str> { self.keeps.get(&map)?.iter().find(|k| k.0 == desk).map(|k| k.1.get().name.as_str()) }

    /// Who keeps a shop on this map.
    pub fn shops(&self, map: MapId) -> Vec<NpcId> {
        let mut all: Vec<NpcId> = self.keeps.get(&map).into_iter().flatten().filter(|k| k.0 == Desk::Shop).map(|k| k.1).collect();
        all.sort();
        all.dedup();
        all
    }

    /// What one works to get a thing, on one map or on all.
    pub fn gives(&self, item: ItemId, map: Option<MapId>) -> Vec<(MapId, NodeId)> {
        let mut all: Vec<_> = self.grows.iter().filter(|g| map.is_none_or(|m| m == *g.0)).flat_map(|g| g.1.iter().map(|n| (*g.0, *n))).filter(|(_, n)| { let mut i = BTreeSet::new(); yields(n.get().loot, 3, &mut i); i.contains(&item) }).collect();
        all.sort_by_key(|(m, n)| (m.get().level[0], *n));
        all
    }

    /// What one works or fights to get a thing, and in which map.
    pub fn from(&self, item: ItemId) -> impl Iterator<Item = &(MapId, String)> { self.from.get(&item).into_iter().flatten() }

    /// The maps to cross to the nearest one that fits, without the first, along ways that these flags open.
    fn nearest(&self, from: MapId, flags: &Flags, fits: impl Fn(MapId) -> bool) -> Option<Vec<MapId>> {
        let (mut came, mut queue) = (HashMap::from([(from, from)]), VecDeque::from([from]));
        while let Some(at) = queue.pop_front() {
            if at != from && fits(at) { let mut way = vec![at]; while came[&way[0]] != from { way.insert(0, came[&way[0]]) } return Some(way) }
            for (next, needs) in self.ways.get(&at).into_iter().flatten() {
                if needs.as_ref().is_some_and(|n| flags.get(n).copied().unwrap_or(0) == 0) || came.contains_key(next) { continue }
                came.insert(*next, at);
                queue.push_back(*next);
            }
        }
        None
    }

    pub fn route(&self, from: MapId, to: MapId, flags: &Flags) -> Option<Vec<MapId>> { self.nearest(from, flags, |m| m == to) }
    pub fn hold(&self, from: MapId, flags: &Flags) -> Option<MapId> { self.nearest(from, flags, safe)?.pop() }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_journey_goes_only_through_open_ways() {
        let m = MapId;
        let r = Roads { ways: HashMap::from([(m(0), vec![(m(1), None), (m(3), Some("cold_door".into()))]), (m(1), vec![(m(0), None), (m(2), None)]), (m(2), vec![(m(3), None)])]), ..Default::default() };
        let mut flags = BTreeMap::new();
        assert_eq!(r.route(m(0), m(3), &flags), Some(vec![m(1), m(2), m(3)]));
        flags.insert("cold_door".into(), 1);
        assert_eq!(r.route(m(0), m(3), &flags), Some(vec![m(3)]));
        assert_eq!(r.route(m(3), m(0), &flags), None);
    }
}
