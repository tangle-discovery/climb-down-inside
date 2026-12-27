# Faults

Most of this list was written on 24 December 2026 by one AI agent of the team that designed nothing and only looked for faults. The packer of this repository, another AI agent, added numbers 37 to 43 on 27 December and checked again what the solids themselves can tell. A third, who read the packed repository, added 44. No engineer has read it.

How to read "how bad". **Would sink it**: a claim on the front page is false, or the machine shown is not the machine computed. **Would embarrass us**: an expert finds it inside the hour. **Minor**: wrong, small, cheap to fix.

"Mended" means that the team changed it and nobody looked again. The copy of this list inside `page/index.html` is older and shorter: it was made when 28 and 29 had not been touched.

"Own sum" means a calculation made without the team's programs: a chain of masses and springs, a pressure trace written from the shop test, and a sweep of the solids with separate crank kinematics.

## Open

| No. | What is wrong | How you know | How bad | Status |
|---|---|---|---|---|
| 38 | **Twenty-three of the 80 exact files of parts are older than the engine they belong to.** Two show a part as it was before it was mended: the gland box as one closed ring (28), the guide shoe as one casting (29). The crosshead middle, which came with that repair, has no exact file at all. | `cad/masses.json` gives the volume of every solid as built. We opened all 80 STEP files with Open CASCADE and compared: 57 agree within 0.01 %. 23 do not: the cylinder jacket by only 0.004 %, an eighth of a litre, the others by 0.03 to 88 %. | Would embarrass us | open. The 57 are in `cad/step/`. The older ones and the old whole engine are in `cad/step/earlier/`. `cad/stl/` holds the present shape of the 24 parts as meshes, taken from `cad/engine.glb`. The grating, plain plates in place of bars, has neither. `python3 cad/build.py` should write every exact file anew; nobody has run it since. |
| 39 | **The page shows the thin engine, the pictures show the dense one.** `page/index.html` is drawn from 82 kinds of part. The workshop pictures in `renders/` come from a second model, drawn later, with about 149,000 pieces. | Compare the page with `renders/cutaway.jpg`. | Would embarrass us if we did not say so | open. The new page round the dense model was never finished. `page/dense.html` shows that model bare. |
| 44 | **The dense viewer has no air side.** The scavenge air receiver, the four coolers with their water separators, the suction boxes and the blowers are missing from `page/dense.html`. The pictures in `renders/` have them. | `page/assets/machine.json` lists 16 groups, `cad/dense/` has 17: `air` is not packed. We unpacked the file and found no cooler, flap or blower among its 7,466 rows. | Would embarrass us: an engineer sees the gap at once | open. `cad/dense/air.py` draws them; `page/pack.py` would have to pack all groups again. |
| 37 | **Our engine is the maker's engine in a mirror.** Seen from the flywheel, the maker has the fuel pumps on the left; ours stand on the right. The arrow of turning was mirrored with them, so the crank pin leaves the top toward the exhaust side, as it should. | The maker's end view (FD11) beside `cad/dense/layout.py`. | Would embarrass us | open. Mirror the whole model for the right hand. No size and no sum depends on it. |
| 28 | **The gland box could not be fitted.** The housing was one solid ring round the piston rod, and no end of the rod goes through it. | Hole in the housing 373 mm; foot of the rod 562 x 496 mm; top flange 854. This engine's own manual says "Housing (2-part)" (OPS11 PDF 179). | Would embarrass us: any fitter sees it | mended in `cad/parts/`, `parts.csv` and `cad/engine.glb`: two halves, bolted, 69 solids instead of 60. The exact file still shows the ring, see 38. Nobody has moved the halves in on the solids. |
| 29 | **The crosshead could not be put together where the build order put it together.** The shoe was one casting 307 mm deep, and between the pin and the column wall there are 241 mm. | The solids. The maker's shoe is in pieces: a middle part on the pin and two guide shoes bolted to it (OPS11 PDF 193). | Would embarrass us | mended the same way: a crosshead middle and separate shoes, lowered whole before the jackets go on. The exact file is the old one, see 38. |
| 41 | **No part has been moved along its way in.** `build.json` gives an order in 20 steps and says "not checked" at every one. | `build.json`, field `way_in`. `python3 cad/check_build.py --ways` was written to do it. | Would embarrass us | open |
| 30 | **Cut two cylinders and the answer is a band, not a number.** With two out, the fuel the governor asks for and the fuel it allows for the air it has run side by side from 92 down to 78 rpm, 1 to 4 % apart. | With 10 % more air pressure the same engine held 89.9 rpm instead of 78.7. The shop test shows 8 % more air than this model at 70 % load and 23 % more at half. | Would embarrass us | mended: the model is asked three times and gives 82 rpm, somewhere between 80 and 92. One cut: 98, between 96 and 99. Three cut: 71. Treat the 82 as unknown. |
| 35 | **The acid sum does not agree with the one outside sum we could hold it against.** Acid 0.15 to 0.28 mg a turn against the Danish 0.29 to 0.31. Water 0.1, 1.8 and 15 mg against their 0.9, 3 and 35 to 37. | `edge.md`, part 1; `analysis/liner.json`. Their own dew curve in our sum gives the same shortage. | Would embarrass us, and tilts the answer to the acid question | answered, not solved: both rows are printed, the cheapest way out was run again with a quarter less steam and stays the same, the cause is not found. |
| 31 | **One ship's bad night is used as a rule.** Cut a cylinder by telephone and in the page it can fire again after 0.5 h and burn after 1.9 h. The report gives those times once, for units that had run 26,312 hours, on thin gas oil. | `engine.json`, `faults.still_firing_after`; report BSU 236/20, pages 13 to 15. | Would embarrass us | answered in part: `engine.json` says that it happened once and that the rule is assumed, and it now needs worn units. |
| 40 | **In the dense model pieces still stand in each other.** The motor of a blower is a solid block with its own rotor inside. Nothing else larger than 0.6 litres stands in anything else. | The third fit check of 24 December, 12,789 pieces round cylinder 5. Its table was not kept. Nobody has repeated it. | Would embarrass us | open. `cad/dense/clash.py` is the program. |
| 32 | **What you feel was stitched from two runs, and the shaft's swing quoted by half.** "0.6 to 2.2 times" is the model alone, where nobody would notice in 24 % of the cases; with a made-up background it is 0.7 to 1.6 and 54 %. The shaft swings 5 degrees each way, 10 from end to end, about a steady 12. | `analysis/feel.json`, `analysis/torsion.json`. | Would embarrass us | mended: each run has its own sentence with its own share. |
| 15 | **What people know about such engines hardly meets the model.** Of 36 rows in `frontier.jsonl` the model agrees with 12, disagrees with 1 and cannot say anything about 23. | Field `model.verdict`. | Would embarrass us | open |
| 42 | **One solid in the oil pipes is not valid.** One of the six bodies in the file fails the check of its surfaces. | Open CASCADE's own check on `oil_pipes.step`, the only body in 80 files that fails it. That file is one of the older ones; the present mesh is closed. | Minor | open |
| 43 | **The drawing of the crosshead pin is older than the pin.** It prints 1,272 mm and 4,672 kg. The present pin is 1,220 mm and 4,583 kg. The printed models of pin, crank throw and connecting rod are the older shapes too. | `drawings/crosshead_pin.svg` against `engine.json` and `parts.csv`. | Minor | open |
| 36 | **Four misses a tenth off their own table.** | `validation/README.md` beside `results.csv`. | Minor | mended: the tables take their numbers from `summary.json`. |
| 22 | **One book, two page counts.** The finished drawings were cited by printed page in one place and by PDF page in another. | `engine.json`, `refs/sources.json`. | Minor | mended: PDF pages everywhere. |

