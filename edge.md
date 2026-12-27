# The edge: when does the liner sweat acid, and what is the cheapest way out?

> At what slow load does the liner fall below the acid's dew point, and what is the cheapest way out?

Read these two first, they were here before us: Cordtz, Mayer, Eskildsen and Schramm of the Technical University of Denmark computed acid settling on the liner of a large two-stroke at 25 and 100 % load in 2015 (CORDTZ2015), and acid and water together at 25 % in 2017 (CORDTZ2017). Links in `refs/sources.json`. (Added 2026-12-24T03:48:55Z; the predictions below were written before.)

## The prediction, written before any run

Written 2026-12-24T01:53:54Z, before the liner model existed, before any fuel, oil or dew-point figure was looked up, and saved on its own before the first run. This repository does not carry that history, so the order rests on our word.

"Falls below" needs a place. The place is the wall at the top ring's turning point, at the crank angle when the ring uncovers it, because that is where liners wear out. The gas pressure and water content are those of the same instant.

| Sulphur in fuel | Load at which the top-ring wall drops below the acid dew point |
|---|---|
| 0.1 % | never above 10 % load |
| 0.5 % | about 25 % |
| 2.7 % | about 50 % |
| 3.5 % | about 55 % |

1. The middle of the stroke will be below the acid dew point at **every** load once sulphur is 0.5 % or more. Full load does not save it; the pressure there is lower, but so is the wall.
2. The wall will stay above the **water** dew point down to 10 % load, except in the last tenth of the stroke above the ports.
3. Cutting out a turbocharger saves fuel, about 3 g/kWh at 25 % load, and makes the acid **worse**, because a higher cylinder pressure lifts the dew point by more than the hotter gas lifts the wall.
4. The cheapest way out will be the load-controlled jacket water bypass, near 0 g/kWh, worth 15 to 25 K on the wall. Second, raising the jacket outlet by 5 to 10 K. More cylinder oil will cost 200 to 500 dollars a day at 25 % load and will not move the dew point at all; it only pays for the damage. Changing to 0.5 % fuel will cost ten times more than any of them.
5. No single lever will clear 3.5 % sulphur at 25 % load. It will take the bypass and the oil together.

What would prove this wrong: a crossing load more than 15 points from the table, a turbocharger cut-out that dries the wall, or an oil that costs less than the bypass.

## A second prediction: cold wall, or pressure held up?

Written 2026-12-24T02:09:04Z, before the liner model existed. By now I had read the leads listed below, so this one is informed; the first was not.

In 1977 D. W. Golothan of Shell told the Institute of Marine Engineers that slow running should *cut* acid wear: the jacket water stays at the same temperature, so the wall hardly changes, while lower cylinder pressure lowers the dew point. After 2008 the fleet slowed down and its liners dissolved. The test: run the margin (wall minus acid dew point, where the top ring turns) at 25, 50, 75 and 100 % load twice with one wall model, (A) firing pressure falling with load as in an engine with fixed timing, (B) this engine's own pressure curve.

My prediction, from a hand estimate only: a fourfold fall in pressure lowers the acid dew point by about 35 K, but the wall falls by nearer 100 K because heat flux falls to about a third. So **A gets wetter too as load drops**, and B is worse than A by only 5 to 15 K at 25 % load. If that is what comes out, Golothan's mistake was the wall, not the dew point. He may still have been right about the amount of acid per hour, since less sulphur burns; I expect the acid per kilowatt-hour to rise in both.

## A third prediction: what flipped it?

Written 2026-12-24T02:09:24Z, before the liner model existed. In the 1970s ships that slowed down reported *less* liner wear; after 2008 they reported liners eaten by acid. Which change did it? The plan: one engine of the late 1970s and this one through the same model, then swap one factor at a time in both directions and average over every order of swapping (a Shapley split), so that no interaction hides in the order.

"Acid load" here means sulphuric acid condensing on the upper liner at 25 to 50 % load, divided by the alkali the cylinder oil brings in the same time. My guess at each factor's share of the rise:

| Factor | Predicted share |
|---|---|
| (a) firing and compression pressure held up at part load | 35 % |
| (b) trapped pressure and spare air from better turbochargers | 15 % |
| (c) liner and jacket temperature | 20 % |
| (d) sulphur in the fuel | about 0, perhaps slightly negative |
| (e) oil feed rate and alkalinity | 25 % |
| (f) longer stroke, lower speed, more time per turn | 5 to 10 % |

I expect (a) and (b) to be hard to tell apart, because a better turbocharger is what holds the compression pressure up. I expect the old engine to be wet as well, only less so: the 1970s reports would then be about the *sum* of acid and abrasion falling with load, not about a dry wall.

## A fourth prediction: water joins the acid

Written 2026-12-24T03:10:08Z, before the liner model existed and before any dew point was computed here. This one is informed: I had read the notes on file, among them the wall temperatures of the RTA84T with the water dew line beside them, Mitsubishi's cliff at 140 C and the Danish papers of 2015 and 2017. The figures below come from hand estimates only (steam share of the burned gas 6 to 8 %, wall falling with heat flux towards an 80 C coolant).

