# Climb down inside

![The engine in a dark hall with its first cylinder sawn open: a glowing piston at the top, the crank and the toothed flywheel at the bottom, and a person with a lamp who is no taller than its bottom storey](renders/front.jpg)
*Rendered from our own solids. The person is 1.78 m tall. Not a photograph.*

A ship's engine as tall as a four-storey house, sawn open so that you can climb down through it while it runs. It is a Wärtsilä-Sulzer 14RT-flex96C: fourteen cylinders, each almost a metre wide, 80,080 kW at 102 turns a minute, the most powerful engine we know of that ever turned a ship. This repository holds our model of it: the parts as files you can take, drawings, the working cycle as a program, and a page where you go down five levels from the fire to the crank and switch cylinders off.

**Climb down in your browser: https://disco.tangle.tools/posts/c09a996c4c0c8317145577d24dd7b3b7**

**Calculated, never built or tested. No engineer and nobody who has run one has checked it.** It was made by a team of AI agents on 23 and 24 December 2026. The main sizes follow the maker's published papers; everything else is our drawing. The maker has no part in this. Do not make or repair a real engine from it.

<table>
<tr><td width="50%"><img src="renders/cutaway.jpg" alt="The engine in a workshop, green with yellow handrails on three levels, two cylinders cut open and red inside"><br>The second, denser model, in a workshop</td><td width="50%"><img src="renders/dense-viewer.jpg" alt="The same dense model in the browser, sawn through a cylinder: piston, rod, crosshead and connecting rod in red cut faces above the crank"><br>The same model in the browser, <code>page/dense.html</code></td></tr>
</table>

## Look at it

- **In a browser:** `page/index.html`, one file, no network. It opens on the picture above. Climb from the fire to the crank, cut a cylinder, open the test book to see where our sums fail.
- **The dense model:** `page/dense.html`, one file too. Only the machine: cut it open, take it apart, tap a piece for its name. The air receiver, coolers and blowers are missing from it. The page the team wanted to build round it was never finished.
- **In a 3D viewer:** `cad/engine.glb`, metres, all 82 kinds of part by name.
- **In CAD:** `cad/step/`, one STEP file for each part, millimetres. See the next section but one: some are older than the engine.

There are two models here, and that is easy to miss. The page, the STEP files, the weights and the sums belong to the first: 82 kinds of part, 1,597 pieces. The workshop pictures and `page/dense.html` show the second, drawn later, with about 149,000 pieces in 3,261 different shapes, and an engine room round it with 33,000 more. It has no STEP files here.

## Sizes

All 460 numbers with their sources: [`SIZES.csv`](SIZES.csv).

| | | |
|---|---|---|
| Cylinders | 14 | published |
| Bore and stroke | 960 and 2,500 mm | published |
| Power | 80,080 kW at 102 rpm, 5,720 kW a cylinder | published |
| Twist at the shaft | 7.5 MN m | calculated from those two |
| Highest pressure | 145 bar | published |
| Fuel at full power | 171 g/kWh, so 49.3 % of the heat becomes work | published |
| Length, height from pan to top | 25.9 m, 13.5 m | published |
| Shaft to crown at the top of its stroke | 8,595 mm | adds up from four printed lengths |
| Piston rod, connecting rod | 370 mm thick; 2,880 mm between bearings | published |
| Crank pins and journals | 990 mm | published |
| Weight | 2,160 t by our solids, 2,300 t printed | calculated, published |
| Exhaust valve | 515 mm disc, lifts 118 mm | scaled from a drawing, published |

Of the 460 numbers 199 are published, 117 measured off a drawing or a sheet, 38 computed and 106 assumed. About 2,700 more sizes, such as fillets, ribs and nuts, were drawn by eye and carry no mark.

## Take a part out

[`PARTS.md`](PARTS.md) lists all 82 kinds with file, material, drawing and what stops a workshop today. The parts people ask for first:

| Part | File | Material | Drawing, tolerance | What stops a workshop today |
|---|---|---|---|---|
| Piston crown | [`cad/step/piston_crown.step`](cad/step/piston_crown.step) | 42CrMo4, assumed | [sheet](drawings/piston_stack.pdf) | steel, finish and most tolerances are ours |
| Piston rod | [`cad/step/piston_rod.step`](cad/step/piston_rod.step) | C45E or 34CrMo4, assumed | [same sheet](drawings/piston_stack.pdf) | the same |
| Cylinder liner | [`cad/step/liner.step`](cad/step/liner.step) | cast iron with vanadium and titanium, assumed | [sheet](drawings/liner.pdf) | how many ports and cooling bores is a guess |
| Exhaust valve | [`cad/step/exhaust_valve.step`](cad/step/exhaust_valve.step) | Nimonic 80A, published | [sheet](drawings/exhaust_valve.pdf) | widths scaled, 5 mm either way |
| Tie rod | [`cad/step/tie_rod.step`](cad/step/tie_rod.step) | 42CrMo4 or 34CrNiMo6, assumed | [sheet](drawings/tie_rod.pdf) | the thread is a plain cylinder in the file |
| Connecting rod | [`cad/stl/con_rod.stl`](cad/stl/con_rod.stl), mesh | 42CrMo4 or C45E, assumed | [sheet](drawings/con_rod.pdf) | the exact file is older; no strength check |
| Crosshead pin | [`cad/stl/crosshead_pin.stl`](cad/stl/crosshead_pin.stl), mesh | 34CrMo4 or C45E, assumed | [sheet](drawings/crosshead_pin.pdf), of the earlier pin | sheet says 1,272 mm, the pin is now 1,220 |
| Crank throw | [`cad/stl/crank_throw.stl`](cad/stl/crank_throw.stl), mesh | forged steel, assumed | [sheet](drawings/crank_throw.pdf) | 20 t in one forging; steel and fillet are guesses |
| Injector | [`cad/step/injector_1.step`](cad/step/injector_1.step) | steel, assumed | none | the inside is simplified |
| Turbocharger | [`cad/step/turbocharger.step`](cad/step/turbocharger.step) | assumed | none | an outside shape only |

**We opened all 81 STEP files.** Every one of the 80 parts in Open CASCADE and again in a second reader: same number of faces, no file empty, none a plain box, every shell closed. The whole engine in the second reader alone. Then we compared volumes with the present model. **57 agree. 23 are older than the engine they belong to**, by anything from almost nothing to 88 %, because the team changed the model that last night and did not write those files again. So:

- `cad/step/` holds the 57 that match.
- `cad/stl/` holds the present shape of 24 others, as closed meshes in millimetres: the 23, and the crosshead middle, which never had a STEP file. `python3 cad/stl_from_glb.py` takes them out of the model again and says whether each is closed. Thin pipes and studs are coarse there: the injection pipes lose 13 % of their volume.
- `cad/step/earlier/` keeps the 23 old ones and the old whole engine.
- `cad/print/` holds six parts at 1:10 or 1:20 for a 3D printer. Rod, throw and pin are the earlier shapes, up to 2 % off.
- `cad/dxf/` holds three flat patterns.

`python3 tools/lift_part.py con_rod` is meant to draw one part anew and write its STEP, mesh, sheet and numbers. That would mend a stale file. We have not run it.

## Make a different engine

Change the engine with the dial, not by hand:

```
python3 tools/variant.py --bore 0.5 --stroke 2.2 --cylinders 6     # rewrites engine.json, every dependent number follows
./build.sh                                                         # its CAD, drawings and page
git checkout engine.json                                           # back to the big one
```

`python3 tools/variant.py --rules` prints how each number follows. It refuses an engine that cannot work and says why. One number of one part: `python3 tools/lift_part.py con_rod --set con_rod.shank_diameter=500`.

