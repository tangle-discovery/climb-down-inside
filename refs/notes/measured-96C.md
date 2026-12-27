# Measured numbers for the 96C engines, from outside the maker's brochures

Every number here was read by the writer from the page named. "Digitized" means read off a printed graph; the error is the reading error only. Images of the pages stay out of the repository.

## A. Shop test of the first RTA96C ever built (11RTA96C, Diesel United, Aioi, March to May 1997)

Source **DU1997**: "大形コンテナ船用ディーゼル主機関 DIESEL UNITED-SULZER RTA96Cの開発", TECHNO MARINE (Bulletin of the Society of Naval Architects of Japan) no. 822, December 1997, pp. 899-902. DOI 10.14856/technom.822.0_899. Free PDF: https://www.jstage.jst.go.jp/article/technom/822/0/822_KJ00002099661/_pdf/-char/ja

Exact words, p. 899: 「その初号機11RTA96CがDU相生工場にて約200時間の試験を実施し，1997年5月28日に公式陸上運転を終了した。」 (The first engine, 11RTA96C, ran about 200 hours of tests at the DU Aioi works and finished its official shop trial on 28 May 1997. My translation.)

### A1. Performance curves, figure 8, p. 902 (caption: 図8 一般機関性能 11RTA96C Pme=1.71 MPa)

Digitized from the 2848 x 4047 scan by marker centroid against the printed grid. Load in percent of the contract rating.

| Load % | Scavenge air, bar gauge | Exhaust before turbine, C | Exhaust after turbine, C | Turbocharger, rpm | Load indicator | Fuel rate against 100 % load, g/PSh | same, g/kWh |
|---|---|---|---|---|---|---|---|
| 25 | 0.24 | 340 | 301 | 4300 | 3.2 | +4.9 | +6.7 |
| 35 | 0.43 | 377 | 323 | 5410 | 3.8 | +3.2 | +4.3 |
| 50 | 0.90 | 360 | 281 | 7020 | 4.7 | +0.1 | +0.2 |
| 75 | 1.62 | 379 | 261 | 8880 | 6.0 | -3.6 | -4.9 |
| 85 | 1.96 | 384 | 259 | 9480 | 6.5 | -4.1 | -5.5 |
| 100 | 2.56 | 414 | 265 | 10460 | 7.3 | 0 (reference) | 0 |

Reading error: pressure 0.03 bar, temperature 4 C, turbocharger 60 rpm, fuel 0.3 g/PSh. The paper plots fuel only as a difference; it never prints the absolute rate. Gauge or absolute is not stated for the pressure; 0.24 at 25 % load can only be gauge.

**What 100 % means.** The graph gives mean effective pressure 1.71 MPa, not the engine's top rating of 1.82. JIME 32(2) 1997 p. 75 gives the engine as 「11RTA96C(53,300kw/72,480HP×94rpm)」. 53,300 kW at 94 rpm in eleven cylinders of 960 x 2500 is 17.10 bar, so that is the rating the curves belong to: 4845 kW a cylinder at 94 rpm. (The society's English bulletin, vol. 26 no. 2, 1998, gives 55,300 kW at 100 rpm for the ship; that would be 16.7 bar and does not fit the graph.)

Turbochargers: IHI-ABB VTR714D-32 (p. 901). 「100％運転時でのサージングマージンは15％以上を確保している」 (surge margin at 100 % held above 15 %, p. 902).

Table on p. 899 for the R1 rating of 1997: 5490 kW a cylinder, 100 rpm, mep 1.82 MPa, Pmax 14.2 MPa, mean piston speed 8.3 m/s.

### A2. Combustion chamber wall temperatures by position, figure 6, p. 902

Digitized; scale taken from the bore radius (480 mm = 348 px). The paper does not print the load for this figure; full load is the natural reading but is not stated.

