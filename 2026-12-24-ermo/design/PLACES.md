# Ermo: named places

Every name below is a `Place` in the map: `{"name", "label", "area": [x, y, w, h]}`.
Quests point at them, so the names are fixed. Maps may add more.

- `walk` places end a step when someone steps in. Make them 6 to 12 m wide, across the way there.
- `touch` places are used with `E`. Make them 3 to 5 m wide around the thing, with free ground beside it.
- `listen` places hold several people at 04:10. Make them at least 8 × 8 m.
- `label` is shown when one walks in. An empty label in this table means no text.
- People marked **safe** stand in the open: give them a `safe` rectangle of at least 10 × 10 m,
  a lamp, and 15 m to the nearest spawn.

## Halfway

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `generator` | The generator | touch | `generator_hall`. Heart of the hold, near the middle. Ines |
| `fuel_drums` | | touch | Drums under a tarp, 15 to 25 m from `generator`, with a clear way between |
| `radio_shack` | The night radio | listen | `radio_shack` with its mast, on the high side of the map. Teo |
| `market` | The market | walk | The stalls. Dov at the first one |
| `exchange` | The Assay | walk | `exchange_counter`. Odile. One step from the market |
| `forge` | Bram's | walk | `furnace`, `anvil_bench`, `workbench`. Bram |
| `pillar_four` | Pillar Four | touch | A `deck_pillar` beside the forge, with chalk marks |
| `clinic` | The clinic | walk | `clinic_tent`. Pell |
| `clinic_fridge` | | touch | Inside or behind the tent: a pale square on the ground where a battery stood. The refrigerator beside it is still there, with its door shut |
| `kitchen` | The kitchen | walk | `cooking_stove`, benches, `notice_board`. Nkechi |
| `lockers` | The lockers | walk | `stash_lockers`. Petra |
| `lamp_market` | | touch | A lamp at the edge of the market. Wick stands by it |
| `lamp_gate` | | touch | A lamp beside the gate to the Verge |
| `lamp_ramp` | | touch | A lamp on the way to Low Water |
| `cable_cut` | | touch | A quiet corner behind the containers, 20 m from any lamp. A cable on the ground |
| `east_gate` | | walk | Inside `gate_halfway`, toward the Verge. Joss |
| `south_ramp` | | walk | Inside the way to Low Water |

People: `ines` generator, `teo` radio_shack, `odile` exchange, `bram` forge, `dov` market,
`wick` lamp_market, `pell` clinic, `petra` lockers, `nkechi` kitchen, `joss` east_gate.
New characters start about 12 m from Ines, in sight of her.

## The Verge

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `service_road` | The service road | walk | 25 m in from Halfway |
| `water_valve` | The lawns | touch | A `manhole` or pump among `sprinkler`s, 35 to 50 m from Halfway. Strays around it |
| `dog_house` | Number 12 | touch | Burned house with a `mailbox` and a `landing_mark` before the door. Couriers above it |
| `depot` | Parcel depot | touch | `depot_locker` under an amber light, two `drone_pad`. Middle of the map |
| `route9_school` | The school stop | walk | A bus stop on the road, `swing_set`. Second point of the van's route |
| `route9_turn` | End of the route | touch | A burned cul-de-sac with room for a fight 25 m across. The `van` boss lives here |
| `speaker_pole` | | touch | A `speaker_pole` alone in a field |
| `greenhouse` | The greenhouse | touch | `greenhouse` with something still growing |
| `filling_station` | The gas station | walk | `gas_station`. Camp of the Collectors: `collector` and `lienman` |
| `water_tower` | The water tower | walk | `water_tower`, seen from far |
| `cinder_road` | | walk | 20 m before the way to Cinder. The first ash |

Raw things of the Verge near `service_road`, within reach of a first-level character.