The place is the same as in the first prediction: the wall at the top ring's turning point, at the instant the ring uncovers it. "Upper liner" is the first fifth of the stroke.

1. **Which comes first as load falls?** Acid, always. The acid dew point lies above the water dew point at every load and every sulphur content here, so there is no load at which water condenses at the top ring and acid cannot.
2. **At which loads does water join?** At the top ring at about 35 % load and below, with charge air of ordinary humidity; the band is 20 to 50 %. That contradicts line 2 of the first prediction, which says the upper wall stays clear of the water line down to 10 %. I expect that line to be wrong.
3. **In the middle of the stroke** (40 to 70 %) the wall is under the water line at some crank angle at every load, full load included.
4. **How much?** At 25 % load and 2.7 % sulphur, more than ten times as much water as acid by mass on the upper liner in each turn. At 75 % load less water than acid there.
5. **Does water rather than acid do the eating at the lowest loads?** No, not alone. If the sulphur is set to nothing at 10 % load, I expect more than half of the computed metal loss to go with it. Water spreads the acid, thins it to the strength that bites cast iron hardest and washes the oil; it is the carrier, not the eater.
6. **What dries the wall?** Warming it by 15 to 20 C will cut the water on the upper liner at 25 % load by more than half and the acid by less than a quarter.

What would prove this wrong: water at the top ring at 60 % load or none at 15 %; less than ten times the acid's mass at 25 %; or a metal loss at 10 % load that hardly moves when the sulphur is taken away.

### Added to the fourth prediction: water carried over, and Mitsubishi's ten ships

Written 2026-12-24T03:16:08Z. No wall temperature, no condensation and no wear has been computed yet. By now I had computed bare dew points from published vapour pressure tables for round pressures (at 100 bar with 6 % steam, water 159 C), so the numbers here lean on those.

| | Load at which water first condenses at the top ring | Wall there at that load |
|---|---|---|
| 0.5 % and 3.5 % sulphur, ordinary humidity | about 35 % for both, less than 3 points apart, because sulphur does not touch the water line | about 150 C |
| the same with water carried over from the air cooler | about 50 % | about 160 C |

**The ten ships** (wall 129 to 157 C, wear falling tenfold near 140 C). They are one engine type, so moving the dew line shifts them all together, and neither margin can sort them better than the wall temperature itself does. What can be asked is where the cliff stands. I expect it within 10 C of the water line at the pressure those derated engines ran at, and 60 C or more under the acid line. If the cliff stands 25 C or more from the water line, water is not what makes it.

(2026-12-24T03:16:34Z: the file name fell out of the line above when it was saved. The ten ships are in `refs/notes/slow-steaming-two-eras.md`, section 4. Nothing else was changed.)

## What came out

Written 2026-12-24T03:48:55Z, after the runs. No prediction above was changed; this part judges them. The numbers come from `analysis/liner.py` and stand in `analysis/liner.json`. Parts 3 to 6 were added at 2026-12-24T04:08:21Z. Changed at 2026-12-24T04:33:48Z, after fault 35 in `faults.md` and a second reading of the sources: the outside check in part 1 now shows the water too, two verdicts on the middle of the stroke went from wrong and half to cannot say, part 3 says what hangs on the steam, and the claim in part 5 is smaller.

### 1. At what slow load does the liner fall below the acid's dew point?

**By the time you are slow, the top of the liner is already wet with acid, on every fuel we tried.** The question expects a threshold somewhere on the way down. The threshold sits so high that a slow ship is always far below it. The predicted table was wrong on all four lines, by 28 to 50 points of load.

| Sulphur | Predicted | Computed, wall fitted to six measured depths | Computed, wall tuned on one depth | Band, 10 to 90 % of the draws | Verdict |
|---|---|---|---|---|---|
| 0.1 % | below 10 % | <!--n analysis/liner.json headline.cross_s01 .0f-->60<!--/n--> % | <!--n analysis/liner.json headline.cross_s01_one_point .0f-->83<!--/n--> % | <!--n analysis/liner.json headline.cross_s01_low .0f-->43<!--/n--> % to never dry | wrong |
| 0.5 % | 25 % | <!--n analysis/liner.json headline.cross_s05 .0f-->70<!--/n--> % | <!--n analysis/liner.json headline.cross_s05_one_point .0f-->93<!--/n--> % | <!--n analysis/liner.json headline.cross_s05_low .0f-->50<!--/n--> % to never dry | wrong |
| 2.7 % | 50 % | <!--n analysis/liner.json headline.cross_s27 .0f-->81<!--/n--> % | never dry | <!--n analysis/liner.json headline.cross_s27_low .0f-->61<!--/n--> % to never dry | wrong |
| 3.5 % | 55 % | <!--n analysis/liner.json headline.cross_s35 .0f-->83<!--/n--> % | never dry | <!--n analysis/liner.json headline.cross_s35_low .0f-->63<!--/n--> % to never dry | wrong |

