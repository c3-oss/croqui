# Ermo: voices without a face

Everything in the game that speaks or can be read and is not a conversation. One row is one text.
`{name}` is the player's character. Lines hold at most 160 characters. Texts are for the English
interface as they stand.

The game reads *Things to read* from `content/notes.json` and everything else from `content/voices.json`. A
change goes into both files. The signs in Low Water are for whoever draws the pictures.

## 04:10

Every speaker clicks on for eleven seconds. What a player hears depends on that player's story. The
first row that holds is the one that plays; in the rows marked *silence* there is only the click, the
hiss and the click.

| When | Voice |
| --- | --- |
| `a4_sign` waits at step 2, `signature` is 1 | One consignment. Delivered. Signed for by the Assay. Thank you for your patience. |
| `a4_sign` waits at step 2, `signature` is 2 | One consignment. Delivered. Signed for by four parties. Thank you for your patience. |
| `a4_sign` waits at step 2, `signature` is 3 | One consignment. Delivered. Signed for by {name}. Thank you for your patience. |
| `a4_sign` is done, `signature` is 3 | Good morning, {name}. Four point zero degrees. Most of them are still asleep. Nothing to report. |
| `a4_sign` is done | *silence* |
| `a3_dish` waits at step 5, `signed_for` is 1 | Thank you for holding. {name}, we have your signature on file. Were you satisfied with the service? |
| `a3_dish` waits at step 5, `signed_for` is 2 | Thank you for holding. Is this E. Halloran? We are so pleased. Is there anyone with you? |
| `a3_dish` waits at step 5 | Thank you for holding. We have a photograph of you. We would like to hear your side. |
| `a3_dish` is done | Inbound. One consignment. Alternative signatory expected, in person, at Dispatch. We will hold. |
| `p5_dark` is done | Inbound. One consignment. Refrigerated. Forty thousand units. Consignee absent. Signature required. We will try again tomorrow. |
| else | *silence* |

The phone booth in Halfway lights up with the speakers. The note in it, `halfway_phone`, is about that.

## What one finds with `E`

Shown when a `touch` step ends, in the log or over the place.