`./build.sh` makes the numbers, the solids, the drawings and the page; `./build.sh numbers`, `cad` or `page` makes one of them. `./check.sh` recomputes the headline numbers and fails when one has moved. They need Python 3.10, Node 18 and, for the solids, about 500 MB of packages, which they fetch themselves. **We have not run them since packing**, so keep a copy of `page/index.html` before you build over it.

For the dense model: `python3 -m cad.dense.run pistons OUT` builds one of its seventeen groups, `cad/dense/layout.py` holds the places they share.

**Good places to start:**

1. **Write the 23 STEP files again**, with `python3 cad/build.py`, and draw the crosshead pin's sheet again.
2. **Move the parts in.** `build.json` has the order in 20 steps and "not checked" at each. `python3 cad/check_build.py --ways` was written to test them.
3. **Mirror the engine**, see fault 1.
4. **Find the missing water.** Our acid sum agrees with the Danish one and our water does not. `edge.md`, part 1.
5. **Put the air side into the dense viewer**, see fault 15. `cad/dense/air.py` draws it, `page/pack.py` packs it.
6. **Put your own engine in.** [`analysis/README.md`](analysis/README.md) takes a MAN engine from its nameplate to its test sheet, step by step.

## What came out

**One dead cylinder costs little, the second may cost half the power.** At full speed, by our sums:

| Cylinders cut, of 14 | Turns a minute | Power |
|---|---|---|
| none | 102 | 80 MW |
| one | 98 (96 to 99) | 72 MW |
| two | 82 (80 to 92) | 41 MW (38 to 58) |
| three | 71 | 27 MW |

The cylinders that still fire get more fuel until the governor says stop. One of its limits hangs on the air: slower engine, less exhaust, slower turbochargers, less air, less fuel allowed. With one cylinder gone that settles near full speed. With two it slides down. **Do not trust the 82**: from 80 to 92 turns the fuel asked for and the fuel allowed lie 1 to 4 % apart, so a small error in our air decides.

**A slow engine sweats acid.** Sulphur from the fuel settles on a cylinder wall that is too cool. We asked at what load the top of the liner falls below the acid's dew point. For four fuels we expected somewhere from under 10 to 55 % load. It came out at 60 to 83 %, and at the far end of the band the wall never dries at all. So by the time a ship is slow, its liners are wet. A Danish team said that before us. The cheapest way out: lead most of the cooling water round the liner instead of through it. That warms the wall by about 15 °C and costs no fuel. Of 36 lines we predicted, 14 came out right, 8 half and 14 wrong. All in [`edge.md`](edge.md). We say that the predictions were written before the runs; this repository has no history that proves it.

**How good are the sums?** Four numbers were set on one column of one test sheet, an 11-cylinder sister on 5 July 2007. Then 242 other readings, from that engine and from engines of two makers, were compared. 61 are badly off: more than a tenth, or more than 30 °C. Seven more are as bad and not in that count, because their miss is in points or degrees: two rows of a heat balance, two margins to surge, the start of injection twice, and the extra fuel when a cylinder is cut (11 % by our sum, 18 % measured).

- **Fuel:** within 3.5 % on four engines, 5.9 % off on a fifth at one load. We had said within 5 %. Writing 171 on every line, with no model at all, does nearly as well (typical error 3.3 % against 2.5).
- **Exhaust:** up to 131 °C too hot. **Pressures at a quarter load:** 16 % too high.
- **Shaft:** on the maker's 12-cylinder engine the third natural twist comes out at 789 a minute, 780 measured. The first two were set.

[`validation/README.md`](validation/README.md) has every miss.

## Calculated and assumed

**Calculated:** pressures, heat, air and fuel through a turn, in two programs that share no code; bearing loads, shaft twist and hull forces; stress in the tie rods and one crank throw; acid and water on the liner; weights from volumes; and whether frame and running gear touch while the crank turns.