"Never dry" means that the wall is under the acid line at full load too.

**What survives the band and what does not.** Every doubt was drawn at once, 4,000 times: the heat film on the liner, 25 C of plain error in the wall at full load, 1 to 10 % of the sulphur turning into SO3, three dew point formulas, and whether the SO3 forms at once or late in the stroke. At 25 % load the wall was under the acid line in every draw for 0.5, 2.7 and 3.5 % sulphur, and in all but <!--n analysis/liner.json headline.dry_draws_quarter_s01 .0f-->3<!--/n--> of the 4,000 for 0.1 %. That claim stands. The crossing load does not: anything from the forties to beyond full load fits what we know, so do not steer a ship by the table. The heat film moves the crossing by 40 points or more, the choice of dew point formula by 11 to 15.

**How much acid is another matter, and there we miss by a factor of <!--n analysis/liner.json headline.koh_miss .1f-->6.7<!--/n-->.** At 25 % load and 2.7 % sulphur our acid would use up <!--n analysis/liner.json headline.koh_used .1f-->6.3<!--/n--> mg of the oil's alkali (as KOH) for each kWh. MAN's own feed sweep at that load and sulphur, on a 9S90ME-C8.2, used up about 42 (MAN2014SE p. 8, our reading of the graph: oil fed times the alkali that was gone from it). Our <!--n analysis/liner.json headline.acid_quarter .1f-->2.0<!--/n--> mg of acid a turn in each cylinder could be <!--n analysis/liner.json headline.acid_quarter_low .1f-->0.5<!--/n--> to <!--n analysis/liner.json headline.acid_quarter_high .1f-->6.9<!--/n--> within the band, and even the top of that is only half of what MAN's oil met. Either more sulphur turns to SO3 beside the wall than the exhaust shows, or the oil takes acid straight from the gas and the blow-by. Sulphur dioxide is not the likely thief: its reaction with the oil's limestone was measured and found "insignificant in a marine diesel engine application" (LEJRE2019 p. 127). We do not know which. So "wet" is firm and "how wet" is not.

**The one outside check: the acid fits, the water comes out at half or less.** The DTU group worked out what settles on three given walls of a 4T50ME-X at 25 % load with 0.5 % sulphur and dry air (CORDTZ2017 fig. 7; we read the graph). We gave our sum their engine and their walls. In mg a turn, acid for calm and for fully stirred gas:

| Their wall at the ring line | Acid, theirs | Acid, ours | Water, theirs | Water, ours | Water, our sum fed with their own dew curve |
|---|---|---|---|---|---|
| hot, 163 C | 0.13 to 0.29 | <!--n analysis/liner.json headline.dtu_acid_hot .2f-->0.14<!--/n--> to <!--n analysis/liner.json headline.dtu_acid_high_hot .2f-->0.27<!--/n--> | about 0.9 | <!--n analysis/liner.json headline.dtu_water_hot .1f-->0.1<!--/n--> | <!--n analysis/liner.json headline.dtu_water_own_dew_hot .1f-->0.1<!--/n--> |
| middle, 150 C | 0.14 to 0.31 | <!--n analysis/liner.json headline.dtu_acid_middle .2f-->0.15<!--/n--> to <!--n analysis/liner.json headline.dtu_acid_high_middle .2f-->0.28<!--/n--> | 3 | <!--n analysis/liner.json headline.dtu_water_middle .1f-->1.8<!--/n--> | <!--n analysis/liner.json headline.dtu_water_own_dew_middle .1f-->1.6<!--/n--> |
| cold, 135 C | 0.14 to 0.31 | <!--n analysis/liner.json headline.dtu_acid_cold .2f-->0.15<!--/n--> to <!--n analysis/liner.json headline.dtu_acid_high_cold .2f-->0.28<!--/n--> | 35 to 37 | <!--n analysis/liner.json headline.dtu_water_cold .0f-->15<!--/n--> | <!--n analysis/liner.json headline.dtu_water_own_dew_cold .0f-->17<!--/n--> |

Colder wall, far more water: both say so. How much, we do not get right. The steam in our gas is not the cause: their own dew curve in our sum gives the same shortage. We have not found the cause.

**This check was wrong until 04:30 on 24 December 2026.** It first gave <!--n analysis/liner.json headline.dtu_water_from_crown_hot .0f-->4<!--/n-->, <!--n analysis/liner.json headline.dtu_water_from_crown_middle .0f-->12<!--/n--> and <!--n analysis/liner.json headline.dtu_water_from_crown_cold .0f-->35<!--/n--> mg of water, as if we flooded a wall that they keep nearly dry. We had hung their walls from the crown of the piston. Their paper counts depth from where the rings start to slide, 11 cm lower on that engine. We only looked because the water did not fit, and the repair costs us the cold wall, which had seemed to match. One more thing is our reading of their p. 10: they never take free water off the wall again, so we compare with the most water that lay on ours during the stroke. By the time the exhaust valve opens, nearly all of ours has dried off.

