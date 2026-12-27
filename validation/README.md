# How far to trust the cycle

`analysis/cycle.py` works out one turn of the engine from its drawings and settings. This page says what it was fitted to, what it got right afterwards, and every place where it is wrong. All 242 comparisons are in `results.csv`; `summary.json` holds the same for programs.

## What it was fitted to

Four numbers, from one column of one shop test: an 11RT-flex96C at 100 % load, 5 July 2007 (FD11, PDF page 50).

| Number | Set by | Value |
|---|---|---|
| compression ratio | compression pressure | 18.9 |
| start of injection | firing pressure | 0.16 degrees after top |
| turbine area | scavenge pressure | 0.335 m2 for 14 cylinders |
| factor on the wall heat formula | fuel | 0.59 |

Compressor efficiency and speed come straight from the same column. The burning rate was fitted earlier to the pressure trace of a smaller sister engine, a 6RT-flex58T-B. Everything below was predicted.

## The registered prediction

> Fuel consumption lands within 5 % of the published curve. Scavenging and turbocharger match cause most of the error.

**The first half holds.** The worst of 21 readings on the maker's engines and two MAN engines is 3.5 % off (7K98MC at 75 % load). A fifth engine, a MAN 6S60ME-C8.5 tried after this page was first written, has one of six readings outside: 5.9 % too low at full load. Its sheet does not say what air or fuel the figures were corrected to.

**It holds only because one number was tuned on fuel.** With the metal's own heat in the walls and nothing tuned on fuel, full load burns 177.7 g/kWh against 173.3 measured, worst +8.1 % (see "The missing wall heat").

**It is a weak test anyway.** A flat 171 g/kWh, with no model at all, passes it too on the maker's own engines.

| Fuel error, % | Readings | Model, typical (rms) | Model, worst | Flat 171, typical | Flat 171, worst |
|---|---|---|---|---|---|
| 11RT-flex96C shop test | 7 | 2.1 | +3.4 | 2.5 | -3.8 |
| 11RTA96C of 1997 | 4 | 1.9 | +2.6 | 2.9 | +3.9 |
| two MAN B&W K98 engines | 9 | 2.9 | -3.5 | 4.6 | -8.2 |
| MAN 6S60ME-C8.5, tried last | 6 | 2.9 | -5.9 | 2.1 | -3.4 |
| all, with the 14-cylinder guarantee point | 27 | 2.5 | -5.9 | 3.3 | -8.2 |

On fuel the model earns its keep at quarter load on the MAN engines, where the constant is 7 to 8 % off and the model 2 to 3. On the test engine from 50 to 85 % load it earns nothing: 3.4, 2.4 and 1.3 % off, against 2.3, 2.5 and 2.2 for the constant. On the 6S60 the constant is better. What a constant cannot give at all is pressures, air, turbocharger speed, and what happens when something is cut out.

**The second half fails.** I put the measured scavenge pressure in place of the model's: the fuel error went from 2.5 to 2.6 % rms. With the compression pressure made right as well it is 2.5. The turbocharger match is where the pressures miss, but the fuel hardly notices.

What does carry it, from `sensitivity.json`:

- **The burning rate moves the fuel most.** Each uncertain number was moved to the ends of its range and the engine tuned again. Burning rate moves the untuned fuel readings by 2.6 % rms, scavenging 1.2, valve timing 0.7, the turbochargers 0.6, friction 0.5.
- **Seven eighths of the squared error is one constant per engine.** Both Sulzers come out 2.0 % too thirsty, the MAN engines 2.3 and 2.9 % too frugal. Take that out and 0.9 % is left. The MAN figures do not say what fuel or air they were corrected to, so part of it may not be the model's.

## Hits

| What | Model | Printed |
|---|---|---|
| Firing pressure, shop test, 50 to 110 % load | within 3.3 % | |
| Exhaust gas flow of a sister engine, 25, 50, 75, 100 % | <!--n validation/summary.json miss.11rt_flex96c.exhaust_gas_flow.25 +.1f-->+6.8<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c.exhaust_gas_flow.50 +.1f-->-2.7<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c.exhaust_gas_flow.75 +.1f-->-4.2<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c.exhaust_gas_flow.100 +.1f-->+0.1<!--/n--> % | carbon balance |
| Highest load with one of three turbochargers out | 62 % | about 66 % |
| Highest load with one of two out | 48 % | about 50 % |
| Start of injection | 0.16 degrees | +0.5 on the setting table, found after tuning |
| Shaft power, share of the fuel, 12RTA96C | 49.1 % | 49.3 % |