| Place | Distance from the top ring's TDC line | Liner surface, C (middle of the printed band) |
|---|---|---|
| near the liner's top edge | 160 mm above | 275 |
| | 49 mm above | 234 |
| **top ring at TDC** | **0 (203 mm below the liner's top edge)** | **245 (band about 223 to 270)** |
| | 65 mm below | 225 |
| | 171 mm below | 186 |
| | 270 mm below | 180 |

Other surfaces in the same figure: cylinder cover near the valve seat 200 to 270, cover at the liner joint 320, piston crown flat at 370 to 400, bottom of the crown's cooling bores 150 to 200, exhaust valve face 590 in the middle and 540 at the rim. Reading error about 10 C.

Exact words, p. 901: 「ピストンクラウンの温度は約400℃以下でヒートスポットのないフラットな温度分布が実現できている。排気弁温度もまた600℃を下回る低い温度である。」

And on the design, p. 901: 「ライナ上部は冷却水による冷却であるが，中間部より下は空冷設計を適用しシリンダライナの低温腐食を防止すべく壁面温度の最適化を図っている。」 (The top of the liner is water cooled, but from the middle down it is air cooled, to keep the wall temperature right and prevent low-temperature corrosion. My translation.)

### A3. Strain-gauge stresses, figure 7, p. 902, N/mm2, static then dynamic

| Place the arrow points to | Static | Dynamic |
|---|---|---|
| cylinder liner, upper outside | +131 | +/-9 |
| cylinder jacket | +13 | +/-20 |
| fuel pump block or its support | +30 | +/-25 |
| column, crosshead guide region | +60 | +/-25 |
| bedplate top, main bearing side | -40 | +/-23 |
| bedplate below the main bearing | -10 | +/-28 |
| bedplate girder, lower inner corner | -70 | +/-15 |
| bedplate, lower outer corner | -10 | +/-10 |

The figure prints only arrows, so the names of the places are my reading.

### A4. Short rod, more side thrust

p. 900: 「機関高さを低く押さえるため，連接棒長さをできる限り短くした結果，連接棒長さ／クランク半径の比が小さくなりクロスヘッドガイドが受けるサイドフォースが大きくなる」 (To hold the engine's height down the rod was made as short as possible, so rod length over crank radius is small and the guides carry more side force.)

p. 901 on firing: 「等間隔着火か不等間隔着火のどちらが良いのか…検討し，等間隔着火が最良と判断した」: for eleven cylinders they weighed even against uneven firing and chose even.

## B. Torsional vibration of a 12RT-flex96C-B, measured on board (Hyundai-Samho container ship, 2006)

Source **LEE2009**: D. C. Lee and R. D. Barro, "A Study on the Torsional Vibration Characteristics of Super Large Two Stroke Low Speed Diesel Engines with Tuning Damper", Transactions of the Korean Society for Noise and Vibration Engineering 19(1), January 2009, pp. 64-75. https://koreascience.or.kr/article/JAKO200904033353520.pdf

Table 3, p. 72: 93,360 bhp at 102 rpm (5720 kW a cylinder, our rating), **mean indicated pressure 19.89 bar**, **"Ratio of connecting rod 0.434"** (crank radius over rod length, so the rod is 1250/0.434 = **2880 mm**), **"Reciprocating mass 17,834.0 kg/cyl"**, **firing order 1-9-11-4-3-8-10-6-2-7-12-5**.
Damper Geislinger D260/28: inner inertia 540 kgm2, outer 9760 kgm2, stiffness 57 MNm/rad, damping 240 kNms/rad, permissible elastic torque 653 kNm, 160 kW, 160 l/min. Propeller: 6 blades, 9700 mm, inertia 0.310E6 kgm2 in air, 0.422E6 kgm2 in water.

Table 4, p. 72, natural frequencies of the ship's whole shaft, cycles a minute:

| Mode | Calculated | Measured |
|---|---|---|
| one node | 196.81 | about 196 (3.27 Hz) |
| two node | 652.94 | about 684 (11.4 Hz) |
| three node | 790.84 | about 780 (13.0 Hz) |

Two-node mode without damper 74.73 rad/s, node between cylinders 6 and 7; equivalent inertia 283,708 kgm2 and stiffness 159 MNm/rad (p. 73). Ninth order meets the two-node mode at 74 to 76 rpm. Calculated ninth-order crankshaft stress 35 N/mm2 at 78 rpm without the damper, 7.8 N/mm2 at 73 rpm with it. Measured in the intermediate shaft: 1.8 N/mm2 at 75 rpm (calculated about 2.5).
Same paper, 12K98MC Mk6, Table 1 p. 69: 18,149 kg/cyl, ratio 0.413, mip 19.5 bar at 94 rpm, firing order 1-8-12-4-2-9-10-5-3-7-11-6, one node 165 cpm, two node 660 to 670, three node about 740.

A caution: the two 12-cylinder makers put their node and damper in the same place, but which end counts as cylinder 1 differs between them. Figure 12 puts cylinder 12 next to the damper (free end) for the Sulzer; figure 4 puts cylinder 1 there for the B&W.

## C. Peak and compression pressure on board, 7RT-flex96C

Source **ICC**: Wartsila, "Intelligent Combustion Control for Wartsila two-stroke RT-flex engines", brochure, https://wingd.com/media/5bshemh4/wartsila-icc.pdf, p. 3, figures 1 to 3, "SFOC measurements on board", "ISO corrected Firing Pressure". The text (p. 2) says the system was fitted to "two vessels powered by Wartsila 7RT-flex96C and 12RT-flex96C engines"; figure 3 names the 7RT-flex96C, figures 1 and 2 do not say which.

| Load % | Pmax open loop, bar | Pmax closed loop, bar |
|---|---|---|
| 35 | 85.6 | 88.5 |
| 43 | 96.7 | 101.4 |
| 50 | 105.4 | 111.4 |
| 76 | 136.9 | 138.6 |

Reading error 0.5 bar and 0.3 % load. Figure 3, all seven cylinders over two minutes: average **Pcomp 64.2 bar when average Pmax was 97 bar**, which on figure 2 is the 43 % load point (single cylinders 63 to 65.3 bar and 93 to 102 bar). The rating of the ship is not given.

## D. Fuel rate and scavenge air at slow load, 12RT-flex96C in service (built 2008, derated, 88,535 h)

Source **UCR2024**: University of California Riverside, "Measurement of Criteria Emissions from a Tier 1 Ocean Going Container Vessel", https://ww2.arb.ca.gov/sites/default/files/2024-06/MARAD%20Final%20Report%20UCR%20v01%20Gerner%20Maersk.pdf (76 pages). Engine 61,776 kW (table 2-2, p. 4).

Figure E-2, p. 60, class-stamped trial curve of fuel rate, digitized (+/-1.5 g/kWh). Appendix D's legend (p. 53) names circles "SSUK de-active", squares "SSUK active", so the lower line is with one turbocharger cut out:

| Load % | all turbochargers, g/kWh | one cut out, g/kWh |
|---|---|---|
| 10 | 201 | 200 |
| 25 | 191 | 187 |
| 50 | 183 to 184 | 175 to 176 |

Warning: the report's own body uses 0.254 kg/kWh at 25 % load (table 2-2) and the fit y = 2E-05x2 - 0.004x + 0.3387 (figure E-3), which does not agree with its own figure E-2. Use figure E-2.

Control-room screens photographed under way at 22 % load, 59.4 rpm (figures D-2 and D-3, pp. 55-56; soft photographs, last digits uncertain): scavenge receiver 0.2 bar gauge and 45 C, ambient 1024 mbar and 20 C, compressor outlet 39 C, three turbochargers at about 3330, 3270 and 3300 rpm, auxiliary blowers running, mean exhaust after the cylinders about 284 C with cylinders 11 to 40 C apart, turbine inlet about 343, 329 and 356 C, turbine outlet about 308, 304 and 321 C.

## E. Running below idle, 12RT-flex96C shop test, Diesel United, June 2004

Source **DU2004**: "電子制御コモンレール式低速舶用主機 - Diesel United-Sulzer RT-flex型機関", Journal of the JIME 39(12), 2004, pp. 872-878. https://www.jstage.jst.go.jp/article/jime2001/39/12/39_12_872/_pdf/-char/ja

- p. 875: 「12RT-flex96Cで7rpmでの安定した回転を実現している」 (stable running at 7 rpm, on one injector of three a cylinder).
- p. 875: 「性能試験の結果では全シリンダ間の排気温度差は10℃以内に押えることができた」 (exhaust temperatures of all cylinders within 10 C of each other on test).
- p. 874: 3e8 test cycles on the rail valve, equal to six and a half years at sea.
- p. 875, figure 5: a real cylinder pressure trace of an RT-flex against crank angle with rail pressure, injection pressure and needle lift, no pressure scale. Read off: compression peak at TDC, dip near 5 degrees, second peak near 12 degrees; needle opens about 2 degrees and shuts about 17 degrees. Which engine and load is not printed.
- p. 876, figure 6: measured exhaust valve lift, 6RT-flex58T-B: opens near 120 degrees at every load; shuts near 270 degrees at 75 to 100 % load, some 15 to 25 degrees earlier at 50 % and 25 % load.

## F. One turbocharger cut out, 8RT-flex96C-B, measured

Source **WCH2014**: "Slow Steaming - Opportunities and Challenges", Journal of the JIME 49(1), 2014, pp. 52-60, figure 11, p. 58 ("Measured fuel consumption savings on a 8RT-flex96C-B with one of two turbochargers cut off"): saving about 7 g/kWh at 25 % load, 10 at 35 %, 12.5 at 45 %, 11.5 at 50 %. p. 58: scavenge pressure rises by "up to 1.2 bar".

## G. The same first engine at a second rating: absolute fuel rate, cylinder pressures, and the load behind the wall temperatures

Source **WNSD1997**: R. Demmerle, "Sulzer RTA84C and RTA96C engines: The reliable driving forces for large, fast containerships", Wartsila NSD Switzerland, Winterthur, October 1997, 51 pages (print code 23.86.07.40). Copy read: https://www.dieselduck.info/machine/01%20prime%20movers/Sulzer%20SRTA84C-96C.pdf . Page numbers are the printed ones; PDF page = printed + 1.

This is the engine of section A (11RTA96C, Aioi, May 1997), measured at the maker's R3 point: 54,340 kW at 90 rpm, 18.2 bar mean effective pressure. Turbochargers: four ABB VTR714D-32 (p. 41). Three points were run: the contract rating (53,300 kW, 94 rpm, 17.1 bar), R3, and R3 power at 100 rpm (16.4 bar). The engine was not run at its top rating R1 (pp. 39-40).

### G1. Performance curves at R3, figure 58, p. 41

Digitized at 400 dpi from the centre of the red curves against the printed grid; the axis fits leave 0.2 bar, 0.01 bar, 2 C and 0.1 g/kWh.

| Load % | Pmax, bar | Compression pressure, bar | Scavenge air, bar gauge | Before turbine, C | After turbine, C | Fuel, g/kWh | Valve body centre, C | Valve seat, C |
|---|---|---|---|---|---|---|---|---|
| 25 (see note) | 70 | 46 | 0.29 | 327 | 288 | 174.4 | 575 | 289 |
| 50 | 97 | 69 | 0.90 | 347 | 278 | 167.5 | 563 | 294 |
| 75 | 130 | 101 | 1.77 | 356 | 246 | 164.6 | 561 | 292 |
| 85 | 142 | 114 | 2.14 | 370 | 246 | 164.9 | 562 | 299 |
| 100 | 143 | 134 | 2.79 | 400 | 257 | 169.4 | 574 | 314 |

**Note on the left end.** The grid line labelled 25 does not sit where a straight scale would put 25; by the spacing of 50, 75 and 100 it stands at about 30 % load. The row follows the printed label. Use it with care.

Not stated in the figure: whether pressures are gauge or absolute, the fuel's heating value, the ambient conditions. The scavenge pressure of 0.29 can only be gauge.

The exhaust valve body is as hot at the slowest load as at full load (575 and 574 C) and coolest in the middle.

### G2. Wall temperatures, with the load printed

p. 45: "The surface temperature on the liner running surface is less than, or equal to 240 °C for the position where the top ring is at top dead centre (TDC)." Figure 62, p. 44, says the measurements are at R3, 54,340 kW, 18.2 bar, 90 rpm. The highest liner temperature is 285 C with a variation of +/-20 C round the bore, close to the joint with the cover. Piston crown 375 +/-20 C, its cooling bores below 205 C (p. 43); cover about 315 C, up to 350 C at the liner joint (p. 43); valve below 585 C in the centre and 540 C at the rim, seat 315 C (p. 45).

This settles, as far as it can be, the open point in A2: the curve there looks like the same figure, and the load is R3.

### G3. This engine had insulating tubes in its liner

p. 45: "Along the stroke, the temperature is kept sufficiently high above the dew point that any corrosive attack can be avoided by applying insulating tubes of CMCR-dependent lengths into the liner cooling bores."

So the 240 C belongs to a liner **with** tubes. The maker's review of March 2008 lists for new engines "Optimised surface temperatures on the cylinder liner without any insulation or insulating tubes" (p. 17) and says that chromium-ceramic rings in all grooves allow "lower liner temperatures" (p. 18; https://engine.od.ua/ufiles/Wartsila-20091.pdf). A model of a 2008 engine should not be tuned to 240 C without saying so.

### G4. Stresses, vibration, bearings

- Liner stresses round the cooling bores, static then dynamic, N/mm2, figure 64, p. 45: +123 +/-9, +131 +/-9, +99 +/-7, +50 +/-6, +161 +/-7 (bottom of the bores), +62 +/-8, +93 +/-11 (outer fillet). Figure 63, p. 44, repeats the engine stresses of A3 and marks the +/-28 at the bedplate as calculated, not measured.
- Vibration at cylinder top level at 53,300 kW, 94 rpm, figure 66, p. 47: three points, 10.7 to 13.6 mm/s rms, 0.46 to 0.67 mm amplitude.
- Torsion on the test bed, p. 46: criticals at 72.5 rpm (8th order) and 96.7 rpm (6th order). Both are 580 cycles a minute. The shaft was coupled to the test-bed brake, not to a propeller.
- Main bearing load with and without the bending of the crankshaft in the sum: figure 24, p. 19. With bending the load swings up to the horizontal on one side; without it, it stays lower. Relevant for any bearing model that treats the shaft as rigid.
- Crank throw in millimetres, figure 19, p. 18: pin and journal 990 diameter, throw pitch 1680, **404 between the webs (the pin length), web thickness 410**. That leaves 1680 - 404 - 2 x 410 = 456 of free journal. (An earlier version of this line called both numbers webs; that was my misreading.)

## H. A sister engine of 840 mm bore: wall temperature down the whole stroke, the water dew line beside it, and the wear

Not this engine. The Sulzer RTA84T (840 mm bore, 3,150 mm stroke) is the nearest engine we found with a wall temperature given for the whole stroke. Two sources, and a third that needs our own scale.

**Sources.** LALIC2012: Lalic, Komar, Dobrota, "Structural Modifications for Improving the Tribological Properties of the Cylinder Unit in Two-stroke Slow Speed Marine Diesel Engines", Transactions on Maritime Science 1(2), 2012, p. 91, figs. 2 and 3, reprinted there from a Wartsila paper, "The TriboPack for Sulzer RTA engines", which we have not found. https://www.toms.com.hr/index.php/toms/article/download/26/19 . RTA84T2004: Wartsila, "Sulzer RTA84T Technology Review", June 2004, p. 16. https://engine.od.ua/ufiles/Wartsila-20182.pdf . Both figures are vector drawings, so the points below are the plotted points, not readings by eye.

### H1. Wall temperature, C

Position is per cent of the stroke below the top ring's TDC line.

| Early liner ("MK1") | | Insulated liner | | Dew line | |
|---|---|---|---|---|---|
| -4.3 | 254 | -1.6 | 273 | | |
| -1.8 | 210 | 0.0 | 272 | 0.5 | 185 |
| 0.6 | 207 | 1.7 | 254 | 2.9 | 185 |
| 3.0 | 199 | 5.0 | 223 | 6.4 | 181 |
| 6.5 | 188 | 8.7 | 215 | 10.8 | 170 |
| 10.9 | 180 | 12.7 | 209 | 17.2 | 157 |
| 17.2 | 167 | 20.7 | 188 | 24.2 | 143 |
| 24.2 | 151 | 28.3 | 172 | 31.0 | 133 |
| 31.1 | 136 | 32.1 | 166 | 43.6 | 121 |
| 43.7 | 123 | 37.5 | 172 | 56.1 | 112 |
| 56.2 | 109 | 46.2 | 164 | 68.7 | 106 |
| 68.7 | 98 | 54.8 | 144 | 73.3 | 102 |
| 73.4 | 100 | 57.8 | 133 | 77.8 | 100 |
| 77.9 | 102 | 62.2 | 119 | 86.2 | 97 |
| 86.2 | 108 | 74.0 | 106 | | |
| 98.2 | 101 | 85.8 | 100 | | |

**What load?** LALIC2012 does not say. The insulated curve can be placed all the same. RTA84T2004 p. 16 shows "Surface temperatures measured on the combustion chamber components of the RTA84T-B at full-load R1 rating", with five points on the liner. Scaled by the bore, they stand at -1.6, 0, 1.7, 5.1 and 8.7 % of stroke, and the hot edge of the band reads 274, 275, 252, 220 and 210 C. Same places, and within 5 C of the insulated curve. So we take the insulated curve as **measured, full load, 18.5 bar mean effective pressure**. That is our inference. For the early liner neither load nor method is stated.

**Which dew line?** LALIC2012's text says water. We checked: with the cylinder pressure estimated from 140 bar and an assumed compression ratio of 17, a single steam share of 11 to 12 % fits every point from 10 % of the stroke down, and about 8 % at the top. The steam pressure along the line falls twelvefold, as the gas pressure would. An acid line would be much flatter. So it is water, in rather wet gas.

### H2. Wear beside it, mm in 1,000 hours, LALIC2012 fig. 3

The height axis has no numbers; the share below is of the distance between the first and last point.

| Down the liner, % | 1 | 2 | 6 | 21 | 26 | 41 | 56 | 67 | 75 | 89 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| early liner | 0.33 | 0.44 | 0.31 | 0.27 | 0.17 | 0.23 | 0.31 | 0.36 | 0.35 | 0.27 | 0.11 |
| insulated | about 0.03 | 0.00 | 0.05 | 0.08 | 0.06 | 0.06 | 0.03 | 0.05 | 0.07 | 0.05 | 0.04 |

Two readings, and they pull apart. The **lower** peak of wear sits about where the early wall is on or under the water line (56 to 73 % of the stroke, down to 8 C under). The **upper** peak, the worst, sits where the wall is 15 to 22 C **above** it. Water can be the whole story in the middle, not at the top. The two liners also differ in more than insulation: the package had better water separators and drains, a higher coolant entry and new rings.

### H3. Two loads, inferred: Sulzer's patent of 1991

EP 0509956 B1, figs. 3 and 4, draw the running surface temperature over the height of the liner at 100 and 50 % load, with the usual cooling (B) and with a divided, controlled flow (C), beside the dew line of water (D). **There are no numbers on the temperature axis and no engine is named.** But line D of fig. 3 is the dew line of H1: one straight scale lays it on those points within 1 C at most of them, 2.5 at worst above 70 % of the stroke and 5 below. With that scale, and assuming fig. 4 uses the same one:

| % of stroke | usual cooling 100 / 50 % load | controlled 100 / 50 % | water line 100 / 50 % |
|---|---|---|---|
| 1 | 232 / 170 | 217 / 193 | 184 / 173 |
| 5 | 206 / 155 | 206 / 185 | 183 / 173 |
| 13 | 168 / 135 | 187 / 166 | 167 / 155 |
| 31 | 133 / 113 | 157 / 139 | 133 / 127 |
| 55 | 117 / 102 | 130 / 124 | 113 / 108 |

A check on the assumption: the two water lines imply that the gas pressure at 50 % load is 0.74 to 0.86 of that at full load, which is reasonable for an engine that holds its pressure up. Still, this is a patent drawing scaled by us. Use it as a trend to compare with (about 60 C lost at the top ring with fixed cooling, about 25 C with controlled), never as a measurement to tune to.