**Who said it before us.** Cordtz and others at DTU set walls of 170 C for 25 % load and 210 C for full load against the dew point in 2015 and found acid settling at both (CORDTZ2015, PDF p. 7). In 2017 they wrote that the "liner temperature is generally lower than the sulfuric acid dew point" and that acid settles all through the expansion stroke (CORDTZ2017, PDF p. 20). That is our sentence, nine years earlier. MAN B&W gave higher pressure over a wider load range as the reason for hotter jacket water in June 1987 (MAN1987SL), and a colder wall at low load in 2014 (MAN2014SE p. 9). WinGD aims its cooling at keeping the wall above the dew point of **water** (WINGD437 p. 8), not of acid; our reading is that they had given up the acid line. What we add is the load at which this one engine crosses, with its band. Somebody may have printed that too: we looked through three web searches, the papers named here, the CIMAC guideline of 2017 and the notes in `refs/notes/slow-steaming-two-eras.md`, and did not find it done.

### 2. Water joins the acid

| Prediction | Came out | Verdict |
|---|---|---|
| Acid condenses before water as load falls, always | acid from <!--n analysis/liner.json headline.cross_s05 .0f-->70<!--/n--> % load down (0.5 % sulphur), water from <!--n analysis/liner.json headline.water_six_points .0f-->30<!--/n--> to <!--n analysis/liner.json headline.water_one_point .0f-->44<!--/n--> % | right |
| Water joins at the top ring at about 35 % load, band 20 to 50 % | <!--n analysis/liner.json headline.water_six_points .0f-->30<!--/n--> % with the wall on six depths, <!--n analysis/liner.json headline.water_one_point .0f-->44<!--/n--> % on one; band <!--n analysis/liner.json headline.water_low .0f-->18<!--/n--> to <!--n analysis/liner.json headline.water_high .0f-->64<!--/n--> % | right |
| With water carried over from the air cooler, about 50 % | <!--n analysis/liner.json headline.carried_six_points .0f-->36<!--/n--> and <!--n analysis/liner.json headline.carried_one_point .0f-->49<!--/n--> % | half: right only on the colder wall |
| First prediction, line 2: the wall stays clear of the water line down to 10 % load | the top ring's line is under it from <!--n analysis/liner.json headline.water_six_points .0f-->30<!--/n--> to <!--n analysis/liner.json headline.water_one_point .0f-->44<!--/n--> % load down | wrong |
| Middle of the stroke under the water line at every load | the model says clear of it by 12 to 30 C at 40 to 60 % of the stroke even at 10 % load, but its wall is not to be trusted there. On the RTA84T the measured wall did dip under its water line (`refs/notes/measured-96C.md`, H1) | cannot say |
| First prediction, line 1: middle of the stroke under the acid line at every load from 0.5 % sulphur | the model says yes at 40 and 60 % of the stroke, and at half stroke only below 75 % load; same doubt | cannot say |
| At 25 % load more than ten times as much water as acid on the upper fifth | <!--n analysis/liner.json headline.water_over_acid .1f-->0.4<!--/n--> times on six depths, <!--n analysis/liner.json headline.water_over_acid_one_point .1f-->2.6<!--/n--> times on one | wrong |
| At 75 % load less water than acid there | 0.12 against 0.33 mg a turn | right |

**Why two lines stay open.** At full load our wall falls to 154 C at 40 % of the stroke, climbs to 183 at 60 % and drops to 146 at 70 %. The wall measured on an RTA84T falls steadily there, and ours reads 29 to 44 C too hot against it. The hump comes from a film of still air that we assumed in the gap between liner and jacket. Until a drawing or a measured wall replaces that guess, the model has no say on the middle of the stroke.

Water is a matter of a few degrees. Ten degrees on the wall decide whether there is none or several times the acid's weight, which is why the two walls differ so much in the last lines.

### 3. The cheapest way out at 25 % load

**Lead most of the cooling water round the liner instead of through it: the wall warms by about 15 C and it burns no extra fuel.** That is what we would do first on this ship.

It does not lift the wall over the acid line; at 3.5 % sulphur the wall stands <!--n analysis/liner.json headline.short_35 .0f-->81<!--/n--> to <!--n analysis/liner.json headline.short_35_one_point .0f-->96<!--/n--> C below it, and nothing on this list closes that gap. The acid that settles hardly changes either. What changes is its strength. Under about <!--n analysis/liner.json headline.cliff_quarter .0f-->134<!--/n--> C at the top ring's line, water condenses and thins the acid to the strength that eats cast iron; ten degrees warmer the acid stays above 70 %, which iron stands far better. Our 4,000 draws put the wall on the wrong side of that edge in <!--n analysis/liner.json headline.flooded .0f-->51<!--/n--> % of cases as she is and in <!--n analysis/liner.json headline.flooded_bypass .0f-->20<!--/n--> % with the bypass.