**Assumed:** nearly every material, 70 of 82. The steel, the fillets and the shrink fit of the crank. When the exhaust valve shuts below full load and how fast the fuel burns: both read from a smaller sister of 58 cm bore. The heat into the walls is a closing number: it was set so that the fuel came out right, and measured metal temperatures say that the piston crown takes about twice of what we give it.

## What is wrong with it

1. **It is a mirror image.** The maker's engine has the fuel pumps on the left, seen from the flywheel. Ours stand on the right, and it turns the other way to suit.
2. **23 of the exact part files are out of date**, see above. The two worst show what an earlier fault looked like: the gland box as one ring that no rod could pass through, and the guide shoe as one casting that would not go in. Both are mended in the model, the sources and the weights.
3. **No part has been moved along its way in.** The build order is thought through, not tested.
4. **The page shows the thin engine, the pictures the dense one.** The page's own list of defects is older still and calls the gland box and the shoe open.
5. **With two cylinders cut the answer is a band**, 80 to 92 turns.
6. **How much acid, we miss.** MAN's oil test used up 6.7 times as much alkali as our acid would. Our water is half of the Danish figure or less.
7. **140 tonnes are missing**, 6 % of the engine. Single parts are further off: exhaust valve 31 % too heavy, main bearing cap 38, injector 76, spray plate 29 too light.
8. **Turbocharger, air cooler, damper, supply unit, blower and grating are outside shapes.** Their weight is a guessed share of metal.
9. **Little was checked for strength:** tie rods, one crank throw, the shaft. Not the connecting rod, the cover, the jacket or the frame.
10. **What people know hardly meets the model.** Of 36 sayings and findings in `frontier.jsonl` it agrees with 12, disagrees with 1 and cannot speak about 23.
11. **One ship's bad night is used as a rule:** a cylinder cut by the screen fires again after half an hour and burns after 1.9 hours. The report has those times once.
12. **The shake is a band too**, 0.6 to 2.2 times as strong with a cylinder cut. It rests on one chart of a test bed.
13. **In the dense model a blower's motor stands in its own rotor.** The next worst overlap was 0.6 litres. That check was not repeated.
14. **Never finished:** `analysis/deflection.py`, a gauge between the crank webs, says so in its first lines; `analysis/manoeuvre.py` and `page/wire_manoeuvre.py`, stopping and going astern; and the page round the dense model, `page/build_new.mjs`.
15. **The dense viewer has no air side.** The scavenge air receiver, the four coolers and the blowers are in the workshop pictures and not in `page/dense.html`.

All 44 with how we know: [`faults.md`](faults.md).

## It has a sister

