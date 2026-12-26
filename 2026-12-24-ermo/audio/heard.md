# What one hears

Written by `ERMO_HEARD=1 cargo test -p ermo-sound --test heard`. The names are lines of `audio/names.txt`; those with parts in brackets are cues of `audio/cues.txt`.

## Events

| When | Sound |
| --- | --- |
| a foot of one's own, by the ground | `step/asphalt` |
| a Hand's foot | `hand/step` |
| one is hit | `player/hurt` |
| somebody else is hit | `human/hurt` |
| a Hand is hit | `hand/hurt` |
| a blow stopped by a shield | `shield/block` |
| a heavy blow | `hit/crit` |
| life runs out | `player/heartbeat` |
| one falls | `player/down` |
| one gets up again | `player/rise` |
| somebody dies | `human/die` |
| a Hand goes down | `hand/down` |
| a level | `player/level` |
| a level of a trade | `trade_level` (player/trade) |
| a quest begins | `ui/quest` |
| a quest is done | `ui/quest_done` |
| a page is read | `ui/page` |
| a warm cell is taken | `cell/one` |
| many cells, buying and selling | `cell/many` |
| a Hand takes a cell | `cell_in` (use/cell, hand/charge) |
| things are mended | `gear_mended` (mend/gear) |
| a Hand runs low | `hand_low` (hand/low) |
| a Hand wakes | `hand_rises` (hand/wake) |
| a limit stops a sale | `sale_stopped` (ui/limit) |
| something is made | `work_done` (craft/done) |
| the interface refuses | `ui/deny` |
| a click | `ui/click` |
| the pointer comes over something | `ui/hover` |
| a list or a page turns | `ui/switch` |
| a window opens | `ui/drawer_open` |
| a window closes | `ui/drawer_close` |
| a message | `ui/message` |
| a skill is learned | `ui/skill` |
| a paper is stamped | `ui/stamp` |
| a pile is divided | `ui/print` |
| a thing is put down | `drop/thing` |
| something is put on | `ui/equip_cloth` |
| 04:10 begins | `world/eleven_on` |
| 04:10 is over | `world/eleven_off` |
| a rat runs | `rat/scurry` |
| a rat squeaks | `rat/squeak` |
| a crow calls | `crow/call` |
| a crow flies up | `crow/wings` |
| one passes from one map into another | `world/gate` |
| one eats | `use/eat` |
| one drinks | `use/drink` |
| a bandage or a salve | `wound_bound` (cloth/move, cloth/tape) |
| a dose from the clinic | `injector/heal` |
| metal is picked up | `pick/metal` |
| cloth, food or a plant is picked up | `pick/cloth` |
| glass is picked up | `pick/glass` |
| paper is picked up | `pick/paper` |
| wood is picked up | `pick/wood` |
| a liquid is picked up | `pick/liquid` |
| work at a wreck, a lamp, a sign, a rack | `gather/pry` |
| work at slag, a seam, a burnt car | `gather/dig` |
| work at reeds, luggage, plants, plastic | `gather/cut` |
| work at glass | `gather/glass` |
| work in water | `gather/water` |
| a crow pecks | `crow/peck` |
| burn begins on oneself | `feel/burn` (flame/ignite) |
| bleed begins on oneself | `feel/bleed` (human/breath, cloth/move) |
| poison begins on oneself | `feel/poison` (human/breath, player/heartbeat) |
| chill begins on oneself | `feel/chill` (human/breath, step/snow) |
| slow begins on oneself | `feel/slow` (human/breath, step/water) |
| root begins on oneself | `feel/root` (world/creak, cloth/move) |
| stun begins on oneself | `feel/stun` (loop/phone_booth, hit/flesh) |
| shocked begins on oneself | `feel/shocked` (shock/arc) |
| weak begins on oneself | `feel/weak` (human/breath) |
| exposed begins on oneself | `feel/exposed` (craft/screws, cloth/move) |
| silence begins on oneself | `feel/silence` (loop/phone_booth) |
| marked begins on oneself | `feel/marked` (underwriter/click, player/heartbeat) |
| dark begins on oneself | `feel/dark` (human/breath) |
| work at the workbench | `craft/workbench` |
| work at the stove | `craft/stove` |
| work at the furnace | `craft/furnace` |
| work at the anvil | `craft/anvil` |
| work at the still | `craft/still` |
| work at the loom | `craft/loom` |
| work at the cold bench | `craft/cold_bench` |
| work at the fine bench | `craft/bench_fine` |