At 25 % load, 2.7 % sulphur, 24 hours. Fuel at 581 dollars a tonne (Singapore, 23 December 2026).

| Way out | Wall | Fuel, g/kWh | Dollars a day | Chance that water floods the ring line | Wear, mm in 1,000 h, colder and warmer wall |
|---|---|---|---|---|---|
| as she is | | | | <!--n analysis/liner.json headline.flooded .0f-->51<!--/n--> % | <!--n analysis/liner.json headline.wear_quarter .2f-->0.10<!--/n--> and <!--n analysis/liner.json headline.wear_quarter_warm_wall .2f-->0.16<!--/n--> |
| **bypass, 85 % of the water round the liner** | +15 C (MAN2014SE p. 9; our own model says 27 to 31) | 0 | 0 | <!--n analysis/liner.json headline.flooded_bypass .0f-->20<!--/n--> % | <!--n analysis/liner.json headline.wear_bypass .2f-->0.02<!--/n--> and <!--n analysis/liner.json headline.wear_bypass_warm_wall .2f-->0.06<!--/n--> |
| bypass and jacket outlet at 90 C | +20 C (same page) | 0 | 0 | <!--n analysis/liner.json headline.flooded_hot .0f-->13<!--/n--> % | 0.02 and 0.05 |
| insulating tubes in the bores | +14 to 18 C, our guess of a tube | 0 | 0, but every liner has to come out | <!--n analysis/liner.json headline.flooded_tubes .0f-->21<!--/n--> % | 0.02 and 0.06 |
| one turbocharger of four cut out | <!--n analysis/liner.json headline.cut_wall .0f-->-2<!--/n--> C | <!--n analysis/liner.json headline.cut_g .1f-->-2.5<!--/n--> | saves <!--n analysis/liner.json headline.cut_usd .0f-->695<!--/n--> | 50 % | 0.06 and 0.13 |
| injection two degrees later | +1 C | +<!--n analysis/liner.json headline.later_g .1f-->2.4<!--/n--> | <!--n analysis/liner.json headline.later_usd .0f-->657<!--/n--> | 40 % | 0.11 and 0.16 |
| half as much cylinder oil again (now <!--n analysis/liner.json headline.oil_base .0f-->360<!--/n--> kg a day) | 0 | 0 | <!--n analysis/liner.json headline.oil_low .0f-->321<!--/n--> to <!--n analysis/liner.json headline.oil_high .0f-->811<!--/n--> | <!--n analysis/liner.json headline.flooded .0f-->51<!--/n--> % | 0.02 and 0.02 |
| oil of BN 100 instead of 70 | 0 | 0 | 30 to 320, price step assumed | <!--n analysis/liner.json headline.flooded .0f-->51<!--/n--> % | 0.02 and 0.03 |
| fuel of 0.5 % sulphur | 0 | 0 | <!--n analysis/liner.json headline.low_sulphur_low *0.001 .0f-->7<!--/n--> to <!--n analysis/liner.json headline.low_sulphur_high *0.001 .0f-->17<!--/n--> thousand | <!--n analysis/liner.json headline.flooded .0f-->51<!--/n--> % | 0.01 and 0.01 |

**What hangs on the steam.** The table leans on water, and water is what we get least right. The amount turns out not to matter for the edge: with 2.5 times as much free water, which is what the Danish cold wall gathers, it moves by less than one degree. The dew point does matter. So we ran the whole table again with a quarter of the steam taken out. That brings our water line at the ring on the Danish engine from <!--n analysis/liner.json headline.dtu_dew_top .0f-->139<!--/n--> to <!--n analysis/liner.json headline.dtu_dew_top_drier .0f-->129<!--/n--> C, against their <!--n analysis/liner.json headline.dtu_dew_top_theirs .0f-->131<!--/n-->.

| | Chance of flooding, as she is and with the bypass | Wear as she is, mm in 1,000 h | Wear with the bypass |
|---|---|---|---|
| our gas | <!--n analysis/liner.json headline.flooded .0f-->51<!--/n--> and <!--n analysis/liner.json headline.flooded_bypass .0f-->20<!--/n--> % | <!--n analysis/liner.json headline.wear_quarter .2f-->0.10<!--/n--> and <!--n analysis/liner.json headline.wear_quarter_warm_wall .2f-->0.16<!--/n--> | <!--n analysis/liner.json headline.wear_bypass .2f-->0.02<!--/n--> and <!--n analysis/liner.json headline.wear_bypass_warm_wall .2f-->0.06<!--/n--> |
| a quarter less steam | <!--n analysis/liner.json headline.drier_flooded .0f-->29<!--/n--> and <!--n analysis/liner.json headline.drier_flooded_bypass .0f-->7<!--/n--> % | <!--n analysis/liner.json headline.drier_wear .2f-->0.02<!--/n--> and <!--n analysis/liner.json headline.drier_wear_warm_wall .2f-->0.06<!--/n--> | <!--n analysis/liner.json headline.drier_bypass .2f-->0.02<!--/n--> and <!--n analysis/liner.json headline.drier_bypass_warm_wall .2f-->0.03<!--/n--> |