| Quest and step | Text |
| --- | --- |
| `p1_lift` 0 | The can holds four cups. Someone has scratched the level of each on the outside, and initials beside the third. |
| `p1_lift` 1 | It swallows twice and evens out. Over your head, one lamp after another stops flickering. |
| `p2_lawns` 2 | Three turns to the left. A collar hangs on the valve. Red, once. Under the lawn a pipe knocks, away toward Halfway. The grass here is still cut short, by teeth. |
| `p5_dark` 1 | Nothing wrong with the lamp. There's no current in it. |
| `p5_dark` 2 | Same here. Two beds on the ground, off to one side, and a candle. Folded into one of them is a blanket no bigger than a towel. |
| `p5_dark` 3 | Cut clean through, one stroke. The live end is wrapped in a strip of blanket and tied with a bow. |
| `a1_parts` 2 | PLEASE STATE NAME OF RECIPIENT. The door opens before you have quite finished. THANK YOU. HAVE A PLEASANT EVENING. |
| `a1_lien` 5 | Second shelf. Item 4,417. The tag says who pledged it: Hill Street Elementary, Science Club. |
| `a1_route` 4 | A clipboard on a string, under the visor. The pages are swollen with damp. The handwriting is a font. |
| `a2_receipt` 0 | A clean square on a dirty floor, beside the refrigerator. ONE BATTERY. CONDITION: FAIR. ONE SCRATCH (PRIOR). COLLECTED WITH THANKS. |
| `a2_receipt` 2 | White doors, all open, in a line as straight as a ruler. The battery is gone from the foot of every one. Someone's magnets are still on the third. |
| `a2_sorter` 2 | The shelf holds a battery with its light on, an accordion, and a child's drawing of a dog. You take the one. |
| `a2_knees` 3 | FROM DOCK 4, FULFILLMENT 9. TO ROW E, TETHER, UNTIL CALLED FOR. STATUS: PENDING SIGNATURE. The same line, all the way down. |
| `a2_pump` 1 | Twenty steps down, and dry. A steel door, a mop, a bucket. A hook with one umbrella. Behind the door, four thousand small drawers. |
| `a2_dock` 4 | Batteries, on pallets, farther back than the light goes. Every tag says SPARE. You can see your own breath. You'd forgotten that it did that. |
| `a2_hum` 1 | One note, very low, and four hundred others just beside it. The one by the gate is a little sharp. It's in your teeth before it's in your ears. |
| `a2_hum` 6 | The seal gives like a jar. Cold runs out over your feet. Inside there are bunks, and on the bunks there are people. |
| `a3_loss` 2 | CONSIGNMENT 0001. UNCLAIMED, FIVE YEARS. TO BE SWITCHED OFF. A photograph of the harbor, taken from far away, with a circle around it. |
| `a3_noon` 2 | You lift the chain off its wheel. Ten thousand mirrors go on turning, slower, and stop, each looking somewhere else. Up on the ridge the light goes out. |
| `a3_dish` 2 | It moves with a groan, and five years of ash slide off the rim. |
| `a3_dish` 3 | This one turns with a finger. Somebody has been oiling it. |
| `a3_dish` 4 | It sticks, and then it doesn't. In the ditch behind it a jackdaw's nest, made entirely of wire. |
| `a3_clinic` 1 | The radio is still asking for a unit at the north gate. The straps on the stretcher are buckled over nothing. |
| `a3_clinic` 3 | Green ledger. The visitor's chair is pushed back, as if for one minute. The coffee has set to glass in its cup. |
| `a3_orchard` 3 | You tie them where a branch forks. Bettany. Coyle. Fontaine. Haddad. The wind takes hold of the rest while you're still reading them. |
| `a4_number` 0 | 40,001. The paper is warm. |
| `a4_close` 1 | CONSIGNMENT 0001. FORTY THOUSAND UNITS. UNCLAIMED. Someone has penciled a question mark after that, and someone has erased it. |
| `w_subscription` 1 | BISCUIT. ADULT, LARGE BREED. PREPAID TO 03/2041. PLEASE LEAVE WITH NEIGHBOR IF OUT. |
| `w_pillar` 0 | A crack as long as your arm. Seven chalk marks, seven dates. The gaps between them are getting wider. |
| `w_lamps` 1 | The cell clicks home. The lamp thinks about it. |
| `w_lamps` 2 | The gate gets its shadow back. |
| `w_lamps` 3 | It buzzes. You hit it, not hard. Behind the containers somebody turns over. |
| `w_counting` 0 | "...eighty-eight. Eighty-nine. No looking. Ninety." |
| `w_boot` 1 | A shoe box, taped shut four times by four different people. RETURNED: ONLY NEEDED THE LEFT. |
| `w_drums` 0 | APPLES. KEEP UPRIGHT. The third has only a handprint on it, blue, with a very clear thumb. |
| `w_desk` 0 | ODILE RANFT, ASSAY, ROOM 4, BY THE WINDOW. 1 X DESK LAMP (GREEN). It's been wrapped as a gift. |
| `w_courtesy` 0 | You lean across him to reach it. The light over his seat goes out. The ones on the roof go on turning, red and blue, up the trees. |
| `w_rent` 0 | A pipe, sawn open, and a sock pulled over the end to make the air softer. A small bed, right in the cool of it. |
| `w_tip` 0 | Four cells, side by side, under ten centimeters of water. After a second, somewhere below the counter, a small green light. |
| `w_poles` 0 | SAINT RELAY. LIVES ASSURED: 62. |
| `w_poles` 1 | SAINT RELAY. LIVES ASSURED: 61. |
| `w_poles` 2 | SAINT RELAY. LIVES ASSURED: 60. The plate is new. The last one is lying in the salt behind it. |
| `w_rags` 2 | A double knot. It starts to move with all the others as soon as you let go. |

## Things to read