## Skills

| Class | Skill | Sound |
| --- | --- | --- |
| breaker | Swing | `swing_heavy` (swing/heavy) |
| breaker | Drop Hammer | `hammer_drop` (hit/stone, swing/sledge, shield/slam) |
| breaker | Faultline | `ground_crack` (hit/stone, blast/small, gather/dig) |
| breaker | Scar Tissue | – |
| breaker | Red Line | `red_line` (human/effort, player/heartbeat) |
| breaker | Dead Weight | – |
| breaker | Demolition | `demolition` (swing/sledge, cloth/roll, human/effort) |
| breaker | Through the Wall | – |
| breaker | Too Stubborn | – |
| breaker | Load Bearing | `shock_rings` (hit/stone, blast/small) |
| breaker | Controlled Collapse | `collapse` (blast/large, hit/stone, world/settle, gather/dig) |
| burner | Pilot Light | `flame_short` (flame/burst) |
| burner | Spill | `jar_fire` (hit/glass, flame/ignite, swing/light) |
| burner | Marsh Gas | `gas_hiss` (gas/bottle, gas/spray) |
| burner | Thick Gloves | – |
| burner | Open Valve | `flame_long` (flame/ignite, loop/flame) |
| burner | Rich Mixture | – |
| burner | Backdraft | `backdraft` (flame/burst, blast/small, gas/spray) |
| burner | Residue | – |
| burner | Reserve Tank | – |
| burner | Chemical Rain | `acid_rain` (gas/spray, gas/bottle, loop/gas) |
| burner | Flashover | `flashover` (blast/large, flame/burst, flame/ignite) |
|  | Roll | `roll` (cloth/roll) |
| fitter | Wrench | `fitter_strike` (swing/light, hit/metal) |
| fitter | Torch | `fitter_torch` (loop/flame, loop/gas, flame/ignite) |
| fitter | Careful Arms | – |
| fitter | Cable Snare | `fitter_snare` (shock/arc, swing/light, trap/set, world/cable) |
| fitter | Tape | `fitter_tape` (cloth/tape, cloth/move) |
| fitter | Second Look | – |
| fitter | Four Screws | `fitter_strip` (craft/screws, hit/metal) |
| lookout | Shot | `lookout_shot` (gun/rifle) |
| lookout | That One | `lookout_mark` (ui/relay, underwriter/click) |
| lookout | Runner's Legs | – |
| lookout | Behind You | `lookout_warn` (hand/call) |
| lookout | Road Flare | `lookout_flare` (flame/ignite, loop/gas, gun/pistol, loop/flame) |
| lookout | Long Lens | – |
| lookout | Covering Fire | `lookout_cover` (gun/rifle) |
| medic | Dose | `dart` (injector/shot) |
| medic | Same Bottle | `bottle` (gas/bottle, swing/light) |
| medic | House Call | `needle` (injector/heal) |
| medic | Clean Hands | – |
| medic | Side Effects | `vial_burst` (gas/bottle, hit/glass, gas/spray) |
| medic | Tolerance | – |
| medic | Adrenaline | `adrenaline` (injector/heal, player/heartbeat) |
| medic | Concentrate | – |
| medic | Cold Chain | – |
| medic | Quarantine | `quarantine` (shield/raise, gas/spray, trap/set) |
| medic | Not Yet | `defibrillator` (shock/arc, shock/hit, player/heartbeat, player/rise) |
| operator | Ping | `ping` (gun/pistol, terminal/hack) |
| operator | Arc | `arc` (shock/arc) |
| operator | Spare Drone | `drone_call` (terminal/hack, carrier/chime) |
| operator | Clean Contacts | – |
| operator | Override | `override` (terminal/hack, ui/relay, terminal/jam) |
| operator | Spare Cells | – |
| operator | Jammer | `jammer` (terminal/jam) |
| operator | Short Circuit | – |
| operator | Shielded Case | – |
| operator | Live Wire | `live_wire` (shock/arc, loop/arc) |
| operator | Grid Down | `grid_down` (blast/large, shock/arc, machine/hurt, ui/relay) |
| outrider | Round | `rifle_shot` (gun/rifle) |
| outrider | Chalk | `rifle_mark` (gun/rifle, ui/stamp) |
| outrider | Jaw Trap | `trap_set` (trap/set) |
| outrider | Steady Hands | – |
| outrider | Long Round | `rifle_long` (gun/rifle, gun/reload) |
| outrider | Light Feet | – |
| outrider | Fall Back | `flashbang` (blast/small, cloth/roll) |
| outrider | Hollow Points | – |
| outrider | Night Eyes | – |
| outrider | Suppression | `rifle_volley` (gun/rifle) |
| outrider | Beaten Zone | `rifle_rain` (gun/rifle, gun/ricochet) |
| porter | Set Down | `porter_strike` (swing/heavy, machine/servo) |
| porter | Make Way | `porter_shove` (body/fall, hand/step, machine/servo) |
| porter | Pack Frame | – |
| porter | Lock Knees | `porter_brace` (ui/relay, shield/raise) |
| porter | Reversing Horn | `porter_horn` (van/horn) |
| porter | Thick Legs | – |
| porter | Mind the Load | `porter_stand` (shield/raise, hand/step, hand/wake) |
| warden | Beat | `swing_blunt` (swing/heavy) |
| warden | Car Door | `door_ram` (shield/block, human/effort, cloth/move) |
| warden | Tow Line | `tow_line` (shield/raise, machine/servo, world/cable) |
| warden | Bolted On | – |
| warden | Curbstone | `slam` (shield/slam) |
| warden | Good Footing | – |
| warden | Hold the Door | `hold_door` (shield/raise, shield/block) |
| warden | Shift Work | – |
| warden | Paid in Full | – |
| warden | Road Block | `road_block` (shield/raise, hit/metal, trap/set) |
| warden | Last Lamp On | `grid_drop` (shield/slam, blast/small, shock/arc, ui/relay) |