The first choice stays the bypass: free, and with the outlet at 90 C on top it dries the wall more than anything else on the list. What it buys does not stay. In the drier gas it cuts wear 1.3 to 2.2 times instead of 2.6 to 5, because there is less harm to undo. The gains in print, 2.5 and 4 times, sit nearer to our own gas. Cutting out a turbocharger is the only line that saves money, in both gases, but it does not dry the wall.

What the pipe and valve for the bypass cost is not on file, so "cheapest" means running cost. This engine's manual allows 80 C at the jacket outlet, not 90 (OPS11, sheet 0250-1). Oil prices come from two weak sources that stand 1,780 and 4,500 dollars a tonne apart (OILPRICE2026, EVISCO). The wear figures lean on the law in part 6.

| Prediction | Came out | Verdict |
|---|---|---|
| Cheapest: the bypass, near 0 g/kWh, 15 to 25 C on the wall | 0 g/kWh; 15 C published, 27 to 31 by our model, which is known to give too much | right |
| Second: jacket outlet raised, 5 to 10 C | 5 C published on top of the bypass, 13 by our model | right |
| More cylinder oil costs 200 to 500 dollars a day and does not move the dew point | <!--n analysis/liner.json headline.oil_low .0f-->321<!--/n--> to <!--n analysis/liner.json headline.oil_high .0f-->811<!--/n--> for half as much again | half: the price can be higher |
| 0.5 % fuel costs ten times more than any of them | <!--n analysis/liner.json headline.low_sulphur_low *0.001 .0f-->7<!--/n--> to <!--n analysis/liner.json headline.low_sulphur_high *0.001 .0f-->17<!--/n--> thousand dollars a day, some twenty times the oil | right |
| A turbocharger cut out saves about 3 g/kWh | <!--n analysis/liner.json headline.cut_g .1f-->-2.5<!--/n-->; about 7 was measured on a sister with one of two cut out (JIME4952, fig. 11) | right |
| and makes the acid worse | dew point <!--n analysis/liner.json headline.cut_dew .0f-->-3<!--/n--> C, wall <!--n analysis/liner.json headline.cut_wall .0f-->-2<!--/n--> C: no change worth the name. With two of four cut out the dew point does rise, by 3 to 6 C | wrong |
| No single lever clears 3.5 % sulphur at 25 % load; it takes bypass and oil together | none clears the acid line, and the pair does not either. For wear the pair is what works: <!--n analysis/liner.json headline.hard_neither .2f-->0.58<!--/n--> mm in 1,000 h falls to <!--n analysis/liner.json headline.hard_bypass .2f-->0.10<!--/n--> with the bypass, <!--n analysis/liner.json headline.hard_oil .2f-->0.05<!--/n--> with the oil, <!--n analysis/liner.json headline.hard_both .2f-->0.02<!--/n--> with both | half |
| Warming the wall by 15 to 20 C cuts the water on the upper liner by more than half and the acid by less than a quarter | acid by 1 to 9 %; water by 86 % on the colder wall, by 29 % on the warmer one, which has little to lose | half |

**The edge at 140 degrees.** In the mid 1980s Mitsubishi's ten ships wore ten times faster below about 140 C than above it, forty degrees under the acid line their makers quoted (KAHAKU2007 p. 207). In our model the place where water floods the acid is at <!--n analysis/liner.json headline.cliff_quarter .0f-->134<!--/n--> C with this engine's gas at 25 % load and <!--n analysis/liner.json headline.cliff_half .0f-->146<!--/n--> C at 50 %. With a quarter less steam it moves to <!--n analysis/liner.json headline.drier_cliff .0f-->124<!--/n--> and <!--n analysis/liner.json headline.drier_cliff_half .0f-->135<!--/n--> C, so 140 lies about as far from one gas as from the other. Nothing was tuned to that place. Their gas pressure is not on file, so ours stands in for it.  That the acid at the top is thinned by water, and that the wall decides how much, is in CORDTZ2017 (PDF p. 20); that weaker acid eats iron faster is Yahagi 1987 and Amblard, both read in LEJRE2019 (pp. 31 to 32). Laying the three over each other is our step; we did not find it done.

| Prediction | Came out | Verdict |
|---|---|---|
| Mitsubishi's edge lies within 10 C of the water line and 60 C or more under the acid line | 140 C against a water line of 147 to 149 when the ring uncovers the place (156 to 162 at its highest) and an acid line of 213 to 220 | right |

### 4. Cold wall, or pressure held up?

**It is the cooling wall, not the pressure held up, that lets the acid in.** Golothan took the wall for nearly constant when a ship slows down. In our model it falls by 84 C on this engine and by about 60 on one of his time.

