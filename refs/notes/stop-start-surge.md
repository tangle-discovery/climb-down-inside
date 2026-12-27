# Stop, astern, start, surge: what people know there

For anybody who models the telegraph or the turbocharger room. Numbers first, then what went wrong, then one sentence to use. "Read off the graph" means that we measured the printed curve; everything else is printed as a number. Source keys are in `refs/sources.json`.

## 1. Stopping and reversing

### The trial to match: 8,200 container ship, 12K98MC-C, one fixed propeller

WIRZ2011, PDF pp. 113 and 114 (printed pp. 93 and 94), table 5.5 and fig. 5.8. Measured on the yard's trial, not simulated. 12 cylinders of 980 mm, stroke 3,000 mm, 68,640 kW at 94 rpm; ship 319 m between perpendiculars, 42.8 m wide, light on trial (4.5 m forward, 9.0 m aft). It is the nearest measured ship to ours that we found.

| Event | Measured |
|---|---|
| engine begins to reverse | 305 s after the order |
| ship stopped | 485 s |
| distance | 3,200 m, ten ship lengths |

Read off fig. 5.8. Check on our reading: ship speed summed over the time gives 3,245 m against the 3,200 printed.

| Time, s | Shaft, rpm | Ship, knots | rpm for each knot |
|---|---|---|---|
| 0 | 95 | 25.2 | 3.8 |
| 5 | 57 | 24.9 | 2.3 |
| 10 | 52 | 24.5 | 2.1 |
| 30 | 47 | 22.9 | 2.0 |
| 60 | 42 | 20.8 | 2.0 |
| 100 | 37 | 18.5 | 2.0 |
| 150 | 33 | 16.3 | 2.0 |
| 200 | 28 | 14.5 | 1.9 |
| 250 | 24 | 13.0 | 1.9 |
| 300 | 21.5 | 11.8 | 1.8 |
| 306 | 13 | 11.6 | air is braking |
| 309 | 0 | 11.4 | |
| 318 | -28 | 11.0 | on fuel |
| 330 | -58 | 10.4 | |
| 340 | -65 | 9.8 | |
| 400 | -70 | 5.9 | |
| 485 | -70 | about 1 | |

What the curve says:

- Fuel off, the shaft loses half its speed in ten seconds. Then the ship drives it, and it falls only as fast as the ship slows: 2.0 rpm a knot, a little over half of what it turns when it pushes (3.8).
- Air brakes from about 22 rpm, 23 % of rated speed, and does it in about 6 seconds. The order had been given five minutes before.
- 2.7 of the 3.2 km are gone before the propeller first pulls backwards.

### At what speed air may brake

| Engine | Air brakes at or below | Source |
|---|---|---|
| 12K98MC-C, 94 rpm, simulation of the ship above | 25 % of rated, 23.5 rpm; fuel astern from 25 % too | WIRZ2011 PDF p. 113 |
| container ship of 4,730 boxes, 50,414 PS, 1994 | 28 rpm, set beforehand | KOJO1996 pp. 39, 41 |
| 6S50MC-C, about 108 rpm | 16 rpm; fuel astern from 12 rpm | TSB2019, section on emergency astern |
| this engine | no figure: "as soon as the engine speed falls below the set limit" | OPS11 p. 181, sheet 2728-1 |

How it brakes on this engine (same sheet): the start valve opens "approx. 90" degrees before top centre, air fills the cylinder, and the piston has to squeeze it. The waiting "may take several minutes".

Why not sooner: the engine maker sets the limit so that the engine is not overstrained by force or heat (WIRZ2011 PDF p. 31). And air is lost for nothing, see below. Raising the limit from 25 to 30 % would save 59 s and 283 m, 9 % of the way (simulated, PDF p. 141). It would need twice the valve area or 40 bar, which he doubts (PDF p. 140).

For the shaft sum: he takes friction of the dead engine as 3 % of rated torque (PDF p. 143). At 8 % the reversal would come 128 s sooner.

### Our own ship

The model's shaft still turns ahead at 46 rpm two minutes after the order; that is coasting alone. When the air stops it hangs on the speed at which the control lets the air in, and no source gives that for this engine: about 4.5 minutes with the setting of a small MAN engine (0.36 of rated speed, KONGSBERG2005), about 9 with that of a smaller sister engine (about 0.25, WIRZ2011). So the trial above does not yet confirm the model: that ship ran light, ours is laden.