## Cinder

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `pickers_row` | Pickers' Row | walk | `picker_hut`s, a lamp, 20 to 30 m from the Verge. Marisol, **safe** |
| `impound` | The impound | touch | A fenced yard with tagged goods, `picker_hut` with a folding table. Hollis, **safe**, 30 m or more from the row |
| `fridge_row` | A row of refrigerators | touch | `appliances` in a straight, tidy line, doors open, the battery gone from the foot of each |
| `drum_yard` | The drum yard | touch | `drums`, chemical colors, `gas_vent` |
| `weighbridge` | The truck scale | walk | On the main road. Compactors near it |
| `sorter_pit` | The sorting floor | touch | Arena 30 m across among the largest heaps. The `foreman` boss |
| `sorter_shelf` | | touch | Shelf with a green light at the edge of the sorting floor. The last step of "Sorted" |
| `pass_chain` | The pass | walk | Before the way to the Glasswood. A chain across it |

## Low Water

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `bus_bridge` | The buses | walk | Bus roofs and boards over the deep part, on the way from Halfway |
| `call_centre` | Customer care, 2nd floor | walk | Dry floor or terrace of an `office` with a lamp. Sixty-One, **safe** |
| `dispatch_board` | | touch | A lit board behind glass near a loading ramp. Attendants sit before it |
| `dive_rope` | The dive rope | touch | `raft` or `boat` with a rope going down. Oren, **safe** |
| `cafe` | A café | touch | `kiosk` with tables under water and one chair above it |
| `basement_two` | Basement Two | touch | `subway_entrance` or stairs going down into green light |
| `pump_yard` | Pump Six | touch | Arena 30 m across, `pump_unit`, `pipe_run`. The `pumpsix` boss |
| `intake` | The intake | walk | A basin under the pipes, `pump_unit`, lampreys. North-east of the pump yard |
| `tether_road` | | walk | 20 m before the way to Tether |

## Fulfillment 9

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `receiving` | Receiving | walk | First hall in from Cinder, `dock_door`, `pallet`s |
| `returns_desk` | Returns | touch | `control_booth` or a counter with a lamp. The Returns attendant, **safe** |
| `lane_nine` | Lane 9 | touch | A lane between racks with parcels on the floor. Pickers |
| `cooler_hall` | The cold hall | touch | `cooler_unit`s in rows, charged batteries on pallets, thick vapor |
| `shift_floor` | The floor | walk | Arena 28 m across. The `shiftlead` boss, between the entrance and the cold hall |
| `loading_door` | Dock 4 | touch | `loading_door`, 10 m before the way to Tether. The Dock attendant, **safe** |
| `sorting` | Sorting | walk | Belts |
| `charging` | Charging | walk | Rows of bays where machines stood to charge |
| `packing` | Packing | walk | Belts, and a barricade where the last shift made a stand |
| `canteen` | The break room | walk | Tables and lockers |
| `control` | Control | walk | Booths over the halls |

## Tether

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `harbour_office` | The harbor office | walk | `harbour_office`. Pilar |
| `cold_shop` | Pyle, Cold Work | walk | `cold_bench`, `workbench`. Sun-hee |
| `row_e` | Row E | touch | A closed `container` at the end of a long street of stacks. Amber lamps, hum |
| `container_open` | E-0001 | touch | `container_open`, near `row_e`, lit from inside. Mirela sits on a crate before it |
| `intake` | The Intake | walk | A cleared yard with a table, blankets, `lamp`. Lio. Beside `container_open` or the lockers |
| `market` | The hull market | walk | `tarp_market`, exchange counter. Benno, Ama |
| `still` | The still | walk | `still`, `barrels_blue`. Rurik |
| `loom` | The net loft | walk | `loom`, `nets` |
| `kitchen` | | walk | `cooking_stove` in a hull |
| `warm_wall` | The warm wall | touch | A hull house built against the back of a container stack, laundry drying on the hot air, a pipe cut open beside a small bed |
| `breakers` | Ships, by weight | walk | Scrap heaps, a work lamp, an anvil. Hulls that nobody lives in are cut up here |
| `sea_rail` | The sea rail | touch | A railing over fog. Farthest corner of the hold |

