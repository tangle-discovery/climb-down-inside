# Your own engine: what to replace first

The cycle in this folder was fitted to one engine, a Wärtsilä-Sulzer RT-flex96C. It will run for any two-stroke with ports at the bottom and one exhaust valve at the top. `tools/variant.py` scales every number from ours, and the scaled numbers are guesses. These five readings from your engine replace the guesses that matter most.

| | Read on your engine | It sets, in your engine file | If the guess is off by | the pressures and fuel move by |
|---|---|---|---|---|
| 1 | scavenge pressure at full load | turbine area, `turbo.turbine_area` | 12 % | 9.3 % |
| 2 | compression pressure at full load | compression ratio, `gas_exchange.compression_ratio` | 1.5 | 5.4 % |
| 3 | when the exhaust valve shuts, at each load | `gas_exchange.valve_close` | 8 degrees | 4.4 % |
| 4 | firing pressure at full load | start of injection, `combustion.injection_start` | 1.5 degrees | 3.4 % |
| 5 | one pressure trace over a turn | burning rate, `combustion.mix_constant` | 25 to 30 % | 3.4 % |

The last column is the typical change of scavenge, compression and firing pressure and fuel, taken together, at 25, 50, 75 and 100 % load. It is for the engine worked through below. On our own engine the same five come out on top, with the pressure trace third. The full list of twelve is `python3 analysis/other_engine.py --rank`.

**If you only care about fuel, the order is another one.** Friction (2.8 %) and heat into the walls (2.7 %) come first, and you cannot read either off a gauge. So check the fuel, do not tune on it, unless you have to.

## One engine, start to finish

A MAN 6S60ME-C8.5: six cylinders, 600 x 2400 mm, 9,930 kW at 90.4 rpm. We had never used it. Its shop test is printed as points in a paper from Chalmers University (HOSSEINI2026 in `refs/sources.json`). They are in `validation/sheet_6S60ME-C8.csv`; copy that file and put your own readings in.

You need Python with numpy, scipy and numba, and node. With numba the four steps take about a minute together. Without it step 2 alone takes more than four.

**1. Make the engine** from its nameplate and its rated firing pressure. Run from the top folder.

```
python3 tools/variant.py --bore 0.6 --stroke 2.4 --cylinders 6 --speed 90.4 --bmep 16.2 --pmax 162 --name 6S60ME-C8.5 --out /tmp/6s60.json
export ENGINE_JSON=/tmp/6s60.json
```

**2. Hold it against the sheet.** Only the firing pressure at full load has been used so far.

```
python3 analysis/other_engine.py validation/sheet_6S60ME-C8.csv
```

**3. Set three numbers from the full load row:** readings 1, 2 and 4 of the table.

```
python3 analysis/other_engine.py validation/sheet_6S60ME-C8.csv --full
```

**4. Set two angles at each other load:** reading 3, and the injection timing with it. The sheet does not print the angles. The tool finds the ones that give the printed ratio of compression to scavenge pressure and of firing to compression pressure.

```
python3 analysis/other_engine.py validation/sheet_6S60ME-C8.csv --part
```

Typical miss over the six loads, after each step:

| | Nameplate only | Full load row | Angles too |
|---|---|---|---|
| scavenge pressure | 15.7 % | 8.5 % | 8.4 % |
| compression pressure | 26.1 % | 17.8 % | 8.4 % |
| firing pressure | 10.2 % | 11.5 % | 8.4 % |
| exhaust before the turbine | 61 K | 53 K | 55 K |
| fuel | 2.7 % | 2.3 % | 2.2 % |

And the last step beside the sheet:

| Load | Scavenge bar | Compression bar | Firing bar | Before turbine C | Fuel g/kWh |
|---|---|---|---|---|---|
| 25 % | 1.29 / 1.43 | 64 / 71 | 100 / 111 | 302 / 232 | 180.1 / 177.0 |
| 35 % | 1.46 / 1.74 | 72 / 86 | 108 / 128 | 337 / 240 | 175.7 / 174.9 |
| 50 % | 1.97 / 2.06 | 97 / 102 | 138 / 144 | 327 / 280 | 169.6 / 170.0 |
| 70 % | 2.73 / 2.92 | 108 / 115 | 145 / 155 | 343 / 315 | 166.8 / 167.7 |
| 75 % | 2.89 / 3.03 | 111 / 116 | 149 / 156 | 349 / 328 | 166.2 / 170.0 |
| 100 % | 3.72 / 3.72 | 136 / 136 | 162 / 162 | 387 / 380 | 167.1 / 175.0 |

Ours first, the sheet second. Fuel and exhaust temperature were never used to set anything.

## What to read out of it

- **Good:** the full load row alone halves the error in scavenge pressure. The fuel is within 2.3 % at five of six loads.
- **Found on the way:** below 70 % load this engine shuts its exhaust valve near 127 to 130 degrees before top centre, against 95 at 70 %. That is its low-load setting, and it was not in the paper.
- **Not mended:** the turbocharger. At part load it still gives 4 to 16 % too little scavenge pressure, and the exhaust is 20 to 100 K too hot. Our map belongs to another make and size. If you have your own compressor map, put it into `analysis/turbo.py`.
- **Not mended:** fuel at full load, 4.5 % too low. The paper does not say what fuel or air the 175 g/kWh was corrected to.
- **Check first if yours will not fit:** gauge or absolute pressure. The sheet must be absolute.

`validation/README.md` lists this engine too, with the turbine sized for its air instead of scaled from ours. There the fuel at full load is 5.9 % too low, before anything is set.

## Cylinders cut on your engine

`cycle.governed(engine, 1.0, cylindersCut=2)` gives the speed the governor allows, and `band`, the lowest and highest it could be. The limits and the bands are four rows under `governor` in `engine.json`. They come from Sulzer test sheets: replace `torque_limit` and `scavenge_limit` with your governor's settings, and `air_band` and `fuel_band` with what your own sheet reads against the model. With `air_band` left as it is, the spread is ours and not yours.