[one-push](https://github.com/tangle-discovery/one-push) is the same type of engine, drawn and calculated by another team of AI agents. The two share no file and no program. Neither is a check on a real engine, but where they agree, two separate readings of the same papers agree.

| | This one | one-push | |
|---|---|---|---|
| Speed with one cylinder out | 98 rpm | 98 rpm | agree |
| Fuel at full power (171 printed) | 171.7 g/kWh | 171.8 | agree, but ours was tuned on a fuel reading |
| Fuel at half power (167.5 printed) | 172.4 | 170 | both too thirsty, this one more |
| Weight (2,300 t printed) | 2,160 t | 2,192 t | both too light |
| Connecting rod (7.9 t printed) | 8.1 t | 7.6 t | differ; the paper lies between |
| Way out of the acid | cooling water round the liner | nearly a tie with a stronger cylinder oil | differ a little |
| Pieces | 1,597, all but the gratings with files; 149,000 in the viewer, air side missing | 160,441, and its page shows them | one-push is denser on its page |
| Files for CAD | 57 exact parts, 24 meshes | a program that writes triangle meshes, one for each of 16 groups; the files its README names were not there on 27 December | **this one**, to take a single part |
| Drawings with tolerances | 7 sheets, 3 flat patterns, 6 prints | 10 dimensioned sheets | about even |
| Order of assembly | written, not tested | tested on one cylinder, 1,371 of 1,606 moves pass | **one-push** |
| Do pieces overlap? | sweep of the thin model only | checked piece by piece, 163 places left | **one-push** |
| Gas flow | one number for the whole cylinder | three-dimensional | **one-push** |
| Another engine | one command | sizes changed by hand | **this one** |
| Held against measured engines | 242 readings, 61 badly off | 42 predictions, 15 outside their limits | **this one**, for the count |

## What was checked again, and what was not

No person has checked any of it.

**By the team's own AI agents:** a fault finder who had designed nothing, with a separate chain of masses and springs, a separate pressure trace and a sweep of the solids through 72 positions. The shop test read twice, blind.

**By a second AI agent, who packed this, on 27 December 2026,** with its own programs:

- all 81 STEP files opened, volumes against the mass list, as told above; the weight of the 82 parts added up again, 2,160 t;
- torque, swept volume, mean pressure and the 49.3 %;
- all 242 misses from the two columns beside them, and the count of 61;
- the two readings of the shop test against each other: 68 of 68 numbers the same;
- the page in Chrome at the size of a desk and of a phone, before the last small changes: all five levels, the fire, the crosshead, the crank and a cut cylinder, no script errors.

**By a third AI agent, who neither made nor packed this, on 27 December 2026,** from the files in this repository with its own programs:

- the 460 numbers counted by kind, the 82 kinds, 1,597 pieces and 2,160 t added up, torque, swept volume, mean pressure, 49.3 %, and the four lengths that make 8,595 mm;
- the misses again: 34 above a tenth, 27 above 30 °C, the worst 131 °C, fuel on each engine. That is how the seven rows outside the count came to be named;
- the volume of all 24 meshes against the weight list. Three were not closed: the white metal of the crosshead cover, the crankpin cover and the guide shoes stood 1.2 mm back, a trick to stop it flickering on the screen. All 24 are closed now, and the program that writes them is here;
- the text of all 81 STEP files: whole, in millimetres, as many solids as the list says for the 57, no open shell;
- the pieces of the dense model, one by one. That is how the missing air side was found;
- every picture, the words on every sheet, the inside of both pages, and the 105 links in the source list and the texts. Three sources had died; they lead to the Internet Archive now.

**By nobody:** the page in a browser after its last changes, which were seven short texts, three links, a typeface renamed inside and a licence notice; the cycle, the acid and the shaft with our own programs; `build.sh` and `check.sh` after packing; heat, sound and shake; the finite element runs; the sheets' tolerances; the page on a real phone.

## Where things are

| | |
|---|---|
| `engine.json` | the numbers that make the engine, each marked published, measured, computed or assumed |
| `cad/parts/`, `cad/build.py` | the programs that draw the 82 kinds of part |
| `cad/dense/` | the programs that draw the dense model. Its finished solids are packed in `page/assets/machine.bin` |
| `analysis/`, `validation/` | the sums, and how far they miss |
| `page/src/physics/cycle.js` | the working cycle in one file that needs no other: `solve(engine, { load: 0.75 })` |
| `drawings/`, `tolerances/`, `parts.csv`, `build.json` | sheets, play and shims, how each part is made and held, the order of building |
| `frontier.jsonl`, `refs/notes/` | what people learned by breaking such engines, each with its source |
| `refs/notes/what-we-had-wrong.md` | nine things we believed at the start |
| `faults.md`, `NOT-INCLUDED.md` | what is wrong; what was left out or changed |

`shasum -a 256 -c CHECKSUMS.sha256` checks every file.

The testers and the fault finder were software agents, not marine engineers. Nobody who has run one of these has checked it yet.

## Licence

Our own work: MIT or Apache-2.0, whichever you like. three.js, four typefaces and the person in the pictures are other people's, and so are the papers we read: [`CREDITS.md`](CREDITS.md).