## Misses

Over 10 %, all of them:

| Engine | Load | What | Miss |
|---|---|---|---|
| 11RTA96C, 1997 | 100 % | heat into the piston crown, heat into the liner (from metal temperatures, see below) | <!--n validation/summary.json miss.sulzer_11rta96c_1997.heat_into_the_piston_crown.100 +.0f-->-53<!--/n-->, <!--n validation/summary.json miss.sulzer_11rta96c_1997.heat_into_the_liner.100 +.0f-->+31<!--/n--> % |
| 6S60ME-C8.5 | 25 to 100 % | compression pressure | <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.compression_pressure.25 +.0f-->-25<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.compression_pressure.35 +.0f-->-34<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.compression_pressure.50 +.0f-->-41<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.compression_pressure.70 +.0f-->-33<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.compression_pressure.75 +.0f-->-29<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.compression_pressure.100 +.0f-->-19<!--/n--> % |
| 6S60ME-C8.5 | 25 to 100 % | scavenge pressure | <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.scavenge_pressure.25 +.0f-->-17<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.scavenge_pressure.35 +.0f-->-22<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.scavenge_pressure.50 +.0f-->-20<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.scavenge_pressure.70 +.0f-->-23<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.scavenge_pressure.75 +.0f-->-21<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.scavenge_pressure.100 +.0f-->-16<!--/n--> % |
| 6S60ME-C8.5 | 35, 50 % | firing pressure | <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.firing_pressure.35 +.0f-->-14<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.firing_pressure.50 +.0f-->-15<!--/n--> % |
| 11RT-flex96C | 25 % | compression pressure | <!--n validation/summary.json miss.11rt_flex96c_all_firing.compression_pressure.25 +.1f-->+16.6<!--/n--> % |
| 11RT-flex96C | 25 % | firing pressure | <!--n validation/summary.json miss.11rt_flex96c_all_firing.firing_pressure.25 +.1f-->+16.0<!--/n--> % (<!--n validation/summary.json miss.14rt_flex96c_against_the_rt_flex96c_curve.firing_pressure.25 +.1f-->+15.5<!--/n--> on the maker's curve) |
| 11RT-flex96C, cylinder 7 cut | 50 % | compression, firing, scavenge pressure | <!--n validation/summary.json miss.11rt_flex96c_cylinder_7_cut_out.compression_pressure.50 +.1f-->-16.6<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c_cylinder_7_cut_out.firing_pressure.50 +.1f-->+12.0<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c_cylinder_7_cut_out.scavenge_pressure.50 +.1f-->-11.8<!--/n--> % |
| 11RT-flex96C, one turbocharger out | 66 % | compression pressure | <!--n validation/summary.json miss.11rt_flex96c_turbocharger_3_cut_out.compression_pressure.66 +.1f-->+15.6<!--/n--> % |
| 11RT-flex96C, sister engine | 70, 85 % | compressor flow | <!--n validation/summary.json miss.11rt_flex96c_sister_engine.compressor_flow_one_of_three_at_20_c.70 +.1f-->-10.6<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c_sister_engine.compressor_flow_one_of_three_at_20_c.85 +.1f-->-10.8<!--/n--> % |
| 7K98MC | 100, 75 % | turbocharger speed (frame size not known) | <!--n validation/summary.json miss.man_b_w_7k98mc.turbocharger_speed.100 +.1f-->+16.1<!--/n-->, <!--n validation/summary.json miss.man_b_w_7k98mc.turbocharger_speed.75 +.1f-->+11.3<!--/n--> % |
| 7K98MC | 50, 25 % | compression pressure | <!--n validation/summary.json miss.man_b_w_7k98mc.compression_pressure.50 +.1f-->-13.3<!--/n-->, <!--n validation/summary.json miss.man_b_w_7k98mc.compression_pressure.25 +.1f-->-11.8<!--/n--> % |
| 7K98MC | 50 % | exhaust pressure | <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_receiver_pressure.50 +.1f-->-12.1<!--/n--> % |
| 12K98ME-C | 100, 25 % | turbocharger speed | <!--n validation/summary.json miss.man_b_w_12k98me_c.turbocharger_speed.100 +.1f-->+11.4<!--/n-->, <!--n validation/summary.json miss.man_b_w_12k98me_c.turbocharger_speed.25 +.1f-->-14.2<!--/n--> % |
| 12K98ME-C | 50 % | exhaust, scavenge pressure | <!--n validation/summary.json miss.man_b_w_12k98me_c.exhaust_receiver_pressure.50 +.1f-->-15.2<!--/n-->, <!--n validation/summary.json miss.man_b_w_12k98me_c.scavenge_pressure.50 +.1f-->-10.6<!--/n--> % |

Two that a percentage hides:

- **What a dead cylinder costs.** With one of eleven cut at half load, each live cylinder burned about 18 % more than in the run with all firing, judging by the governor's fuel command. The model says 11. The two runs are eleven months and one engine apart, so some of that gap is not ours. See below for what it does to the speed.
- **Room to surge** at 85 and 100 % load: 18.6 and 15.3 %, against 23.4 and 19.4 on the maker's sheet.

Temperatures, in kelvin, worst first. The full list of 27 misses over 30 K is in `summary.json`.

| Engine | Load | Before turbine | After turbine |
|---|---|---|---|
| 12K98ME-C | 25 %, 50 % | <!--n validation/summary.json miss.man_b_w_12k98me_c.exhaust_before_turbine.25 +.0f-->+87<!--/n-->, <!--n validation/summary.json miss.man_b_w_12k98me_c.exhaust_before_turbine.50 +.0f-->+47<!--/n--> | <!--n validation/summary.json miss.man_b_w_12k98me_c.exhaust_after_turbine.25 +.0f-->+131<!--/n-->, <!--n validation/summary.json miss.man_b_w_12k98me_c.exhaust_after_turbine.50 +.0f-->+81<!--/n--> |
| 6S60ME-C8.5 | 25, 35, 50, 70, 75 % | <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.exhaust_before_turbine.25 +.0f-->+99<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.exhaust_before_turbine.35 +.0f-->+103<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.exhaust_before_turbine.50 +.0f-->+79<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.exhaust_before_turbine.70 +.0f-->+43<!--/n-->, <!--n validation/summary.json miss.man_b_w_6s60me_c8_5.exhaust_before_turbine.75 +.0f-->+33<!--/n--> | not printed |
| 7K98MC | 25 %, 50 %, 75 % | <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_before_turbine.25 +.0f-->+105<!--/n-->, <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_before_turbine.50 +.0f-->+81<!--/n-->, <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_before_turbine.75 +.0f-->+59<!--/n--> | <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_after_turbine.25 +.0f-->+125<!--/n-->, <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_after_turbine.50 +.0f-->+99<!--/n-->, <!--n validation/summary.json miss.man_b_w_7k98mc.exhaust_after_turbine.75 +.0f-->+59<!--/n--> |
| 11RT-flex96C | 100 %, 110 % | <!--n validation/summary.json miss.11rt_flex96c_all_firing.exhaust_before_turbine.100 +.0f-->-45<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c_all_firing.exhaust_before_turbine.110 +.0f-->-51<!--/n--> | <!--n validation/summary.json miss.11rt_flex96c_all_firing.exhaust_after_turbine.100 +.0f-->-17<!--/n-->, <!--n validation/summary.json miss.11rt_flex96c_all_firing.exhaust_after_turbine.110 +.0f-->-32<!--/n--> |
| 11RTA96C, 1997 | 50 % | <!--n validation/summary.json miss.sulzer_11rta96c_1997.exhaust_before_turbine.50 +.0f-->+41<!--/n--> | <!--n validation/summary.json miss.sulzer_11rta96c_1997.exhaust_after_turbine.50 +.0f-->+42<!--/n--> |

Heat balance of the 12RTA96C at full load: the scavenge air cooler takes 16.7 % of the fuel against 14.1 printed; water, oil and radiation together 7.4 against 11.2. A third of that last one is missing. MAN prints 8.7 for an engine of the same size, so the makers differ too.

## Cylinders cut: a spread, not a number

The governor holds the speed by giving the live cylinders more fuel, until one of its limits stops it. One limit rises with scavenge pressure, and ours comes out up to 23 % low at half load. So the limits are asked three times: with the air and the fuel at the worst, the middle and the best of what the tests read against the model (`governor_band` in `summary.json`, 14 readings of air, 8 of fuel).

| Cut, of 14, at full ahead | Middle | Lowest | Highest |
|---|---|---|---|
| one | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.1.rpm .0f-->98<!--/n--> rpm, <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.1.MW .0f-->72<!--/n--> MW | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.1.lowest_rpm .0f-->96<!--/n--> rpm | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.1.highest_rpm .0f-->99<!--/n--> rpm |
| two | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.2.rpm .0f-->82<!--/n--> rpm, <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.2.MW .0f-->41<!--/n--> MW | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.2.lowest_rpm .0f-->80<!--/n--> rpm, <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.2.lowest_MW .0f-->38<!--/n--> MW | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.2.highest_rpm .0f-->92<!--/n--> rpm, <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.2.highest_MW .0f-->58<!--/n--> MW |
| three | <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.3.rpm .0f-->71<!--/n--> rpm, <!--n validation/summary.json governor_band.full_ahead_with_cylinders_cut.3.MW .0f-->27<!--/n--> MW | the same | the same |

- **Two cut: do not trust the middle.** From 80 to 92 rpm the fuel asked for and the fuel allowed run 1 to 4 % apart, so a small error in our air decides where she settles. Until fault 30 was found we printed 78.7 rpm as if it were known.
- **One cut** costs nothing below about 85 to 90 % load. A second estimate, which scaled the 18 % above instead, got 60 to 65 %.
- **Three cut** is not a matter of air. Above 72 rpm the live cylinders would need more fuel than the governor's torque limit allows, 4 % more at 75 rpm, 11 % at 91. The blowers come on and off around that speed; we show them on.
- **The one test there is.** With one of eleven cut at half load the engine used <!--n validation/summary.json governor_band.share_of_the_allowed_fuel_used_with_one_of_eleven_cut.measured .0f-->96<!--/n--> % of the fuel its governor allowed for its air. The model says <!--n validation/summary.json governor_band.share_of_the_allowed_fuel_used_with_one_of_eleven_cut.ours .0f-->97<!--/n-->. That is two misses cancelling: she asked for 5 % more fuel than we say, and had 29 % more air. So a run like that counts for 5 % more air here, not for 29.
- **Not in the spread:** the limits are those of the 11-cylinder test engine, and the ship is taken to follow the propeller curve. A foul hull or a head sea moves her down.

## The missing wall heat

The cycle cannot say how much heat piston, cover and liner take, because its wall factor was tuned on fuel. Metal temperatures can. Sulzer measured them on the first 11RTA96C (54,340 kW at 90 rpm) and printed them with the bores drawn to scale. Steel of known thickness between two known temperatures gives the heat, and fuel never enters (`analysis/cycle_heat_split.py`, `heat_split.json`).

| kW a cylinder | From the metal | Cycle | Metal over cycle |
|---|---|---|---|
| piston crown | 217 (178 to 234) | 102 | 2.1 |
| liner | 185 (166 to 202) | 243 | 0.76 |
| cover, by remainder | 301 (234 to 344) | 142 | 2.1 |
| all walls, % of the fuel | 7.0 (5.8 to 7.8) | 4.9 | |

So the liner is not short of heat. The crown is, and probably the cover. Another 48 to 72 kW a cylinder reaches the jacket water from the exhaust in the valve cage, after it has left the cylinder; the cycle books that as exhaust. With both, water, oil and radiation come to 10.4 % of the fuel (9.2 to 11.2), between MAN's 8.7 and Sulzer's 11.2.

How solid each part is:

- **Crown:** the method, tried on the maker's own calculated temperatures, returns the heat of his printed isotherms within 4 % on four rings of bores and 12 % on the outermost.
- **Liner:** one factor cannot fit all six depths. The best leaves 27 K: 19 K too cold at the top ring, 44 K too hot 170 mm lower.
- **Cover:** no drawing in hand shows its cooling bores. Its figure is what the two makers' jacket water leaves over, with the crown's ratio in the middle.
- **Against it:** thermocouples in the cover rim of a 560 mm Sulzer saw a peak of about 1.2 MW/m2. The cycle as tuned gives 1.2 there, with the metal's heat 2.5. Either the rim is a cool spot, or the heat comes for longer and not harder than the formula says.

**I did not put this heat into the engine.** With it, and with nothing tuned on fuel, the test engine burns 177.7 g/kWh at full load against 173.3 measured. Over 19 readings the typical miss is 3.9 %, the worst +8.1 (test engine, 25 % load): the Sulzers come out 5 % too thirsty, the MAN engines 0 and 1. The first half of the registered prediction holds only because one number was tuned on fuel. Something else in the model wastes too much on the Sulzers; friction of 0.54 bar instead of 1.0 would close it, and no source says that.

The shape over load needs no tuning. At 50, 70 and 85 % load the heat into cover and liner is 0.68, 0.80 and 0.90 of full load; the cooling water on the test bed says 0.62, 0.78 and 0.81, MAN's rule 0.63, 0.78 and 0.89.

## Where it is weakest

- **Half load.** Scavenge pressure comes out 9 % low and compression pressure 10 % low on the test engine. An earlier note said "within about 3 % from 50 to 85 % load". That was true before the port height was corrected and is not true now.
- **Quarter load.** The valve timing below full load is that of the smaller sister. It shuts too early for this engine, hence the 17 %. The maker prints the setting for full load only, and there it agrees. I did not tune it away.
- **Heat into the walls.** The factor 0.59 is a closing number: it was set so that the fuel comes out right, so any other error ends up in it. The model puts 4.7 % of the fuel into the walls. Moving one other number at a time gives anything from 1.4 to 6.7. The metal says 7.0, and shares it out differently: see the missing wall heat.
- **Exhaust valve passage.** The model lets the gas through 451 mm less the spindle, scaled from a drawing, with a flow coefficient of 0.70 that is assumed and was never tuned. A service sheet prints 430 mm for the cage just above the seat (MSI2008, PDF page 83). With 430 the passage is 9 % smaller. I ran it, tuned again: exhaust 5 to 7 K hotter, room to surge 2 points less, scavenge pressure at half load 10.5 % low instead of 9.4, fuel error 2.6 % on the MAN engines instead of 2.9 and 2.0 on the Sulzers instead of 1.9. Nothing blind got clearly better and the turbocharger got worse, so the numbers stay. What the readings can see is area times coefficient, 0.105 m2; with 430 mm the coefficient would have to be 0.77.
- **Compression ratio and valve closing are a pair.** Five degrees of closing are worth about 1.2 in the ratio. Neither is known alone.
- **Below 25 % load** both codes find a balance, but no measurement checks it.
- **Air flow has two published values.** The carbon balance of the sister engine and its turbocharger sheet differ by about 10 %. The model sits on the first.

## The blind test

The MAN engines were run with our numbers, changing only bore, stroke, rod, cylinders, speed, power, rated firing pressure and the number of turbochargers. `blind_first_run_K98.csv` holds the very first answers. After that run I corrected one thing: the 7K98MC opens its valve with a cam, so the ramps follow the crank and not the clock. Nothing was fitted to either engine.

The 6S60ME-C8.5 is a later and longer engine with its own low-load setting, and our numbers do not suit it: it wants more scavenge pressure for its power, and at half load it shuts its valve about 33 degrees earlier than our table says. `analysis/README.md` shows what three readings from its own sheet mend, and what they do not.

## Checks on the arithmetic

- **By hand** (`analysis/cycle_hand.py`): indicated pressure 19.59 bar both ways; trapped mass 5.5 kg against 5.1; compression pressure without heat loss 141 bar against 136; air flow without blowdown 148 kg/s against 161.
- **Crank step:** from 0.5 to 0.125 degrees, firing pressure moves 0.03 % and fuel 0.001 %.
- **Two codes:** `cycle.py` and `page/src/physics/cycle.js` use different gas data and different solvers. On 170 numbers from two engines, 10 to 110 % load, they differ by at most 0.6 % (`two_codes.csv`). That shows the sums are right, not the physics.

## Run it

```
python3 analysis/cycle.py --load 0.75
python3 analysis/cycle_validate.py
python3 analysis/cycle_sensitivity.py
python3 analysis/cycle_heat_split.py
python3 analysis/two_codes.py
```

Every measured value is in a CSV here with its page and reading error. The scans themselves are not ours to pass on.