## Creatures

### Splice

calm: `world/cable`; notices: `splice_notice` (world/cable, shock/arc); steps: –; is hurt: `hit/metal`; dies: `cable/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| splice_lash | `warn/splice_lash` (cable/drag) | 0.6 | `cable_lash` (cable/lash) |
| splice_arc | `warn/splice_arc` (machine/hum) | 0.9 | `arc_jump` (shock/arc, shock/hit) |
| splice_pull | `warn/splice_pull` (cable/drag, world/cable) | 0.75 | `cable_throw` (cable/lash, world/cable) |

### The Final Adjuster

calm: `machine/servo`; notices: `loss_notice` (underwriter/click); steps: `step/heavy`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| lossadjuster_burst | `warn/lossadjuster_burst` (machine/charge) | 0.7 | `strobe_shot` (gun/pistol) |
| lossadjuster_stamp | `warn/lossadjuster_stamp` (machine/windup) | 0.75 | `stamp_slam` (shield/slam, ui/stamp) |
| lossadjuster_writeoff | `warn/lossadjuster_writeoff` (machine/hum) | 1.2 | `writeoff` (blast/small, shock/hit, ui/stamp) |
| lossadjuster_claim | `warn/lossadjuster_claim` (machine/charge, underwriter/click) | 0.8 | `strobe_flag` (underwriter/strobe) |

### Cinderhound

calm: `step/paw`; notices: `dog/bark`; steps: `step/paw`; is hurt: `dog/hurt`; dies: `dog/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| cinderhound_bite | `warn/cinderhound_bite` (dog/snarl, loop/flame) | 0.45 | `bite_burn` (lamprey/bite, flame/burst) |
| cinderhound_run | `warn/cinderhound_run` (dog/growl, loop/flame) | 0.65 | `fire_run` (flame/ignite, dog/bark) |

### Compactor

calm: `machine/servo`; notices: `machine/alert`; steps: –; is hurt: `machine/hurt`; dies: `machine/die`; always: `loop/tracks`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| compactor_grab | `warn/compactor_grab` (machine/windup) | 0.85 | `jaw_close` (machine/claw, hit/metal) |
| compactor_squeeze | `warn/compactor_squeeze` (machine/hoist) | 1.3 | `hydraulic_press` (shield/slam, hit/metal, machine/windup, gas/spray) |
| compactor_bale | `warn/compactor_bale` (machine/scrape, machine/arm) | 0.9 | `scrap_throw` (swing/heavy, hit/metal, machine/die) |

### Raker