Lying about, each once. *Print* is how it looks: `paper`, `board`, `wall`, `screen`, `receipt` (white paper,
amber print, always warm), `underwriter` (card, nailed or stapled, a white strobe beside it), `attendant` or `sight`.
*Where* is for whoever draws the map. Words in parentheses are not on the thing itself, except Homeward's own
(PRIOR). A `sight` describes what one sees; nobody wrote it.

`halfway_signed_1` to `_3` are the end of the main story, one for each signature. `{name}` is the player's name, `{days}` the
days they have played, `{locker}` the name they gave the locker at the depot: their own, E. Halloran or nobody.

Four of them tell one story, in the order in which one meets them: `verge_mailbox_11`, `verge_mailbox_9`,
`tether_neighbors`, `relay_door`. Nobody mentions it in a conversation.

| Id | Print | Where | Text |
| --- | --- | --- | --- |
| `halfway_glove` | board | on the notice board by the kitchen | LOST, one glove, left. (Under it, in another hand:) FOUND, one glove, left. Come and see if it's yours. It isn't mine. |
| `halfway_chalk` | board | on the notice board, or pinned up at the forge | Whoever is taking the chalk from the forge, the pillar is not a joke. B.O. |
| `halfway_singing` | board | on the notice board | CHOIR PRACTICE CANCELED. We don't call it that anymore. SINGING, Tuesdays. |
| `halfway_name` | board | on the wall beside the Assay | NAME WANTED, one load, salt, 20 cells. (Under it, in another hand:) Ask what happened to the last one. (Under that:) I'm the last one. |
| `halfway_stairs` | paper | at the foot of a stair | Would whoever left the hold's hand standing on the stairs come and tell it that it's finished? I.C. |
| `halfway_locker` | paper | inside an open locker door | 1 coat. 1 photo. 1 key. What for? |
| `halfway_shoes` | paper | on the wall of shoes | (A slip in each pair, with the days it took.) 41. 112. Don't know. 67, with the dog. 230, the two of us. (In the same hand:) 231. |
| `halfway_work` | board | on the board marked WORK | WORK, paid the same day. Tins: Nkechi. Iron: Bram. Rags: Pell. Water: ask Ines. (Under it, in another hand:) She asks you. |
| `halfway_new` | board | on the board marked WORK | NEW HERE? Locker: Petra. Bleeding: Pell. Selling: Odile. Radio: Teo, by the mast, after dark. (Under it, in another hand:) It's always after dark. |
| `halfway_requests` | board | on the board by the radio shack | REQUESTS, one each. No weather. T. (Under it, in another hand:) Just say my name. (Under that, in eight more hands:) Same. |
| `halfway_phone` | wall | in the phone booth | (Scratched into the shelf under the phone:) TEN PAST FOUR. DON'T PICK UP. (Under it, smaller:) I did. It was me. |
| `halfway_cups` | sight | at the nine cups | Nine mugs, from DUSK to DAWN. Four stand upside down on the shelf, a stroke of chalk over each. The five on the rail are for the rest of the night. |
| `halfway_signed_1` | paper | on no map: it opens by itself when `a4_sign` ends and `signature` is 1 | Consignment 0001. Forty thousand, less 319. Signed for by the Assay, in {name}'s hand. (The stamp went through to the back. Beside it, in Mirela Voss's writing:) A woman with a scale. She counts everything. (Under that, in yours, what you had signed for before:) One radio valve, in the Verge, to {locker}. (And on a slip like the ones in the shoes, the days it took:) {days}. (The scale is in the window of the exchange, in Halfway. There's nothing on it.) |
| `halfway_signed_2` | paper | on no map: it opens by itself when `a4_sign` ends and `signature` is 2 | Consignment 0001. Forty thousand, less 319. Signed for by the holds, all of them, in {name}'s hand. (The stamp went through to the back. Beside it, in Mirela Voss's writing:) There wasn't much room. (Under that, in yours, what you had signed for before:) One radio valve, in the Verge, to {locker}. (And on a slip like the ones in the shoes, the days it took:) {days}. (There's a board by the Intake, in Tether, with four dates on it. The last one isn't crossed out.) |
| `halfway_signed_3` | paper | on no map: it opens by itself when `a4_sign` ends and `signature` is 3 | Consignment 0001. Forty thousand, less 319. Signed for by {name}. In the event of a problem, call {name}. (The stamp went through to the back. Beside it, in Mirela Voss's writing:) Stopped on the last letter. Valid. (Under that, in yours, what you had signed for before:) One radio valve, in the Verge, to {locker}. (And on a slip like the ones in the shoes, the days it took:) {days}. (There's one peg free on the wall of shoes, in the top row. Somebody has put a lamp under it.) |
| `verge_mailbox_11` | paper | in the mailbox of number 11, across the road from the dog house | Dear neighbor, your sprinklers have been on all night. Sorry to be that person. No. 9 |
| `verge_mailbox_9` | paper | in the mailbox of number 9, next to number 11 | Dear No. 9, I can't turn them off either. It says I'm not the account holder. No. 11 |
| `verge_doorframe` | sight | on a kitchen door frame that is still standing | Pencil marks up the door frame. Each has a name and a year. The highest is about a meter twenty. |
| `verge_fridge` | paper | on the door of a refrigerator in a house without a roof | Gone to my sister's. If the power's back, throw out the fish. |
| `verge_peaches` | paper | on an unopened can on a kitchen shelf, in a house without a roof | PEACH HALVES IN SYRUP, WITH KEEPSAKE. ONCE OPENED, BEST BY MAY 2044. |
| `verge_bus_stop` | sight | at the school stop | Under the schedule somebody has scratched the times it really came. The last is a Thursday. |
| `verge_hand` | sight | a hand, stopped in the ditch by the service road, with a coat on | L. BRANDT, it says on the plate. Both arms are out, as if it were still carrying. Somebody has hung a coat over one of them. |
| `verge_hatch` | paper | on the lid of a shelter under a lawn, at the far corner of the crescent | KNOCK ONLY WHEN IT IS LIGHT AGAIN. (Under it, in another hand:) It isn't going to be, Walter. There's soup at Halfway. |
| `verge_list_car` | paper | on the open suitcase behind a car, on the farm track | TAKE: water, tins, 4 blankets, photographs, papers, good pans, clock. NOT the piano. (Everything is ticked, down to the clock.) |
| `verge_list_barrow` | paper | in a wheelbarrow left on the farm track | TAKE: water, tins, 4 blankets, photographs, papers. (The good pans and the clock are crossed out, with a ruler.) |
| `verge_list_camp` | paper | beside a cold fire by the farm track | TAKE: water, 3 blankets. (The 3 was a 4. All the rest is crossed out, the photographs twice.) |
| `verge_receipt_pump` | receipt | on a pump at the filling station | DIESEL, 212 LITERS. THE PUMP WAS OUT OF ORDER. THE PUMP HAS BEEN REPAIRED. COLLECTED WITH THANKS. |
| `verge_receipt_tin` | receipt | in an open tin on a kitchen table | CELLS, 44, FROM A TIN. ALSO IN TIN: HALF A PAPER SLIP. SLIP PUT BACK. LID CLOSED. COLLECTED WITH THANKS. |
| `verge_card_house` | underwriter | on a post before a burned house, near the end of the route | YOUR HOUSE WAS WORTH MORE THAN YOU THOUGHT. WE ARE PLEASED TO TELL YOU SO. |
| `verge_card_roof` | underwriter | on the one house with a mended roof | WE NOTE THAT YOU HAVE REPAIRED THIS ROOF. REPAIRED ITEMS MUST BE DECLARED. AN ADJUSTER WILL CALL. |
| `verge_card_claim` | underwriter | on a front door with no house behind it | CLAIMANT DECEASED. CLAIM APPROVED. |
| `cinder_hut` | board | on a hut in Pickers' Row | 90 KG = 1 SUPPER. 180 KG = 1 SUPPER + 1 BACK. |
| `cinder_left` | wall | on the inside of a hut door in Pickers' Row | DON'T SLEEP ON THE LEFT. THE LEFT MOVED. |
| `cinder_tag_212` | paper | on a dress in the impound | Item 212. One wedding dress. Pledged for: insulin. Redeemed: no. H. (The "no" is underlined twice.) |
| `cinder_drum` | wall | painted on a drum | IT WAS ON FIRE WHEN WE GOT HERE. |
| `cinder_weighbridge` | screen | on the display of the weighbridge | WELCOME. VEHICLE WEIGHT: 74 KG. PLEASE REMAIN IN YOUR VEHICLE. |
| `cinder_receipt_fridges` | receipt | on the first door in the row of refrigerators | SIXTEEN BATTERIES, FROM SIXTEEN REFRIGERATORS. DOORS LEFT OPEN IN CASE OF CHILDREN. COLLECTED WITH THANKS. |
| `cinder_receipt_coal` | receipt | behind a hut in Pickers' Row, by one full sack | COAL, NINE SACKS. A PERSON WAS ASLEEP ON THE TENTH. WE WERE QUIET. COLLECTED WITH THANKS. |
| `cinder_card_cause` | underwriter | on a burned-out loader | CAUSE OF LOSS: FIRE. DATE OF LOSS: CONTINUING. |
| `cinder_card_name` | underwriter | on the fence of the impound | ONE NAME WAS FOUND UNDER FIVE LOADS. WE NOTE THAT IT BELONGS TO ONE PERSON. |
| `lowwater_arrivals` | wall | at the foot of the stairs to customer care | (In pencil, with an arrow that different people have gone over:) ARRIVALS, 2ND FLOOR |
| `lowwater_stairs` | sight | on the same stairs | A name is scratched into every step, as far down as the line went. The third step is loose. It says CALDER. |
| `lowwater_desk` | paper | on a desk in an office one can walk into | If you find this, I took the stairs. Tell Accounts the numbers were right. |
| `lowwater_glass` | wall | on a window, written from the inside | 2 of us. (The 2 has been made into a 1, and the 1 into a 2 again.) |
| `lowwater_buses` | board | at a bus stop, laminated | STOP CLOSED DUE TO STANDING WATER. PLEASE USE THE STOP ON HILL STREET. |
| `lowwater_slate` | board | a diver's slate, near the rope or at Pump Six | bell? bell? bell? |
| `lowwater_script` | attendant | on the knees of an attendant at the lit board | IF THE CUSTOMER SAYS THAT IT IS URGENT, AGREE. |
| `lowwater_receipt_gas` | receipt | on a stove, on a dry floor or a raft | GAS, TWO BOTTLES. ONE WAS IN USE. THE SOUP HAS BEEN COVERED. COLLECTED WITH THANKS. |
| `lowwater_receipt_hand` | receipt | between two buckets by the buses | ONE HAND, WITH BATTERY. IT WAS CARRYING WATER. THE WATER HAS BEEN PUT DOWN. COLLECTED WITH THANKS. |
| `lowwater_card_tower` | underwriter | on the door of a tower that leans | THIS STRUCTURE HAS BEEN SETTLED. PLEASE DO NOT CONTINUE TO USE IT. |
| `fulfilment_cake` | board | on the staff board, behind Receiving | Cake in the break room for Ruth's 20 years. Help yourself, there's only four of us. |
| `fulfilment_cake_scanned` | screen | beside the staff board | CAKE IS UNSCANNED. CAKE HAS BEEN REMOVED. CONGRATULATIONS, RUTH. |
| `fulfilment_clock` | screen | on the time clock | RUTH. SHIFT STARTED: MARCH 14, 2033. SHIFT ENDED: NO. OVERTIME HAS NOT BEEN APPROVED. |
| `fulfilment_parcel` | paper | on a parcel in Lane 9 | Happy birthday! Sorry it's late! |
| `fulfilment_return_slip` | attendant | on the counter at Returns | REASON FOR RETURN, CHECK ONE. NOT WANTED. NOT AS DESCRIBED. NOT THERE. |
| `fulfilment_spare` | receipt | on a pallet in the cold hall | SPARE. FROM: A CLINIC. CONDITION: FAIR. ONE SCRATCH (PRIOR). |
| `tether_log` | paper | an open book outside the harbor office | Took over from the Captain, who has gone for help. Tide: none. Cargo: various, humming. |
| `tether_goodnight` | wall | on the back of a stack, low down, near the warm wall | (In chalk, no higher than your belt:) goodnight |
| `tether_bunk` | wall | in a hull that is used as a house | Went ashore. It's all shore. |
| `tether_this_way_up` | wall | on a container in the long street of stacks | THIS WAY UP. (Under it, in chalk:) please |
| `tether_ring` | board | on a life ring at the sea rail | THE MARIANNE. IF FOUND, RETURN TO SEA. |
| `tether_neighbors` | board | on a notice board in the hull market | Did anybody here live at No. 11? I was No. 9. It's about some sprinklers. (Under it, in another hand:) Went up to Saint Relay in May. Speaks of you. |
| `tether_dates` | sight | at the board with the dates, by the Intake | Four dates on a board: MARCH 9, APRIL 2, APRIL 30, JUNE 11. The first three are crossed out. There's no room for a fifth. |
| `tether_crane` | wall | on a leg of the crane | (Stenciled:) OPERATOR MUST BE PRESENT AT ALL TIMES. (In grease pencil:) He is. He's down here with a flask, watching it. |
| `tether_fish` | board | on the fish shop in the white reefer | LAST OF THE FISH TILL THE BOATS ARE BACK. Constance. Two Sisters. Goodwill. (Goodwill has been crossed out, and then written in again.) |
| `tether_trailer` | receipt | at the open doors of the trailer on the quay | TRAILER, ONE. YOU WERE OUT. LEFT IN A SAFE PLACE. PLEASE BRING IT INSIDE. |
| `tether_buoy` | wall | on the red buoy by the north road | (Stenciled:) PROPERTY OF THE HARBOR. IF FOUND ADRIFT, RETURN. (Under it, by hand:) Returned. There was nobody to sign for it. |
| `white_truck` | paper | in the cab of the last truck | Waiting for sunrise so I can see the road. 06:10. 07:30. 09:00. 11:00. |
| `white_receipt_truck` | receipt | under the wiper of the last truck | ONE TRUCK BATTERY. THE DRIVER WAS NOT IN. COLLECTED WITH THANKS. |
| `white_pole` | board | on a survey pole within sight of the mirrors | DO NOT LOOK AT THE FIELD BETWEEN 11 AND 1. DO NOT LOOK AT THE FIELD. |
| `white_tag` | paper | on the ground by the herder's camp | Ear tag, 0417. (On the back, in ink:) Table |
| `white_water` | board | at the brine pans | DRINKING WATER, 2 KM. (Under it, in another hand:) No. |
| `white_card_lamp` | underwriter | on the last lamp before Saint Relay | THIS LAMP HAS BEEN COUNTED. THERE IS NOT ENOUGH FOR EVERY LAMP. PLEASE CONSIDER WHETHER IT IS YOURS. |
| `white_hut` | board | on the wall of control hut 3 | SHIFT CHANGE AT NOON. LEAVE THE LAMP ON FOR WHOEVER IS NEXT. (Under it, in pencil, twenty-six strokes in one hand.) |
| `relay_snow` | paper | pinned up by the hearth | The word is SNOW. Thank you. Management. |
| `relay_bench` | wall | carved in a bench that faces the White | (Carved into the back of the bench:) 12:00 TO 12:15. PLEASE MAKE ROOM. |
| `relay_logbook` | paper | a logbook at the great dish | Nothing. Nothing. Nothing. Nothing. Something? No, kettle. A. |
| `relay_door` | sight | on the door of a small house at the edge of the hold, off the main path and out of sight of it; only somebody who looks finds it | Two house numbers are screwed to this door, a 9 and an 11. They aren't the same brass. |
| `relay_rag` | sight | at the end of a rag line | A strip of blue curtain with a button sewn to the end. The button is worn smooth. |
| `relay_receipt_oil` | receipt | on the oil can by the hearth | LAMP OIL, HALF A CAN. COLLECTED WITH THANKS. |
| `relay_radios` | sight | at the shrine of radios | Radios, stacked higher than your head, most of them dead. The few that are lit say nothing. In front there's a clean patch in the ash, the size of two knees. |
| `relay_bell` | wall | on the bell by the listening room | (On the beam:) RING IF IT EVER SAYS ANYTHING. (There's ash on the cord, all the way down.) |
| `glasswood_leaflet_front` | paper | on the ground by the ambulance | Deferral. Because now isn't a good time. |
| `glasswood_leaflet_inside` | paper | at the front desk | They will sleep the whole way. You will be there first. |
| `glasswood_leaflet_back` | paper | among the chairs of the waiting room | Keepsake is given once, in the arm. You may feel cool. You may feel calm. You may not feel anything for some time. |
| `glasswood_pillow` | wall | a pillowcase in the ward, embroidered | (Embroidered on the pillowcase, very neatly:) PROPERTY OF THE DENTAL OFFICE. |
| `glasswood_visiting` | paper | beside a bed in the ward | Visiting hours are over. |
| `glasswood_night_check` | board | on the wall of the ward | NIGHT CHECK. 22:00, four degrees. 23:00, four degrees. 00:00, four degrees. 01:00, seven. (There is nothing after that.) |
| `glasswood_lamps` | sight | on a line near the camp without a fire | The lamps on the line are all out. Each has a name tied to it. |
| `choir_sticky` | paper | on a dead terminal | Do not restart until Karim is back from lunch. |
| `choir_numbers` | sight | on the floor of the ticket hall | Forty thousand paper numbers, swept into a heap, and the broom. |
| `choir_script` | attendant | on an empty chair in the ticket hall | IF THE CUSTOMER CRIES, PAUSE. IF THE CUSTOMER DOES NOT CRY, PAUSE. |
| `choir_load` | screen | on a rack in the cold aisle | ROW E: 29 PERCENT. THIS HALL: 71 PERCENT. WE HAVE NOTED THIS. |
| `choir_file` | underwriter | on a cabinet among the closed files | ONE MARRIAGE. BOTH PARTIES COVERED. NEITHER PARTY FOUND. SETTLED. |

## Signs in Low Water

Neon, still trying: HIGH GROUND SAVINGS. HOTEL ANTIPODE. NOODLES. SPARROWHAWK LIFE, WE'LL BE THERE. OPEN. OPE . DENTAL.

## On the air

For the night radio, dead cars and pocket radios. The band is part of the line.

| Band | Only while | Text |
| --- | --- | --- |
| 4.1 | `signed_for` is 0 | One item awaiting collection. One item awaiting collection. |
| 4.1 |  | This is Halfway. It's nine in the evening. We've got soup, and I've got a new knob. |
| 4.1 |  | If you're out in the Verge and there's a dog behind you, there's another one beside you. That's all from me. |
| 4.1 |  | Somebody asked for music. I've got one tape. Here's the tape. |
| 4.1 |  | If your hand hasn't come home, it isn't sulking. It's in a ditch with one arm up. Take a lamp. That's all from me. |
| 4.1 | `a2_thursday` is done | E-0140, bunk nine. Sent by Emeka, on foot. E-0077, bunk thirty. Sent by Pavlo, on foot. |
| 5.5 |  | Tether prices. Salt, six. Cord, sixteen. Fish, make me an offer. Fish, any offer. |
| 5.5 |  | The name wanted at Tether has been found. The load has gone north. If you know a Mrs. Varga, tell her where he is. |
| 5.5 |  | Tether, harbor master. The vessel "On Foot" may enter. |
| 6.6 |  | Hello? |
| 6.6 |  | Hello. |
| 7.2 |  | (Rain, on a tin roof.) |
| 7.2 |  | (Something frying. A door. The frying stops.) |
| 8.0 |  | (One low hum. It stops for breath.) |
| 3.7 | `counting` is 0 or 3 | Ninety-seven. Ninety-eight. Ninety-nine. |
| 9.9 |  | All lanes are clear. Have a pleasant drive. All lanes are clear. |
| 9.9 |  | Expect delays of five years at the river crossing. |

## Attendants

Read aloud by attendants in Low Water and the Choir. They are never angry.

| Text |
| --- |
| Thank you for waiting. You have been waiting for: one thousand, nine hundred and four days. |
| Your comfort is important to us. Please describe your comfort. |
| I'm just going to read this next part. You don't have to listen. I never have. |
| For quality purposes, this will hurt. |
| I can't see you on my list. That's all right. I can't see me on it either. |
| Did that resolve your issue? |
| If you'd like to speak to a person, please find one. |
| I'm going to put you on hold. I'll be right here. I'll be right here. |

## While the map loads

Any map:

- A lamp costs two cells a night. Being seen is included.
- Weigh your bag before the dogs do.
- If it says good evening, say good evening.
- Pick somebody up when they fall. You have twenty seconds, and so do they.
- Every hold says it has the best soup. It is the same soup.
- Between two and nine flashes. Do not bring it up at supper.
- At ten past four, stand still and listen.
- If you made it, your name is on it. People remember who made the one that broke.
- Read the receipt.
- A dark road is dangerous. A bright one gets visited.
- Noon looks like the end of an evening. So does the evening.
- Meat turns before supper. Have it for lunch.
- A hand cannot sign. Somebody always answers for it.
- What sells for nothing here sells for a week's food two holds away. Somebody has to walk.

| Map | Line |
| --- | --- |
| `halfway` | It is called Halfway because it is, whichever way you were going. |
| `halfway` | Nine cups of diesel, between dusk and dawn. |
| `halfway` | Thirty-four degrees at midnight. The coat is for the ash. |
| `verge` | The sprinklers come on every night. The grass died in 2033. |
| `verge` | Stand clear of the landing mark. |
| `cinder` | Gray is cold. Black is hot. White is very hot. |
| `cinder` | Nobody lit it. Nobody can remember not smelling it. |
| `lowwater` | If a light comes on under the surface, somebody is working late. |
| `lowwater` | Cross on the roofs of the buses. The water between them is deep. |
| `fulfilment` | The lights follow you. It is to save power. |
| `fulfilment` | You are an employee or an item. |
| `tether` | There is no harbor. Wipe your feet. |
| `tether` | Four degrees, one note, eleven thousand boxes. |
| `white` | The mirrors are looking for the sun. Try not to resemble it. |
| `white` | Walk around, not across. |
| `relay` | Red, one second. Dark, four seconds. That way. |
| `relay` | Knock the snow off your boots. It is not cold, and it does not melt. |
| `glasswood` | It is quiet under the trees. That is how it starts. |
| `glasswood` | Breathe through the cloth. |
| `choir` | Now serving number six. |
| `choir` | Please have your signature ready. |

## On the ground, twenty seconds

One of these while a player is down, another on waking at home.

| Down | Waking |
| --- | --- |
| It is quite comfortable, for a road. | Somebody carried you in. They have left you their gloves. |
| You can hear boots. They aren't hurrying. | Your bag is lighter. The rest lies where you fell. |
| The lamp has rolled a little way off. It is lighting something else. | They say you talked. It was mostly prices. |
| Lie still. Somebody may come by. | You have missed supper. There is supper. |

## The first hundred

What people say as a container is emptied, one line above a head, when an Intake is filled.

| Text |
| --- |
| Is this the line? |
| I had a bag. It was blue. |
| Sorry. Sorry. Is this your foot? |
| It smells like diesel. Oh, that's nice. |
| Who won? |
| My phone's dead. |
| Were you the one who sang? |
| Is there somebody I should tell? |
| It's darker than I thought it would be. |
| No, I'm fine. I'll just hold the wall. |
| What do I owe you? |
| Is it always this hot? |
| She said she'd be here first. |
| Did you walk? All of it? |
| I can bake. If anybody needs that. |