People: `pilar` harbour_office, `sunhee` cold_shop, `mirela` container_open, `benno` market,
`ama` market, `rurik` still, `lio` intake.

## The White

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `truck_stop` | The last truck | walk | `truck_salt`, 30 m in from Tether |
| `claims_post` | A steel post | touch | `survey_pole` with a white strobe and papers. Adjusters near it |
| `herder_camp` | The herder's camp | walk | Tent, `cow_salt`. Tomas, **safe** |
| `brine_pans` | The brine pans | touch | `brine_pool`s, `pump_jack` |
| `pole_one`, `pole_two`, `pole_three` | | touch | Three `survey_pole`s far from one another |
| `mirror_tower` | Noon | touch | `mirror_tower_base`, arena 34 m across, mirrors all around. The `noon` boss |
| `relay_road` | | walk | 20 m before the way to Saint Relay |

## Saint Relay

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `great_dish` | The great dish | listen | `dish_great`. Anselm |
| `dish_salt` | | touch | A `dish` on the side of the White |
| `dish_ridge` | | touch | A `dish` on the highest ground |
| `dish_glass` | | touch | A `dish` on the side of the Glasswood |
| `infirmary` | The infirmary | walk | `relay_house` with a lit door. Yusra |
| `fine_bench` | The fine bench | walk | `bench_fine`, `workbench`. Fenn |
| `rag_lines` | The rag lines | touch | `cable_rags` between posts, `shrine_of_radios`. Marguerite |
| `exchange` | The Assay | walk | Exchange counter. Oksana |
| `hearth` | The hearth | walk | `hearth_oil`, `cooking_stove`, benches |

People: `anselm` great_dish, `yusra` infirmary, `fenn` fine_bench, `marguerite` rag_lines, `oksana` exchange.

## Glasswood

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `ambulance` | An ambulance | touch | `ambulance` on the road in, doors open |
| `clinic` | Deferral, Clinic One | walk | `clinic_ruin`s |
| `front_desk` | The front desk | touch | Inside the clinic. A desk, a cabinet |
| `ward` | The ward | touch | `clinic_bed`s, `sleeper_glass`. Bloomed |
| `orchard` | The Orchard | touch | Arena 30 m across, around one tree. The `orchard` boss |
| `dark_camp` | A camp without a fire | walk | Bedrolls, no lamp at all. Ilse, **safe**. Near the pass to Cinder |
| `dark_mile` | The dark mile | walk | A long stretch before the Choir with `unlit` |
| `choir_gate` | | walk | 15 m before the way to the Choir |

## The Choir

| Place | Label | Use | What is there, near what |
| --- | --- | --- | --- |
| `ticket_hall` | Please take a number | touch | First hall: `pew_chairs` in rows, a lamp. The Clerk, **safe** |
| `cold_aisle` | The cold aisle | walk | Long aisle between `server_rack`s, splices |
| `file_room` | Closed files | touch | Side hall with cabinets or fallen racks. Adjusters |
| `nave` | The nave | walk | Arena 34 m across, `choir_pillar`s, `light_shaft`. The `lossadjuster` boss |
| `terminal` | The last terminal | touch | `terminal_last`, `altar_screen`, behind the nave. The Operator of Record (`carrier`), **safe** |
| `pews` | The pews | walk | More rows of chairs |
| `cloister` | The cloister | walk | A square walk between racks |
| `organ` | The organ | walk | Pipes and ducts along a wall |
| `crypts` | Under the floor | walk | The way down |
| `crypt_phones` | The switchboard | walk | A shrine of phones |
| `crypt_vigil` | Still on hold | walk | A ring of candles around phones |
| `crypt_hole` | A hole in the ceiling | walk | Daylight, rubble, fallen chairs |
| `crypt_sump` | The sump | walk | A cooling tower that leaks |
| `crypt_camp` | Three beds | walk | Three beds, a candle, moss |
| `crypt_root` | The other end of the pillar | walk | A pillar of the nave comes down through the ceiling |