calm: `machine/servo`; notices: `machine/alert`; steps: `machine/leg`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| raker_swipe | `warn/raker_swipe` (machine/arm) | 0.5 | `arm_swipe` (swing/heavy, machine/servo, hit/metal) |
| raker_leap | `warn/raker_leap` (machine/windup, machine/leg) | 0.75 | `machine_leap` (machine/stomp, machine/servo) |
| raker_scrap | `warn/raker_scrap` (machine/scrape) | 0.65 | `scrap_throw` (swing/heavy, hit/metal, machine/die) |

### The Sorter

calm: `machine/servo`; notices: `machine/alert`; steps: `machine/stomp`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| foreman_claw | `warn/foreman_claw` (machine/hoist, world/clang) | 1.2 | `claw_slam` (machine/stomp, machine/claw, world/settle) |
| foreman_sweep | `warn/foreman_sweep` (machine/windup, machine/scrape) | 1.1 | `arm_sweep` (swing/sledge, machine/servo, machine/claw) |
| foreman_throw | `warn/foreman_throw` (machine/scrape) | 0.95 | `scrap_throw` (swing/heavy, hit/metal, machine/die) |

### Tote

calm: `machine/tote`; notices: `carrier/chime`; steps: –; is hurt: `hit/metal`; dies: `machine/burst`; always: `loop/conveyor`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| tote_bump | `warn/tote_bump` (machine/windup) | 0.45 | `plastic_bump` (drop/thing, machine/tote) |
| tote_burst | `warn/tote_burst` (tote/beep) | 0.8 | `battery_burst` (machine/burst) |

### Picker

calm: `machine/servo`; notices: `machine/alert`; steps: `machine/leg`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| picker_pick | `warn/picker_pick` (machine/arm) | 0.55 | `arm_stab` (swing/light, machine/servo) |
| picker_reach | `warn/picker_reach` (machine/arm, machine/tote) | 0.7 | `arm_reach` (swing/heavy, machine/servo) |
| picker_place | `warn/picker_place` (machine/windup, machine/arm) | 1 | `arm_slam` (machine/stomp, machine/claw) |

### Shift Lead

calm: `machine/servo`; notices: `machine/alert`; steps: `machine/stomp`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| shiftlead_baton | `warn/shiftlead_baton` (machine/arm, shock/hit) | 0.5 | `clamp_slam` (shield/block, machine/servo) |
| shiftlead_shelves | `warn/shiftlead_shelves` (machine/klaxon) | 1.2 | `shelves_move` (machine/windup, world/clang, loop/conveyor) |
| shiftlead_lights | `warn/shiftlead_lights` (machine/hum, world/relay_trip) | 0.8 | `breaker_off` (ui/relay, world/relay_trip) |
| shiftlead_totes | `warn/shiftlead_totes` (machine/tannoy) | 1 | `tote_call` (machine/tote, world/relay_trip) |

### Glass Stag

calm: `glass/chime`; notices: `deer/bark`; steps: `step/hoof`; is hurt: `glass/crack`; dies: `deer/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| glassdeer_antler | `warn/glassdeer_antler` (deer/snort) | 0.62 | `antler_swing` (swing/heavy, glass/chime) |
| glassdeer_charge | `warn/glassdeer_charge` (cattle/paw, deer/snort) | 0.85 | `hoof_charge` (step/hoof, glass/crack, deer/bark) |
| glassdeer_shed | `warn/glassdeer_shed` (glass/stress) | 0.85 | `glass_shed` (glass/shatter) |

### Bloomed

calm: `glass/breath`; notices: `glass/chime`; steps: `step/glass`; is hurt: `glass/crack`; dies: `glass/shatter`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| bloomed_hand | `warn/bloomed_hand` (glass/stress, human/effort) | 0.8 | `glass_hand` (glass/crack, glass/breath) |
| bloomed_bloom | `warn/bloomed_bloom` (glass/stress, glass/breath) | 0.9 | `spore_breath` (glass/breath, gas/spray) |
| bloomed_burst | `warn/bloomed_burst` (glass/stress) | 1.1 | `glass_crack` (glass/shatter, glass/crack) |

### Unlit

calm: `unlit/whisper`; notices: `unlit_notice` (human/breath, cloth/move); steps: `step/dirt`; is hurt: `human/hurt`; dies: `human/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| unlit_knife | `warn/unlit_knife` (blade/draw) | 0.6 | `knife` (swing/knife, cloth/move) |
| unlit_snuff | `warn/unlit_snuff` (loop/tube, unlit/whisper) | 0.8 | `lamp_out` (ui/relay, unlit/whisper) |
| unlit_step | `warn/unlit_step` (loop/tube, cloth/move) | 0.6 | `cloth_vanish` (cloth/move, unlit/whisper) |