## Closed

Closed by the same agent on 24 December, after running the check again.

| No. | What was wrong | How bad | How it was closed |
|---|---|---|---|
| 1 | The engine on the page was not the engine in the reports: it fired at 163 bar, no higher than it compressed, and burned 202 g/kWh. | Was: would sink it | `cycle.js` written new. Own run gives 145.0 bar, 171.9 g/kWh, 3.91 bar against 144.7, 172.0, 3.91 from `cycle.py`; same at 25, 50 and 75 %. |
| 2 | The page called itself "the largest engine that ever turned a ship". | Was: would embarrass us | It says "the most powerful", which stands. See the table below. |
| 3 | The cut cylinder was computed on two different ships. | Was: would sink the claim | One ship now, 121 m of shaft scaled off her profile. Own chain and own pressures give 98 a minute and 25 N/mm2 where the team has 25.4. Only the length is measured. The diameter is the least that class allows: at 900 mm the stress is 15, and with a third less propeller damping 35, which is the limit. |
| 4 | "Feel the ship shake" was more than the model says. | Was: would sink the central act | It returns a band and the page prints no figure for it. Weak: two readings fix two unknowns, so the 13.3 mm/s called "not fitted" is mostly the two fitted orders. |
| 5 | README: "checked against a shop test the model was not fitted to". It was fitted to it. | Was: would sink trust | The tuning column is named. |
| 6 | The wall loss is a closing number. | Was: would embarrass us | Named as such, has a band, and was worked out a second way from metal temperatures: 7.0 % of the fuel against 4.9. The crown takes 2.1 times what the cycle gives it. Closed as a claim, open as physics. |
| 7 | The ports opened 170 mm; only 144 are ever uncovered. Blowback was five times too large. | Was: would embarrass us | Mended, with one retune on the same column. |
| 8 | The platform moved to a drawn pressure trace, not the computed one. | Was: would embarrass us | The played pressures go to `shake.js`. |
| 9 | Two shaft models, two verdicts. | Was: would embarrass us | `analysis/shake_check.py`: six states, furthest apart 0.4 %. |
| 10 | A cut cylinder was played with the other thirteen overloaded by 10 % while the engine slowed as if they were not. | Was: would embarrass us | 160.5 g a stroke both ways. |
| 11 | Misses were left out of the headline. | Was: would embarrass us | `validation/summary.json` lists them. |
| 12 | "Independent second code" had no file behind it. | Was: would embarrass us | `validation/two_codes.csv`: 170 numbers in 17 cases, the worst 0.56 % apart. It tests the arithmetic, not the physics. |
| 13 | Numbers from other engines were filed as published or measured for this one. | Was: would embarrass us | They say "assumed" and name the engine they came from. |
| 14 | "The first to complain is the turbocharger, not the crankshaft" was more than its source said. | Was: would embarrass us | Rewritten from the maker's own test with a cylinder cut. |
| 16 | The acid question was partly answered in 2015. | Was: would embarrass us if called new | Both papers stand at the top of `edge.md`. |
| 17 | 171 g/kWh was cited to the page of another rating. | Minor | Mended. |
| 18 | The masses did not close. | Minor | 786 kg left over are named as not accounted for. |
| 19 | A wrong label under the torsion fit. | Minor | Says "calculated there, with damper". |
| 20 | `shake.js` described a lurch that is not there. | Minor | The sentence is written from the numbers of the run. |
| 21 | `cad/layout.json` was stale by 30 mm. | Minor | Crown 8.595, liner top 8.600. |
| 23 | The crank webs cut through the feet of the columns (6.4 litres of overlap at top dead centre) and the bottom end bearing through the bedplate flange (3.7 litres at 80 degrees). | Was: would sink it | Own sweep of the new solids finds no overlap of frame and running gear in 72 positions. Tightest: 13.0 mm; a warm shaft uses 2.8. |
| 24 | The fuel prediction could hardly fail. | Was: would embarrass us as a headline | The constant 171 stands beside the model everywhere, and a fifth engine that breaks the 5 %. On that engine the constant beats the model, 2.1 % against 2.9. |
| 25 | The list of big misses left out the biggest. | Was: would embarrass us | 27 temperatures and two rows of the heat balance are listed worst first. |
| 26 | Cut a cylinder and the page contradicted itself: the voice said the turbocharger goes up, the page played it going down. | Was: would sink the central act | At half load it rises, 6,563 to 6,684; at 95 % and above it falls with the engine. The model gives a third of the rise the maker measured, 1.8 % against 6. |
| 27 | "Nobody has published the 14-cylinder firing order" was more than we know. | Minor | We found none. Ours is computed. |
| 33 | Three sentences on the front page were not true. | Was: would sink trust | It says that fuel at full load was one of the readings tuned on, that two shaft twists were set and the third (789 against 780) is the free test, and that nobody has worked out the doubt on the shake. |
| 34 | `engine.json` was said to hold every number of the engine. About 2,700 more sizes are typed into the part files. | Was: would embarrass us | It says which numbers are marked and which are drawn by eye. |