## People in the open

`marisol` pickers_row, `hollis` impound, `sixtyone` call_centre, `oren` dive_rope, `returns` returns_desk,
`dock` loading_door, `tomas` herder_camp, `ilse` dark_camp, `clerk` ticket_hall, `carrier` terminal.

## Flags that open ways

| Flag | Set by |
| --- | --- |
| `cold_door` | The Dock attendant, at the end of the quest `a2_dock`, and for a hand from level 18 |
| `pass_open` | Ilse, the first time one speaks with her |

## People who come later

They have a `when` in their file, so that each player meets them at the right time. The maps
always place them.

| Person | Map | Where |
| --- | --- | --- |
| `mirela` | `tether` | `container_open`, on a crate |
| `halloran` | `tether` | `intake`, two meters from Lio |
| `nineteen` | `halfway` | `kitchen`, at the end of the line |

## People without a part

Halfway has `hw_settler_1` to `hw_settler_14`, Tether `th_settler_1` to `th_settler_17` and Saint Relay
`sr_settler_1` to `sr_settler_7`.

| Id | Where |
| --- | --- |
| `hw_settler_1` | In the line at the stove |
| `hw_settler_2` | Eating on a bench by the kitchen |
| `hw_settler_3`, `hw_settler_4` | At the barrel fire by the market |
| `hw_settler_5` | Buying at a stall |
| `hw_settler_6` | Behind a stall of tins |
| `hw_settler_7` | Behind a stall of wire and lamps |
| `hw_settler_8` | By the crates |
| `hw_settler_9` | Guard inside the east gate |
| `hw_settler_10` | Guard at the south ramp |
| `hw_settler_11` | Hanging laundry between the container homes |
| `hw_settler_12` | Outside the clinic |
| `hw_settler_13` | On the steps of the generator |
| `hw_settler_14` | Asleep beside `cable_cut`, out of every light |
| `th_settler_1` | Guard at the way in from Low Water |
| `th_settler_2` | Mending a net at the loft |
| `th_settler_3` | At the back of the containers, by `warm_wall` |
| `th_settler_4` | Fishing over the `sea_rail`, into fog |
| `th_settler_5` | Rolling a barrel near the `still` |
| `th_settler_6` | Eating in the `kitchen` |
| `th_settler_7` | Buying at the hull market |
| `th_settler_8` | On watch on the quay, by the fire near the fallen crane |
| `th_settler_9` | Beside `th_settler_8`, at the sofa, facing the pier |
| `th_settler_10` | Behind the food counter, stern side of the market |
| `th_settler_11` | On a stool at that counter, an empty stool with a full bowl next to him |
| `th_settler_12` | Her stall of coats and curtains cut from sails |
| `th_settler_13` | At the fire bench at the south edge of the market, by a loaded handcart: cable, pumps, a door |
| `th_settler_14` | Guard at the way in from the north, under the lamp. There is paint on the road before her |
| `th_settler_15` | In the breakers' yard, "Ships, by weight", east of the market |
| `th_settler_16` | A porter with a crate, between the office and the market |
| `th_settler_17` | At the Intake, a few steps from `halloran`, facing whoever comes from the street |
| `sr_settler_1` | Sweeping ash from the stair |
| `sr_settler_2` | At the `hearth` |
| `sr_settler_3` | Listening with headphones near `great_dish` |
| `sr_settler_4` | Guard on the side of the White |
| `sr_settler_5` | Patient outside the `infirmary` |
| `sr_settler_6` | Carrying oil to the beacon |
| `sr_settler_7` | Selling stew and lamps at the two stalls, facing the viewer |