### The Orchard

calm: `glass/breath`; notices: `orchard_notice` (glass/chime, glass/groan); steps: –; is hurt: `glass/crack`; dies: `glass/shatter`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| orchard_roots | `warn/orchard_roots` (glass/groan, hit/stone) | 1 | `root_crack` (hit/stone, glass/crack, gather/pry) |
| orchard_limb | `warn/orchard_limb` (glass/groan) | 1.1 | `branch_slam` (glass/shatter, shield/slam, gather/pry) |
| orchard_pollen | `warn/orchard_pollen` (loop/gas, glass/breath) | 0.9 | `spore_cloud` (glass/breath, gas/spray, glass/chime) |

### Wader

calm: `wader_idle` (world/bubbles); notices: `diver/breath`; steps: `step/water`; is hurt: `human/hurt`; dies: `human/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| wader_hook | `warn/wader_hook` (chain/whirl) | 0.8 | `hook_line` (diver/hook, swing/heavy) |
| wader_knife | `warn/wader_knife` (blade/draw, diver/breath) | 0.62 | `knife_wet` (swing/knife, hit/flesh) |
| wader_valve | `warn/wader_valve` (valve/turn) | 0.8 | `valve_vent` (gas/spray, water/burst, diver/breath) |

### Lamprey

calm: `lamprey/crawl`; notices: `lamprey/notice`; steps: `lamprey/crawl`; is hurt: `hit/metal`; dies: `lamprey/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| lamprey_bore | `warn/lamprey_bore` (lamprey/spin) | 0.5 | `drill_bore` (lamprey/bite, machine/servo) |
| lamprey_latch | `warn/lamprey_latch` (water/draw) | 0.6 | `splash_latch` (lamprey/bite, water/burst) |

### Attendant

calm: `attendant/mumble`; notices: `attendant/greet`; steps: `step/asphalt`; is hurt: `human/hurt`; dies: `human/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| attendant_script | `warn/attendant_script` (phone/ring) | 1 | `script` (attendant/script) |
| attendant_hold | `warn/attendant_hold` (pick/metal, loop/phone_booth) | 0.8 | `hold_music` (attendant/hold) |
| attendant_next | `warn/attendant_next` (attendant/gong) | 1.8 | `call_next` (attendant/greet, attendant/script) |
| attendant_ticket | `warn/attendant_ticket` (paper/unfold) | 0.5 | `paper_shove` (ui/print, cloth/move, human/effort) |

### Pump Six

calm: `machine/servo`; notices: `machine/alert`; steps: `machine/stomp`; is hurt: `machine/hurt`; dies: `machine/die`; always: `loop/pump`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| pumpsix_stomp | `warn/pumpsix_stomp` (machine/hoist) | 1 | `water_stomp` (water/burst, machine/stomp) |
| pumpsix_jet | `warn/pumpsix_jet` (steam/build) | 1.2 | `water_jet` (water/burst, gas/spray, loop/water) |
| pumpsix_flood | `warn/pumpsix_flood` (water/draw) | 1 | `water_rise` (water/burst, loop/pump, loop/water) |

### Stray

calm: `step/paw`; notices: `dog/bark`; steps: `step/paw`; is hurt: `dog/hurt`; dies: `dog/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| stray_bite | `warn/stray_bite` (dog/snarl) | 0.45 | `bite` (lamprey/bite, dog/bark) |
| stray_lunge | `warn/stray_lunge` (dog/snarl, step/paw) | 0.65 | `bite_lunge` (dog/bark, lamprey/bite, cloth/move) |
| stray_growl | `warn/stray_growl` (dog/growl) | 1.2 | `growl` (step/paw) |

### Courier

calm: `machine/servo`; notices: `carrier/chime`; steps: –; is hurt: `machine/hurt`; dies: `machine/die`; always: `loop/rotor`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| courier_drop | `warn/courier_drop` (carrier/scan, loop/rotor) | 1.1 | `chime_drop` (hit/metal, hit/stone, carrier/chime) |
| courier_rotor | `warn/courier_rotor` (loop/rotor) | 0.5 | `rotor_clip` (hit/metal, swing/light) |