## In which sense is it the largest?

Torque is power over turning speed; swept volume is cylinders times bore area times stroke; both are own sums from the printed ratings.

| Engine | kW at rpm | Torque, MN m | Swept, m3 | Stroke, mm | Bore, mm | Dry mass, t | At sea? |
|---|---|---|---|---|---|---|---|
| **Wartsila-Sulzer 14RT-flex96C** | **80,080 at 102** | 7.50 | 25.3 | 2,500 | 960 | **2,300** | yes, 2006, Emma Maersk class |
| MAN B&W 11G95ME-C9.5 | 75,570 at 80 | **9.02** | 27.0 | **3,460** | 950 | 2,210 | yes, MSC Jade, 2016 |
| WinGD 12X92DF | 63,840 at 80 | 7.62 | **27.7** | 3,468 | 920 | 2,140 | yes, CMA CGM Jacques Saade class |
| MAN B&W 14K98ME-C7 | 84,280 at 104 | 7.74 | 25.3 | 2,400 | **980** | 2,219 | **no**: ordered 2007 for eight ships that sail with 12 cylinders; see below |
| MAN B&W 12G95ME-C9.5 | 82,440 at 80 | 9.84 | 29.4 | 3,460 | 950 | 2,400 | in the catalogue; we found no ship |
| Same engine, later rating | 84,420 at 102 | 7.90 | 25.3 | 2,500 | 960 | 2,300 | in the catalogue (TR2008 p. 23); we found no ship |