### Two more ships

- **13,000 box ship, 12K98ME7, 72,240 kW** (FHR2018, PDF p. 17, the ship's own card). Full ahead to full astern 326 s; full sea speed to standstill 694 s. Astern power about 35 % of ahead. At most 6 starts in a row. Speeds to keep out of: 54 to 62 rpm. **Telegraph:** dead slow 20 rpm, 5.6 knots; slow 28, 7.9; half 35, 9.8; full 43, 12.1. Astern the same: 20, 28, 35, 43. Above full: 53 rpm, 13.9 knots; then 63, 16.5, at two minutes' notice; 69, 18.0, at five minutes' notice.
- **4,730 box ship K, 26 knots, 1994** (KOJO1996 pp. 37, 38). Propeller stopped after 4 min 15 s, 2,400 m on, still making 12 knots. Ship stopped after 7 min 29 s and 2,924 m.
- For scale: 20,000 box ship in ballast, from 22.8 knots to -55 rpm, 4,103 m on trial (FHR2018 PDF p. 13). Most figures for loaded ships are estimates; the same page says so.

This engine's own manual puts full manoeuvring speed at about 70 % of rated revolutions and 35 % of power (OPS11 p. 59), so about 71 rpm. The card above has 43. The first is what the engine may do, the second what one ship used in harbour.

### What went wrong, and what it taught

- **Too gentle.** Vancouver, 2019, bulk carrier Caravos Harmony (TSB2019). The pilot called for emergency astern. The officer moved the lever, resting about four seconds at each step "out of concern for overloading the engine". The control took it for an emergency only if the lever passed from above half ahead to astern within two seconds. So it read a row of ordinary orders. Five tries; it answered nearly three minutes after the first order; she struck the ship at anchor. Nobody aboard had known of the two seconds, though it was in a manual on board.
- **Tested on air, not on fuel.** Southampton, 2005, container ship Savannah Express, 12K98ME-C (MAIB2006). Before the pilotage the engine was turned astern on air, and it turned. In the swinging basin it reached 46 rpm astern and died after about 18 seconds: two of its oil pumps could only deliver ahead. The report says that a test on fuel would have shown it at sea.
- **Too soon.** A mate's memory in KOJO1996 p. 41: slow astern rung while the ship still ran too fast. The engine did not take, the air went down and down, and the alarm came. He adds that the air may then be missing for the next start.
- **Pilots of Tokyo Bay** (same paper, p. 32): more and more ships will not go astern above 6 knots, some not above 4. They call such a ship defective.
- **The answer that surprised us** (same paper, p. 41): to lose speed fast at sea, leave the engine full ahead and put the rudder hard over. After two minutes the ship is across her old course and slower, and by then the astern order has done nothing yet.

### One sentence for the telegraph

"You have pulled the lever. For two to four minutes nothing will happen, except that the fuel is off." (after KOJO1996 p. 41; our wording)

## 2. Starting air

### Why the pipe explodes

It should hold only air. Two things must meet in it: oil, and something hot.

- **The oil** comes from the compressors, as mist and as a thin film along the pipe (MSIU2026 p. 4; MANSL715 p. 1). Or people bring it in, see below.
- **The heat** comes from a start valve that does not close. Gas from the firing cylinder blows back through it (MSIU2026 p. 4; MANSL668 p. 2).
- Then the next start brings air at up to 24.5 bar (OPS11 p. 56).

Our sum, for scale: four fluid ounces of oil, half a teacup, is 0.10 kg. It holds 4.4 MJ, about what a kilogram of TNT gives off, and it finds all the air it needs in 43 litres of pipe at 30 bar. A cubic metre of pipe at that pressure has air for 2.4 kg of oil.

A list of such explosions from 1960 to 2018 (CHYBOWSKI2022, table A1, pp. 17 and 18) has eleven entries. Eight of them name start valves that leaked or failed. The other three give no cause.

### Two cases

**Capetown Castle, 17 October 1960** (M474 p. 1; CAPETOWN1960, a teaching site that quotes the report of court, which we have not seen).
1. Start valves did not seat. Soot blew back and choked the 10 mm drain pipes of the air line.
2. So before each port somebody cleared the drains. No order said how. A habit grew: connect the hand pump of the tie bolt jacks and press lubricating oil up the drain.
3. If the drain had first been taken off the air line, nothing would have happened. Once it was not. About four fluid ounces of oil stayed near a start valve.
4. 04:48 Stop. 04:49 Half Astern. Seconds later the line of the port engine blew up, the air bottles emptied through the broken joints, and flame swept over the men at the controls. Seven were killed.
5. The notice that followed: "Oil force pumps should not be used to clear drains on starting air pipe lines."

What it taught: the danger came in with the cure. The blocked drain was the message, and the message was "a start valve leaks".

**CMA CGM Shanghai, Singapore, 15 March 2025** (MSIU2026). Twelve cylinders, maker of the engine not named. 07:42, dead slow ahead, a loud bang.
- Three start valves with damaged springs. The probable cause: one that "remained (partially) open" (p. 3).
- It was the third start. The chart of the air pressure shows three drops; the third never came back (pp. 3, 4). All bursting discs gone, the end flange of the main line blown off, floor plates thrown up. Nobody was hurt.
- The report records no earlier sign. It does not say that anybody had looked for one.

### The first sign

- **A hot pipe.** The sister engine's maintenance schedule says it in one line: "Check piping before the valve during operation, if piping is too hot dismantle starting valve", interval "from time to time" (RTA58TMM 0380-1, PDF p. 64). Two letters from the other maker give the same mark after the event: the branch pipe of the bad valve has been heated and its paint has changed colour (MANSL668 p. 2, MANSL715 p. 3). This engine's operating manual tells you to compare temperatures by feeling the pipes (OPS11 p. 53) but does not name this one.
- **A hiss.** "A hissing sound inside the bursting cap will indicate that a bursting disc has ruptured." (MANSL668 p. 2). Usually only one disc goes, at the cylinder with the bad valve (MANSL715 p. 3).
- **A drain that says nothing.** Just after a start, listen at the two drains of the main line: they should hiss as the pipe empties. At "finished with engine", push a steel rod through them (MANSL668 p. 6).

On this engine: a flame arrester and a bursting disc at each cylinder (diagram, OPS11 p. 340). The pipe is drained of water after every manoeuvring period (p. 237). Test the shut-off valve without starting: it opens "clearly audible" (p. 237).

### Slow turning before a start

- One full turn at least, at 5 to 10 rpm, on a little air. Not between two manoeuvres (OPS11 p. 50).
- The manual gives the reason as: "To ascertain that the running gear turns freely". It does not mention water. What water does is told in HUDSON2007: it leaked into one cylinder overnight, the engine was put on starting air without turning it first, the piston stopped dead on it, and one web of the crankshaft slipped 9.5 mm (row `frozen-back-into-line`).
- With the turning gear instead: ten minutes for one turn. While it is engaged a valve blocks the starting air (OPS11 pp. 50, 340).

### After a stop with something hot inside

- **Twenty minutes** before any crankcase door is opened. "The hot components should be permitted to cool down during at least 20 minutes, to prevent ignition due to the access of fresh air." (OPS11 p. 81; the same wait on pp. 42 and 46).
- If a door is still abnormally hot then, it stays shut (p. 46). Nobody stands before the relief valves meanwhile.
- Why air: hot oil mist in a closed crankcase can be too rich to burn. The open door thins it until it will. The second blast in such cases comes the same way, through a relief valve that did not close (CA69 pp. 17 to 20).

### What to show and what to test

- To show: a branch pipe whose paint is browned at one cylinder only is the whole story in one look. The two drains of the main line hiss for a few seconds after every start. The handwheel of the shut-off valve has three positions, closed, automatic and opened, and a locking lever holds it at automatic (OPS11 p. 237).
- To test: test points: 5 to 10 rpm on slow turning; at least 12 bar at the inlet, 24.5 at most (OPS11 p. 56); eight starts from 24.5 to 5.0 bar out of 12 m3 on the test bed (FD11 PDF p. 55).
- One sentence: "Half a teacup of oil in this pipe, and one valve that does not close."

## 3. Surge

### What it sounds like

- This engine's manual: "Short, loud howling with simultaneous pressure fluctuations on the air side." (OPS11 p. 147). With a cylinder out: "a loud sound", and the needle for the scavenge air swings widely (p. 82).
- So it is never one steady tone. The air turns back in the compressor, the pressure falls, it catches again, and back.
- Not to be confused with a turbocharger running away: that is a whine that climbs and does not stop (row `seven-seconds-of-whine`).

### What causes it

The engine takes less air than the compressor has to deliver at that pressure. From the maker of turbochargers (SCHIEMAN1996):

| Cause | What it does | Page |
|---|---|---|
| dirty nozzle ring and turbine | less way through, less efficiency; "compressor surging can also occur in the case of two-stroke engines" | p. 4 |
| warm water in the air cooler | air 10 C warmer costs 3 % of the flow; "Occasionally, this phenomenon is found to be the reason for surging." | p. 7 |
| fouled hull | much torque at low speed; written about four-stroke engines | p. 7 |
| dirty filter, dirty cooler, choked exhaust boiler | the way of the air is blocked | p. 22 |
| several chargers side by side, one worn or dirty | the others set the pressure, it cannot follow, its flow falls: "The charger in the worst condition may start surging." | p. 21 |

- He adds that "only extreme cases of airflow obstruction" do it alone (p. 22). The small losses come together.
- This engine's manual names two causes: "Overload, air deficiency", and "Cylinder fails (injection, exhaust valve drive)" (OPS11 p. 147). Another it warns of: too much grain when the turbine is cleaned; about half is enough (pp. 274, 275).
- **One cylinder cut:** the warning is in the book; on the maker's test bed at half load nothing happened (row `cut-one-listen-to-the-turbo`).
- **Heavy weather:** the propeller comes out of the water and goes back, the load jumps, the air cannot follow. We found this only on teaching sites, with no ship and no report behind it. Treat it as likely, not as shown.

### What is done first

1. Less load. "When surging begins, it is usual to first reduce the charge air pressure by reducing the engine output slightly or blowing off some air from the air receiver." (SCHIEMAN1996 p. 22). This manual: at short intervals or without pause, "the speed has to be suitably reduced" (OPS11 p. 82).
2. Then look for what has changed: filter, cooler, nozzle ring, cylinder by cylinder.
3. Not: carry on because it stopped by itself.

**Two books that seem to disagree.** The engine's manual says that an occasional howl "does not directly affect the engine, but the air flow rate is diminished" (OPS11 p. 147). The Japanese accident board prints: 「サージングは過給機の異常警報」, surging is the turbocharger's own alarm (JTSBENGINE PDF p. 19, our translation). Its two cases are small coastal ships with four-stroke engines:
- a tanker at 310 rpm. It howled now and then. They hesitated to slow down, it grew violent, the bearings wore on one side and the wheels touched the casing. At 280 to 285 rpm it had stopped (PDF p. 16).
- a chief engineer who had hardly ever met surging. He feared that washing the turbine would throw it out of balance, and overhaul was due next month. Ten days later the wheels touched (PDF p. 19).

Both books are right. One speaks for the engine, the other for the turbocharger.

### Our sum: one weak charger among four

`refs/notes/one_weak_charger.py`, on the compressor map of `analysis/turbo.py`. At full load each of the four has 15.1 % of flow in hand at equal pressure.

| What is worn | Efficiency lost | Flow left in hand |
|---|---|---|
| one of four, full load | about 8 % | none |
| all four alike, full load | the same, each | 14.4 %; exhaust before the turbines 477 C where it was 435 |
| one of four, half load | about 18 % | none |

So it is the difference between them that howls, not the wear. Limits:
- It is for a worn turbine. A dirty compressor moves the surge line itself, and the sum keeps that line still.
- The map is another turbocharger's (MET83, read off a figure in GUAN2014 and resized), so the figures are rough.
- It is steady flow. Pressure swings in the receivers eat part of the margin.
- Left out: the little extra air the other three must carry, and more gas slipping through a worn turbine.

### What to show and what to test

- To show: the visible sign is a needle that swings on the scavenge air gauge, and one of four chargers out of step with the other three. Nothing on the outside moves.
- To test: each cause above is a loss of flow at the same pressure. Your margin at full load is 15 % at equal pressure. A cooler 10 C warmer takes 3 of them. One worn charger among four gives its share to the others, so its own margin goes first. A surge should be a cycle and not a tone.
- One sentence: "It does not hurt the engine. It is telling you about itself."