### Collector

calm: `human/breath`; notices: `human/shout`; steps: `step/dirt`; is hurt: `human/hurt`; dies: `human/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| collector_pipe | `warn/collector_pipe` (metal/drag, cloth/move) | 0.5 | `pipe_swing` (swing/heavy, hit/metal) |
| collector_knee | `warn/collector_knee` (metal/drag, human/effort) | 0.85 | `pipe_heavy` (swing/sledge, human/effort) |
| collector_serve | `warn/collector_serve` (paper/unfold) | 1.2 | `paper_read` (ui/stamp, ui/page) |

### Lienman

calm: `human/breath`; notices: `human/shout`; steps: `step/dirt`; is hurt: `human/hurt`; dies: `human/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| lienman_nail | `warn/lienman_nail` (gun/prime) | 0.6 | `nail_shot` (gun/nail) |
| lienman_burst | `warn/lienman_burst` (gun/prime) | 0.95 | `nail_burst` (gun/nail) |
| lienman_boot | `warn/lienman_boot` (human/effort) | 0.45 | `kick` (swing/heavy, body/fall, human/effort) |

### Route 9

calm: `carrier/chime`; notices: `van/horn`; steps: –; is hurt: `machine/hurt`; dies: `machine/die`; always: `loop/van`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| van_charge | `warn/van_charge` (van/rev) | 1.15 | `van_charge` (van/engine, shield/slam, machine/stomp) |
| van_parcels | `warn/van_parcels` (metal/drag, drop/thing) | 0.9 | `boxes_thrown` (drop/thing, van/door) |
| van_reverse | `warn/van_reverse` (van/beep, van/rev) | 1 | `reverse_beep` (van/engine, gas/spray) |
| van_door | `warn/van_door` (pick/metal, world/relay_trip) | 0.6 | `van_doors` (van/door, shield/slam) |

### Tracker

calm: `mirror/turn`; notices: `machine/alert`; steps: `machine/stomp`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| tracker_line | `warn/tracker_line` (mirror/focus) | 1.1 | `mirror_beam` (loop/beam, mirror/turn) |
| tracker_glint | `warn/tracker_glint` (machine/charge) | 0.6 | `mirror_flash` (underwriter/strobe, glass/chime) |
| tracker_leg | `warn/tracker_leg` (machine/arm) | 0.7 | `metal_stomp` (machine/stomp) |

### Bleached

calm: `cattle/low`; notices: `cattle/low`; steps: `step/hoof`; is hurt: `cattle_hurt` (cattle/low, hit/flesh); dies: `cattle/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| bleached_gore | `warn/bleached_gore` (cattle/snort) | 0.55 | `horn_hit` (hit/flesh, cattle/snort, body/fall) |
| bleached_stampede | `warn/bleached_stampede` (cattle/paw, cattle/low) | 0.9 | `stampede` (step/hoof, cattle/low) |

### Adjuster

calm: `machine/servo`; notices: `underwriter/click`; steps: `machine/stomp`; is hurt: `machine/hurt`; dies: `machine/die`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| adjuster_burst | `warn/adjuster_burst` (machine/charge) | 0.7 | `strobe_shot` (gun/pistol) |
| adjuster_flag | `warn/adjuster_flag` (machine/charge, underwriter/click) | 0.6 | `strobe_flag` (underwriter/strobe) |
| adjuster_step | `warn/adjuster_step` (machine/arm, gas/spray) | 0.5 | `plate_burst` (shield/block, underwriter/click, gas/spray) |
| adjuster_total | `warn/adjuster_total` (underwriter/aim) | 1.4 | `aimed_shot` (gun/rifle, blast/small) |

### Noon

calm: `mirror/turn`; notices: `machine/alert`; steps: `machine/stomp`; is hurt: `machine/hurt`; dies: `machine/die`; always: `loop/mirror`

| Skill | Warning | Seconds | Blow |
| --- | --- | --- | --- |
| noon_focus | `warn/noon_focus` (mirror/focus) | 1.3 | `sun_focus` (loop/beam, mirror/turn, flame/ignite) |
| noon_sweep | `warn/noon_sweep` (mirror/focus, mirror/turn) | 1.4 | `mirror_sweep` (loop/beam, mirror/turn) |
| noon_glare | `warn/noon_glare` (mirror/focus, loop/beam) | 1 | `heat_glare` (flame/ignite, loop/beam) |