Margin at the top ring's line, wall minus acid dew point, 2.7 % sulphur, wall tuned on one depth:

| Load | (A) pressure left to fall, fixed timing | (B) this engine's own curve |
|---|---|---|
| 75 % | <!--n analysis/liner.json headline.margin_A_75 .0f-->-26<!--/n--> C | <!--n analysis/liner.json headline.margin_B_75 .0f-->-36<!--/n--> C |
| 50 % | <!--n analysis/liner.json headline.margin_A_50 .0f-->-52<!--/n--> C | <!--n analysis/liner.json headline.margin_B_50 .0f-->-59<!--/n--> C |
| 25 % | <!--n analysis/liner.json headline.margin_A_25 .0f-->-92<!--/n--> C | <!--n analysis/liner.json headline.margin_B_25 .0f-->-94<!--/n--> C |

| Prediction | Came out | Verdict |
|---|---|---|
| Both get wetter as load falls | yes, by about 90 C from full to quarter load | right |
| B is worse than A by 5 to 15 C at 25 % load | by 1.5 C there; by 6 at half load and 10 at 75 % | half: right way round, too small at 25 % |
| The dew point falls by about 35 C with the pressure, the wall by nearer 100 | the wall by 84 C; the dew point does not fall at the instant the ring uncovers the place: 214 C at full load, 220 at a quarter. A slow engine has burned more of its fuel by then, and more of its sulphur turns to SO3 (3.65 against 2.7 %, CORDTZTHESIS2015) | half |
| Acid for each kWh rises in both | threefold in both | right |

### 5. What flipped it?

**In our model the oil pump flipped it, as long as nobody turned the old pump down.** The old one counted turns: each stroke got the same oil, so a slow ship oiled more for each kWh. The new ones follow the load (MAN's rule, MAN2011SL) or the mean pressure (the standard setting in this engine's manual, OPS11 PDF pp. 285 and 288). A kWh then gets the same oil, or a fifth more at half load on a sister's shop test (FD11 PDF p. 50), while it brings two to three times the acid.

One half of this is fairly firm: slowing down hurts the new engine more than the old one in eleven of twelve cases, two old walls, three ways to feed the old engine and two to feed the new one (`refs/notes/liner_checks.json`). The odd one out has a hot old wall and an old pump that already followed the load. The other half, that the old engine got better, is not firm.

We put a B&W K90GF of 1973 and this engine through the same model. Slowing from full load to 25 to 50 % multiplies the ratio of acid to alkali by **<!--n analysis/liner.json headline.slow_old .2f-->0.88<!--/n-->** on the old engine and by **<!--n analysis/liner.json headline.slow_new .2f-->2.72<!--/n-->** on the new one with MAN's rule, **<!--n analysis/liner.json headline.slow_new_tested .2f-->2.00<!--/n-->** with this engine's own setting. That is the reversal in one line. At 75 % load, where the ships of 1977 reported less wear, the old engine's ratio is unchanged and its acid for each hour falls by 9 %; on the new engine the ratio has already grown 1.6 times. Split over all 720 orders of swapping:

| Changed | Share of the reversal, MAN's rule | This engine's own setting | Range over six other sets of guesses |
|---|---|---|---|
| how the oil pump follows the engine | <!--n analysis/liner.json headline.flip_e .0f-->62<!--/n--> % | <!--n analysis/liner.json headline.flip_e_tested .0f-->48<!--/n--> % | 0 to 89 % |
| bore, stroke and speed: a hot wall at full load that has something to lose | <!--n analysis/liner.json headline.flip_f .0f-->34<!--/n--> % | <!--n analysis/liner.json headline.flip_f_tested .0f-->47<!--/n--> % | 20 to 91 % |
| liner film and jacket water | <!--n analysis/liner.json headline.flip_c .0f-->1<!--/n--> % | <!--n analysis/liner.json headline.flip_c_tested .0f-->2<!--/n--> % | -44 to 36 % |
| level of pressure, turbocharger | <!--n analysis/liner.json headline.flip_b .0f-->1<!--/n--> % | <!--n analysis/liner.json headline.flip_b_tested .0f-->1<!--/n--> % | -5 to 2 % |
| timing and valve closing that hold the pressure up | <!--n analysis/liner.json headline.flip_a .0f-->0<!--/n--> % | <!--n analysis/liner.json headline.flip_a_tested .0f-->1<!--/n--> % | 0 to 1 % |
| sulphur, 3.0 to 2.7 % | <!--n analysis/liner.json headline.flip_d .0f-->1<!--/n--> % | <!--n analysis/liner.json headline.flip_d_tested .0f-->1<!--/n--> % | 1 to 3 % |