Sources: TR2008 p. 23; RTA14 p. 33; marinelink.com/news/biggest-engine-sails411723; wingd.com on the 12X92DF record; marinelink.com/news/massive-diesel-order315175; MAN B&W programme 2018 as printed by STX, pp. 22 and 25.

**The one live rival for power is out.** Eight MAN 14K98ME-C7 engines of 84,280 kW were ordered in August 2007 for eight APL ships, and several ship lists still print them. The ships' owner lists all eight with a **12K98ME-C7** (72,240 kW at the rating in the lists): cmacgm-group.com, fleet pages of IMO 9461867, 9461879, 9461881, 9461893, 9462017, 9462029, 9462031 and 9462043, read 24 December 2026. It also fits MAN's release of June 2016, which calls the 75,570 kW engine of MSC Jade the most powerful it had built. So "the most powerful engine that ever turned a ship" stands, as far as we could look. We know of no steam or gas turbine near 80 MW on one shaft, but nobody searched for one.

## Attacked and not broken

- **The sources are real.** 26 quotations in the first 29 rows of `frontier.jsonl`: 26 found word for word in the document cited. The rows added since are not checked.
- **32 published numbers checked on the page image or the text**: bore, stroke, speed, power, length, width, both heights, foot, piston draw height and dry mass (TR2008 p. 23); firing pressure curve (OPS11 printed p. 31); connecting rod 2,880 and six of its other sizes (FD11 PDF 13); journal 990, shell 425, clearances 0.40 to 0.50 (PDF 9); piston 720 and 4,085, rod 370 (PDF 12); valve stroke 118, spindle 1,865, joint 1,600 (PDF 15); height stack 12,747 (PDF 6); eight masses (MM2014 0360-1); blower switch points (OPS11 PDF 224).
- **The shop test is transcribed right**, read twice by two agents: `validation/second_reading_shoptest.json`.
- **It stacks.** 1,250 + 2,880 + 380 + 4,085 = 8,595 mm to the crown; the printed joint is 8,600.
- **It weighs nearly what it should.** 2,160 t against 2,300 printed. `parts.csv` prints every miss.
- **Two roads to one inertia.** The torsion model was fitted to another engine's frequencies and got 40,040 kg m2 a throw. Integrating the solids, with the rod and half the reciprocating mass, gives 39,650.
- **Power, pressure and size agree.** 5,720 kW from 1.8096 m3 at 102 rpm is 18.59 bar; the maker prints 18.6.
- **The torsion sum.** Own chain, own pressure trace: first twist 98 against 99, 25 N/mm2 from the first order against 25.4. The same flywheel, gear wheel and free end were assumed, so this tests the arithmetic and the pressures, not those three pieces.
- **The crankshaft.** By hand: web bending 18.8 N/mm2, shrink fit pressure 157 N/mm2 and 19.8 MN m of grip come out as in `analysis/crankshaft.py`. The verdict, 1.53 against 1.15 with all cylinders firing and 1.33 with one cut, needs a steel and a fillet that are assumed. The grip is 1.81 times the greatest torque where the rule designs for 2, because the web yields a little.
- **The cycle's step.** Halving it twice moved the fuel figure by 0.007 g/kWh.
- **Acid at a quarter load.** "Wet in every draw" is what `liner.json` says: least margin 2 C at 0.5 % sulphur, 15 C at 2.7 %, and 3 dry draws of 4,000 at 0.1 %. The crossing load is not known to better than half the load range, and the text says so.
- **`tools/variant.py` refuses.** Firing pressure 135 bar, compression 12, 25 and -3, bore 1.4 m, pressure 500: all refused. An 11-cylinder engine of 950 x 3,460 at 80 rpm comes out at 75,538 kW against 75,570 printed.
- **Rooms for the tools.** A 400 mm jack stands on every tie rod nut with 55 mm to spare. A 240 mm jack stands on every cover stud once the injection pipes and the two side injectors are out. The connecting rod passes the door with 87 and 105 mm to spare. A tie rod is one bar of 9.5 m and has to go in from above, hook 16.5 m over the shaft: possible in the shop, not in a ship with 12.95 m.

**Not attacked by anybody:** the finite element runs of tie rods and crank throw, bearing loads, tolerances, the seven drawings, the sound, the films, the fifth engine's test sheet, and most of parts 3 to 6 of `edge.md`.