**How far to trust this.** We chose this measure after seeing the first runs; the prediction below used another. If the old pump too had fed by load, both engines would get worse when slowed, the old one <!--n analysis/liner.json headline.slow_old_by_load .1f-->1.8<!--/n--> times and the new one 2.7: no reversal. So the flip needs old pumps that were driven by the engine's turns and left alone. The first is in print, ten years before those ships: the "normal cylinder lubricators" feed "only in proportion to the speed" (SORENSEN1964, PDF p. 11; also HARROLD2014, PDF p. 3, and MAN2011SL p. 3). The same page says that M.A.N. had just taught the pumps of its turbocharged engines to follow the load, so not every engine of the 1970s counted turns. That nobody turned them down is our assumption. By 1990 B&W's letter for this very K90GF allowed it (SL90261), and then the old engine gets worse too, <!--n analysis/liner.json headline.slow_old_turned_down .2f-->1.24<!--/n--> times. Nor did every old ship do better: an abstract of 1978 has a tanker at 55 % load where some liners wore twice as fast (OSTI6390573). The old wall was set to the middle of 140 to 175 C, measured on another make (BAKERCASALE1976). At 175 C the old engine too gets a little worse when slowed, 1.24 times.

**The prediction, judged in its own measure:** acid on the upper liner over alkali, at 25 to 50 % load, new engine against old. It rose only <!--n analysis/liner.json headline.level_ratio .2f-->1.16<!--/n--> times, so shares of "the rise" mean little; the factors say more.

| Prediction, share of the rise | Came out: averaged over all orders, this change multiplies it by | Verdict |
|---|---|---|
| (a) pressure held up at part load, 35 % | <!--n analysis/liner.json headline.level_a .2f-->1.01<!--/n--> | wrong |
| (b) turbochargers and pressure level, 15 % | <!--n analysis/liner.json headline.level_b .2f-->0.78<!--/n-->, it helps | wrong |
| (c) liner and jacket temperature, 20 % | <!--n analysis/liner.json headline.level_c .2f-->1.00<!--/n--> | wrong |
| (d) sulphur, about 0, perhaps slightly negative | <!--n analysis/liner.json headline.level_d .2f-->0.90<!--/n--> | right |
| (e) oil feed and alkalinity, 25 % | <!--n analysis/liner.json headline.level_e .2f-->1.35<!--/n-->, the largest | half: right that it counts, not that pressure counts more |
| (f) stroke, speed, time, 5 to 10 % | <!--n analysis/liner.json headline.level_f .2f-->1.21<!--/n-->, the second largest | wrong |
| The old engine is wet as well, only less so | wet, by 54 C at full load; but not less so: at 25 % it stands 111 C under the acid line, the new one 94 | half |

**Who said parts of it before.** Shell wrote in 2014 that oiling at the least rate that follows the load is a risk at low load, and that MAN had moved the point where oil follows the turns up to 50 % load (GGS2014). As we read it, the cure of the 2010s was to go back to what the old pump did by nature. We searched the web twice more for anybody who splits the reversal into causes, after the few dozen searches listed in `refs/notes/slow-steaming-two-eras.md`, and did not find it done. Papers behind paywalls and most theses we have not seen.

### 6. Wear over the hours

**At 25 % load and 2.7 % sulphur the bore loses <!--n analysis/liner.json headline.wear_quarter .2f-->0.10<!--/n--> to <!--n analysis/liner.json headline.wear_quarter_warm_wall .2f-->0.16<!--/n--> mm in 1,000 hours, against 0.03 to 0.05 at 75 to 100 % load.** The law has three tuned numbers, each on one published figure: MAN's feed sweep for the amount of acid, 0.03 mm in 1,000 h of RTA96C engines in service (RTA14, PDF p. 2) for the rubbing, and Mitsubishi's three coldest ships for the bite.

| Prediction or check, not tuned | Came out | Verdict |
|---|---|---|
| Taking the sulphur away at 10 % load removes more than half of the metal loss | 95 % of it: water carries the acid, it does not eat alone | right |
| Warming the wall by 15 to 20 C cuts wear, published 2.5 times (GGS2014) and 4 times (WG67_2016) | <!--n analysis/liner.json headline.warm_low .1f-->2.6<!--/n--> to <!--n analysis/liner.json headline.warm_high .1f-->5.0<!--/n--> times | right |
| Normal wear at high load under 0.1 mm in 1,000 h (MAN2014SE p. 7) | 0.03 to 0.05 | right |
| Oil against wear in service, 2.6 times for half the feed (KUROSAWA1992) | 1.4 times | wrong |
| RTA84T, early liner, 0.44 mm in 1,000 h with the top at 207 C (LALIC2012 figs 2 and 3) | 0.04 | wrong, ten times short |
| Mitsubishi's ten ships by our count of alkali | none of them should have worn: their oil brought 2.5 to 4.5 times what the acid needed | wrong |

The misses point one way. Counting alkali for the whole cylinder is too kind: what counts is whether it reaches the spot. And above the water line our law sees only rubbing, while a real engine still wore there. The page's hours counter runs on this law through `page/src/physics/wear.js`, which stays within 15 % of the Python at twelve states we tried; its limits between sound, polished, clover-leaf and scuffed are assumed.
