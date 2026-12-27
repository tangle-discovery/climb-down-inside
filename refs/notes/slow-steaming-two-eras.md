# Slow steaming, twice: the numbers on file

In the 1970s some ships that slowed down wore their liners less. After 2008 the ones that slowed down dissolved them. This note holds what was read, with page, so the model can be run on both and disagree if it wants to.

"Digitized" means read off a printed graph by pixel centroid. Where a number is not on file it says so. Nothing here has been tested against the model by me.

## 1. An engine of the 1970s

### 1a. Sizes and ratings

Source **DRA**: Jørn Dragsted, "The First 50 Years of Turbocharged 2-Stroke, Crosshead, Marine Diesel Engines", CIMAC, 2013. https://www.cimac.com/cms/upload/history/Dragsted_History_Booklet_2013.pdf (the live link gave 404 on 24 December 2026; read from the Wayback copy). PDF page = printed page + 2.

| Engine | Year | Bore x stroke, mm | BHP a cylinder | rpm | mep, bar | Pmax at full load, bar | PDF page |
|---|---|---|---|---|---|---|---|
| Sulzer RND90 | 1973 table | 900 x 1550 (stroke not on this page) | 2900 | 122 | 10.4 | 84 | 39 |
| Sulzer RND90M | 1976 | 900 | 3350 | 122 | 12.3 | 92 | 39 and text |
| B&W K90GF | 1973 table | 900 x 1800 | 3410 | 114 | 11.6 | 90 | 39, 44 |
| MAN KSZ90/160A | 1973 table | 900 x 1600 | 3330 | 122 | 11.8 | 90 | 39 |
| Sulzer RND105 | 1969 | 1050 x 1800 | 4000 | 108 | 10.5 | not given | 30 |
| Sulzer RLA90 | 1977 | 900 x 1900 | 3600 | 98 | 13.4 | 100 | 53 |
| Sulzer RLB90 | 1980 | 900 x 1900 | see 1b | see 1b | 14.33 | 117 (graph), 120 (text) | 50, 51 |
| B&W L90GFCA | about 1979 | 900 x 2180 | | 97 | 12.9 | 95 | 49 |

The RND90 stroke of 1550 mm is the figure everyone gives; I did not read it on these pages, so treat it as assumed.

### 1b. The one with curves: Sulzer RLB90, about 1980

DRA figure 80, PDF p. 51, printed p. 49, caption "RLB90 engine performance with the VIT mechanism. (Sulzer)". Digitized. The printed 50, 85 and 100 % marks fall at mep 9.0, 12.85 and 14.33 bar, which is the propeller law (mep goes as load to the 2/3) to within 0.3 %; the other loads are placed by the same law.

| Load % | mep, bar | Pmax, bar | Compression, bar | Pmax over compression | Scavenge air, bar gauge | Exhaust in, C | Exhaust out, C | Air, kg/kWh | Fuel, g/kWh |
|---|---|---|---|---|---|---|---|---|---|
| 20 | 4.90 | 61 | 33.0 | 1.84 | 0.16 | 264 | 234 | 11.9 | 209 |
| 25 | 5.69 | 66 | 34.5 | 1.91 | 0.23 | 296 | 256 | 10.8 | 204 |
| 30 | 6.42 | 71 | 36.3 | 1.95 | 0.32 | 318 | 273 | 10.1 | 201 |
| 40 | 7.78 | 81 | 40.9 | 1.97 | 0.54 | 349 | 290 | 9.1 | 195 |
| 50 | 9.03 | 90 | 47.4 | 1.91 | 0.81 | 367 | 296 | 8.6 | 191 |
| 60 | 10.19 | 100 | 54.7 | 1.83 | 1.11 | 380 | 292 | 8.4 | 188 |
| 75 | 11.83 | 113 | 67.0 | 1.68 | 1.57 | 396 | 280 | 8.2 | 185 |
| 85 | 12.86 | 116 | 75.2 | 1.54 | 1.88 | 405 | 275 | 8.1 | 184 |
| 100 | 14.33 | 117 | 87.5 | 1.33 | 2.33 | 430 | 278 | 8.0 | 186 |

Reading error: 1 bar on pressures, 0.02 bar on scavenge, 3 C, 0.1 kg/kWh, 0.5 g/kWh. The graph does not say gauge or absolute for scavenge air; 0.16 at 20 % load can only be gauge. The figures come from a 502 pixel wide picture.

**Read this before using it.** The RLB90 is the *end* of the era, with variable injection timing and a better turbocharger. The ships that slowed down in 1974 to 1978 had RND, GF and KSZ engines at 84 to 92 bar with fixed timing. From 50 % load down the RLB90 is itself on fixed timing (the flat part ends near 80 %), so its shape below 50 % is a fair guide to theirs and its level is too high. For an RND90, a first estimate is the same ratios to full load for compression, and Pmax falling in near proportion; that is an assumption, not a source.

Why the flat part stops, DRA PDF p. 50: "Unfortunately it is not possible to maintain the high maximum pressure further down in the low load range due to bearing loads being influenced both by the forces from combustion and the oscillating masses, and piston rings influenced by the pressure rise."

### 1c. Oil, wall and wear in service

Source **BC**: Baker and Casale, Trans. I.Mar.E. vol. 88 (1976). https://library.imarest.org/record/2093/files/2120.pdf

- *Esso Castellon*, Sulzer 9RD90: rated 15,440 kW at 119 rpm, run at 14,170 kW and 118 rpm. Cylinder oil 0.80 g/kWh, 70 TBN (table I).
- Liner temperature, RD90, normal running (table V, p. 9): above the top ring at TDC, maximum 190 to 200, mean 170 to 180 C. At the top ring, maximum 150 to 195, **mean 140 to 175 C**.
- Largest bore wear, average of cylinders (table VI): 0.17 mm at 1,887 h, 0.53 at 4,693, 1.09 at 7,787, 1.50 at 12,169, 1.64 at 13,873, 2.26 at 29,800 h. That is about 0.13 mm/1000 h to half life and 0.076 over the whole. Uniflow *Strathardle* (B&W 984-VT2BF-180): 2.35 mm at 22,000 h on 0.48 g/kWh.
- Fuel sulphur "between 2-5 and 4 per cent throughout all the tests" (the scan prints 2.5 as "2-5"; reply, p. 18, gives the range as 2.5 to 4).

Source **GOL**: D. W. Golothan (Shell), read 29 November 1977, Trans. I.Mar.E. https://library.imarest.org/record/2126/files/2153.pdf (no page numbers in the text copy)

- Wear "of up to 0.1 mm/1,000 hours is normally considered acceptable, giving a liner life of about 7 years".
- "the dew point at the top of the cylinder could perhaps be as high as 180 C".
- Loop and cross scavenged engines 0.8 to 0.9 g/kWh of cylinder oil, uniflow about 0.5.

### 1d. What happened when they slowed down

**Less wear.** Written contribution of Mr Oolbekkink to GOL: "most engines showed a rather dramatic drop in wear rate while sailing at 75-80% of full power". He called it contradictory "unless the drop in liner wall temperature at lower loads was less than expected". Golothan's reply: "Cooling water temperatures at reduced power should still be controlled at the same level as for higher powers... However, the low cylinder pressures at low power ratings would result in lower dew point temperatures, and pressures behind the rings would also be lower. In addition, there was of course less fuel burnt, and a lower throughput of fuel sulphur... These were probably the main reasons for a reduction in corrosive wear when a vessel was steaming at reduced speeds and loads."

**More wear.** Fairplay, 16 March 1978, abstract only, https://www.osti.gov/etdeweb/biblio/6390573: GMT ten-cylinder engines in 254,000 dwt tankers. "Recordings carried out on a VLCC after about 6000 hr operation at 55[%] mcr indicated a 100[%] increase in specific wear of some cylinder liners, and the specific rate of liner lubricating oil was increased". (Percent signs are garbled on the page.) **Specific** wear is wear for each unit of power; at 55 % power, a doubling per kWh is about the same wear for each hour. So this is not the flat contradiction it looks.

So the 1970s did not agree with themselves, and the two reports are at different loads (75 to 80 % against 55 %) and in different units.

### 1e. Not on file for the 1970s

- Pmax, compression or scavenge pressure at 50 or 25 % load for an RND90, K90GF or KSZ90. Only the RLB90 above.
- A measured liner temperature at part load, for either era. Section 6 has a computed one for 25 % load.
- Jacket outlet temperature for an RND90. Nearest: 75 C for B&W GFCA engines since 1981 (section 3).
- The wear rates behind the 1978 "100 %".

## 2. After 2008

Source **GGS**: Garcia, Gehle, Schakel (Shell), J. JIME 49-1 (2014) pp. 100-104. https://www.jstage.jst.go.jp/article/jime/49/1/49_100/_pdf

Figure 1, p. 101, "Maximum cylinder operating pressure at 50 and 100% engine load" for MAN designs. Read by eye from the bars, 2 bar:

| Design | 100 %, bar | 50 %, bar | ratio |
|---|---|---|---|
| Mk 7 Tier 1 and Tier 2 | 151 | 113 | 0.75 |
| Mk 8.1 Tier 2 | 161 | 120 | 0.75 |
| Mk 8.2 Tier 2 | 172 | 131 | 0.76 |
| Mk 9.2 Tier 2 | 177 | 135 | 0.76 |
| Mk 9.2 low load tuned | 177 | 155 | 0.88 |
| Mk 9.2 waste heat tuned | 177 | 162 | 0.92 |
| *Sulzer RLB90, 1980, for comparison* | *117* | *90* | *0.77* |
| *Sulzer 11RTA96C, 1997 (`measured-96C.md`, G1)* | *143* | *97* | *0.68* |
| *RT-flex96C, the manual's curve as we read it off* | *145* | *105* | *0.72* |

**Look at the ratios.** They did not rise from 1980 until the low load tunings of the 2010s, and this engine lets go of its pressure sooner than the RLB90 did. What rose was the level: at half load the 1980 engine stood at 90 bar, this one at 97 to 105, the new MAN engines at 113 to 162. That the gap has narrowed is true only of the tuned engines.

- Same paper, p. 101: "it is clear that the max-operating-pressure has increased in latest designs and the gap between part/low and high load has been reduced."
- Bolnes test engine, cooling water lowered from 100 to 80 C: liner wear went from 0.074 to 0.186 mm/1000 h on the same 70 BN oil and feed.
- Some new engines wore ">>0.1 mm/1000h" in the first 1000 h.

Source **MAN14**: MAN Diesel & Turbo, "Service Experience, MAN B&W Two-Stroke Engines", 5510-0158-00ppr, May 2014. https://maritimeexpert.wordpress.com/wp-content/uploads/2016/08/service-experience.pdf (a copy, not the maker's site)

- p. 6: "the pressure in the combustion chamber has been increased on the newest engine designs, especially at low/part load. This pressure increase, together with the increased operating time at low/part load, has led to increased water and acid condensation on the cylinder walls, which leads to cold corrosion."
- p. 7: "Liner wear rates are normally below 0.1 mm/1,000 running hours." The same figure Shell called acceptable in 1977.
- p. 8, figures 4 and 5: 9S90ME-C8.2 **at 25 % load**, 2.7 % sulphur, feed rate swept. Average of nine cylinders, read by eye:

| Feed, g/kWh x S% | g/kWh | Iron in drain oil, BN 70, mg/kg | Alkali left, BN 70 | Iron, BN 85 | Alkali left, BN 85 |
|---|---|---|---|---|---|
| 0.223 | 0.60 | 590 | 2 | 215 | 14 |
| 0.30 | 0.81 | 135 | 16 | 125 | 30 |
| 0.37 | 1.00 | 85 | 28 | 100 | 40 |
| 0.45 | 1.21 | 80 | 41 | 100 | 50 |
| 0.52 | 1.40 | 80 | 40 | 100 | off the scale |

  Alkali supplied at the knee (BN 70, 0.81 g/kWh) is 57 mg KOH/kWh; at the bad end (0.60) 42. The BN 85 oil at 0.60 g/kWh brings 51 and is nearly safe.
- p. 9: "When the vessel is slow steaming, the engine is operated at low load, and the liner surface will become colder and, therefore, increase the risk of corrosion." Bypassing 85 % of the jacket water raises the wall "by approximately 15ºC", and with the outlet raised to 90 C "approximately 20ºC" in all.
- p. 5, captions: S90ME-C9 in poor condition at 830 h on 0.90 g/kWh.
- p. 18 and 20: running with one turbocharger of two cut out raised the pressure at low speed. It dissolved liner tops, "rather high pressures and low temperature exposure for the cylinder liner top", **and** it tired the K98 crosshead bearings, "increased load on the crosshead bearing shells in T/C cut-out mode with the increased gas pressures at low rpm". That is the reason Sulzer gave in 1980 for not holding the pressure up (1b).

Source **WG67**: Weber and Raess (WinGD), CIMAC 2016 paper 67. https://wingd.com/documents/general/papers/interaction-between-ship-operation-and-cyl-lubrication-of-2-stroke-diesel-engines-(cimac-paper).pdf

- p. 3: slow steaming "has reduced average load of such engines from about 65 % of rated power to about 45 %".
- p. 5, table 1: four units of one engine, about 4 % sulphur, BN 70. Liner wear at TDC, relative. Regular cooling 100 % and 29 % (two ring coatings); **reduced liner cooling 24 % and 7 %**. Warming the wall cut wear about fourfold with either ring. The change in wall temperature is not given.

This engine: jacket water outlet 75 C least, 80 C most (operating manual sheet 0250-1, printed p. 56). Measured curves for the 11RTA96C are in `measured-96C.md`.

## 3. Has anyone already asked why it flipped? Yes, in part

1. **MAN B&W, June 1987**, Service Letter SL87-216/UM (read from a Scribd copy, https://www.scribd.com/document/489988797/SL1987-216-Service-Condition-of-Cylinder-Liners): "Since 1981 we have recommended that the freshwater outlet temperature for GFCA engines should be controlled at 75 C in order to avoid cold corrosion... In view of the higher firing pressures applied in the GB/GBE and MC/MCE engines over a wider load range by the use of, inter alia, VIT (Variable Injection Timing) fuel pumps, with a consequential higher condensation temperature for sulphuric acid formed from sulphur in the fuel oil, we recommend that the outlet temperature of the fresh cooling water is controlled at minimum 80 C, with a temperature of up to 85 C being allowed". The pressure explanation, twenty-one years early.
2. **Mitsubishi, mid 1980s** (section 4). Engines derated to save fuel after the second oil crisis wore out their liners. The cause was found by plotting wear against wall temperature, and cured by cooling less.
3. **Sulzer's RTA84T, introduced in 1991, and this one matters.** It was designed for tankers expected to go slowly "for quite some time". Early closing of the exhaust valve held compression and firing pressure level from 100 to 80 % load and injection timing from 80 to 65 %, so that "the maximum pressure of 140 bar is constant down to 65 % load". It also had load dependent liner cooling, "to avoid liner temperatures below the dew point in the cylinder in order to avoid cold corrosion over the whole load range". Even so "the consequence was heavy corrosive liner wear", and the cure was "an improvement package [82], where water ingress from condensation after the air coolers were reduced and/or drained, and the liner temperature level was increased". (DRA PDF p. 73. The primary paper is his reference 82, not read.) The trouble and the cure came "soon after the engine came into service"; Dragsted gives no year for either. So the reversal had already happened once, well before 2008, in an engine that held its pressure up; and **half of the cure was water**. Dragsted adds of the cooling: "It is strange that this feature disappears from later new designs." It did not disappear from that engine. Wartsila's own review of the RTA84T-B and RTA84T-D (2004, https://engine.od.ua/ufiles/Wartsila-20182.pdf, PDF p. 11) still says "The load-dependent cylinder liner cooling system plays an important role in ensuring optimum temperature control over the load range", and calls vane type water separators and good drains essential. So his remark can only be about other, later engines; he names none. Wall temperatures of this engine down the whole stroke, with the water dew line beside them, are in section H of `measured-96C.md`.
4. **Shell 2014, MAN 2014, CIMAC WG8 2017** all give pressure held up plus a colder wall.

What I have **not** found is anybody who puts the two eras side by side and says how much of the change is pressure, wall, oil, sulphur and time. How far I looked: a few dozen searches in English and two in Japanese, the CIMAC 2016 papers and the WG8 guideline and recommendations 26 and 31, four MAN service letters, WinGD's guides. Not looked at: Infineum, Castrol and Chevron papers in full, theses, anything behind a paywall. So do not write "new"; write "we did not find it done".

## 4. The cliff at 140 degrees

Source **KAH**: "舶用大形2サイクル低速ディーゼル機関の技術系統化調査", National Museum of Nature and Science survey reports vol. 8, March 2007, printed p. 207 (PDF p. 25). http://sts.kahaku.go.jp/diversity/document/system/pdf/032.pdf (now redirects; read from the Wayback copy). Figure 3.39, supplied by Mitsubishi Heavy Industries, engine 6UEC52L, developed in 1984.

Exact words: 「シリンダライナのトップリング上死点相当位置での表面温度がほぼ140℃を境として、過大摩耗が発生していることが明らかとなった（図3.39）。そこで、シリンダライナの冷却方法を改善し、当該部温度を150℃以上になるようにしたところ、過大摩耗の問題は収束した。」 (Excessive wear was found to set in with the surface at the top ring's TDC position at about 140 C as the boundary. The cooling was changed to bring that place to 150 C or more, and the problem ended. My translation.)

On the test bed the same place had been **181 C**, and Shell's dew point for 3 % sulphur at 200 bar was taken as **about 180 C**. It was the derated engines in service that were cold.

Read by eye from the graph, 1 C and 0.01 mm:

| Ship | Wall, C (estimated by the makers) | Liner wear, mm/1000 h | Cylinder oil, g/PSh |
|---|---|---|---|
| 2 | 129 | 0.36 to 0.50 | 1.17 |
| 3 | 132 | 0.32 | 1.3 |
| 1 | 133 | 0.48 | 0.9 to 0.95 |
| **4** | **134** | **0.035 to 0.075** | **1.49 to 1.80** |
| 6 | 137 | 0.21 to 0.38 | 1.36 |
| 10 | 139 | 0.08 | 1.31 to 1.47 |
| 8 | 140 | 0.12 to 0.23 | 1.2 to 1.25 |
| 7 | 141 | 0.07 | 1.0 to 1.1 |
| 9 | 142 | 0.05 | 1.1 |
| 5 | 143 | 0.02 | 1.1 |
| band beyond | 150 to 157 | 0.02 to 0.06 | |

(1 g/PSh is 1.36 g/kWh.) Three things to take from it. The wear falls **tenfold in about ten degrees**. The edge is some forty degrees *below* the dew point its own makers quoted. And ship 4 sat in the middle of the bad zone and got away with it on half as much oil again.

Which label belongs to which cross for ships 4 and 10 is my reading of a crowded corner.

## 5. Two dew point charts that differ by nearly eighty degrees, both from Shell

| Pressure | Shell Japan 1981, 3 % S | Shell 2014 fig. 2a, 3 % S, captioned stoichiometric (see below) |
|---|---|---|
| 100 | 176 C | about 254 C |
| 20 to 25 | 156 C (20) | about 206 C (25) |
| 10 | 149 C | about 180 C |
| 1 | 132 C | about 133 C |

- 1981: 野附 勇典 (Shell Sekiyu), J. MESJ 16-2 (February 1981) p. 78, fig. 1, https://www.jstage.jst.go.jp/article/jime1966/16/2/16_2_78/_pdf. Assumes 2.5 % of the SO2 turns to SO3, water 5 %, air to fuel 35:1.
- 2014: GGS p. 101, 2.5 % conversion. "The model predicted much higher dew point temperatures than those previously proposed by other authors". Its figures 2a and 2b do not agree with each other for stoichiometric burning: at 3.5 % sulphur 2a gives about 230, 256 and 286 C at 50, 100 and 200 bar, and 2b gives 255, 283 and 314 for lambda 1 but 230, 255 and 281 for lambda 2. So 2a looks drawn for twice the air its caption says. A second reader saw this and I read both figures again, enlarged, and agree; it is our reading, not the authors'. **Use figure 2b with the engine's own air ratio.** It also makes the two charts nearly like for like, since 35:1 is a lambda of about 2.4, and most of the gap remains.
- They agree at one bar and part company under pressure. Whichever one the model uses moves every crossing load.

The 1981 paper has two more things the model should be asked:

- Figure 2, p. 79, a 60 minute rig test with a dew point of 149 C. Iron dissolved, read by eye: 1.75 mg at 82 C, 2.8 at 103, peak about 3.0 near 115, 2.8 at 125, 1.35 at 138, 0.5 at 150, 0.1 at 172, 0.1 at 194. So the attack is worst **about thirty degrees under** the dew point and falls off again when colder.
- pp. 78 to 79: 「上死点位置でのシリンダライナ壁面温度が露点よりも十分高い場合でも，上死点位置に極めて大きな腐食摩耗を生じることがある．これは，シリンダライナ下部の温度が露点以下であるような場合，そこで生成された硫酸がピストンの上下運動によって押し上げられ，腐食摩耗を生じる原因となるためである．」 (Even when the wall at TDC is well above the dew point, very heavy corrosive wear can appear at TDC. The lower liner is below the dew point, acid forms there, and the piston's travel pushes it up. My translation.) If that is right, the margin at the top ring is the wrong place to look.

## 6. Acid, or water?

Source **DTU**: Cordtz, Mayer, Eskildsen, Schramm (Technical University of Denmark and MAN Diesel & Turbo), "Modeling the condensation of sulfuric acid and water on the cylinder liner of a large two-stroke marine diesel engine", J. Marine Sci. Technol. 2017. https://backend.orbit.dtu.dk/ws/files/139063143/Modeling_of_the_Combined_Condensation_of_Sulfuric.pdf. A computed result, 25 % load, 80 rpm, matched to a measured pressure trace.

- Abstract: "Condensation of water is significantly altered by the liner temperature and charge air humidity while sulfuric acid condensation (the order is a few mg per cylinder every cycle) is proportional to the fuel sulfur content."
- PDF p. 18, figure 7, 0.5 % sulphur. Acid laid down in a cycle on a cold, middling and hot wall: 0.31, 0.31, 0.29 mg. Water: about 37, 3, 0.2 mg.
- PDF p. 16: saturated charge air lays down about 20 times the water that dry air does.
- The same first author's thesis of 2015 disagrees: there, ten degrees off the liner (170 to 160 C) more than doubles the acid, and saturated air about doubles it, where the 2017 paper finds the acid "practically constant" with humidity (read by a second reader; see row `nobody-has-caught-the-acid`). So "the wall hardly changes the acid" is one paper's result, not a settled one.
- PDF p. 16: about 4 % of the sulphur was found as SO3 in the exhaust at 25 % load, by "In-house measurements". So SO3 in the gas has been measured; acid on the wall has not.
- Their water dew point peaks at about 137 C near top dead centre with dry air. The acid's peaks at 185 to 210 C.
- Their wall at 25 % load, called realistic, not measured. Read by eye, C, against distance below the top as a share of stroke:

| Position | 0 | 0.04 | 0.15 | 0.32 | 0.46 | 0.70 |
|---|---|---|---|---|---|---|
| hot | 163 | 125 | 110 | 110 | 117 | 98 |
| middle | 150 | 113 | 110 | 105 | 110 | 94 |
| cold | 135 | 102 | 97 | 94 | 104 | 94 |

Four things now point at water: this model; Mitsubishi's cliff at 140 C, far under the acid line and close to the water line; the RTA84T cure; and WinGD's aim (WG67 p. 2) of a wall "above dew point of water over the entire load range". WinGD's 2024 guide also lists air humidity among the things that make black spots come and go (p. 12). Laying the Mitsubishi cliff over the water line is our step. I have not found it in print. It has now been computed (`analysis/liner.py`, `edge.md`): with this engine's gas, water floods the acid at the top ring's line below 134 C at 25 % load and 146 C at 50 %, and the cliff at 140 lies between. The place was not tuned; the size of the bite was, on the three coldest ships.

## 6b. The oil pump: what is in print about how it followed the engine

The liner model puts most of the difference between the two eras on the cylinder oil pump, so its history matters.

- **1964, M.A.N.** "The normal cylinder lubricators, which are driven from the camshaft or the running gear, supply lubricating oil at constant setting, only in proportion to the speed", which "would naturally lead to excessive lubrication in the low load range". The same page says M.A.N. "recently introduced a device for regulating the lubricators, in the case of turbocharged engines", worked by the fuel admission. (Sorensen and Schmidt, IMarE Trans. vol. 76, p. 207.) So the ordinary pump counted turns, and already then not every engine had the ordinary pump.
- **March 1978, an abstract**, OSTI record 6390573, on four 254,000 ton tankers: after about 6,000 h at 55 % power, specific wear of some liners up 100 % "and the specific rate of liner lubricating oil was increased". It does not say whether the pump did that or the crew. The article itself I have not seen.
- **1990, B&W**, service letter SL90-261 of February 1990, for the K90GF among others (https://www.scribd.com/document/71057748/B-W-Cylinder-Oil-Feed-Rate, text of the copy, figures not seen). In its example slowing down alone takes the oil from 28.2 to "only some 24" kg a cylinder a day, as the turns do; below about 80 % load it "can be further reduced", by hand, to 20.3, which is the square of the speed. Never below "some 40%" of the nominal figure. It replaces letters of March 1981 and October 1983, not seen.
- **2006, this engine.** Three modes to choose from: the oil follows the load, the mean pressure, or the speed (OPS11 printed p. 284). The shop test of July 2007 ran mode 2 and prints 1.51, 1.58, 1.66 and 1.84 g/kWh at 100, 85, 70 and 50 % load (FD11 PDF p. 50). So as tested it gave 22 % more oil for each kilowatt hour at half load.
- **2012, MAN**, SL2012-553 p. 2: with mechanical lubricators "part-load oil dosages will increase significantly compared with the full-load setting"; a control by mean pressure is optional.

Not found: anything from 1973 to 1977 saying what crews did with the pump when they slowed down. Looked in the IMarE papers and discussions listed here, B&W's index of service letters (titles only; "Two-Stroke Diesel Engines Running at Partial Load", 1973, no. 52, is the one to find) and three web searches.

What it does to the sum (`refs/notes/liner_checks.py`): slowing down makes acid over alkali 2.0 to 2.7 times worse on this engine under every rule. On the K90GF it is 0.88 with the pump left alone, 1.24 with the reduction of 1990, 1.77 if the oil followed the load. With the old wall set hotter, 175 C, the old engine gets 1.24, 1.74 and 2.49. So the newer engine suffers more in eleven of the twelve cases; the twelfth has the hot old wall, the old oil following the load and the new pump in mode 2, 2.49 against 2.00. That the old engine got better holds in two cases only, the pump left alone and the cooler wall.

## 7. Checks this gives the model

1. RLB90 cycle: put in section 1b's mep and scavenge pressure; compression should come out within a few bar.
2. The UEC52L cliff: at what wall temperature does acid laid down exceed alkali supplied, at 1.1 to 1.3 g/PSh of about 70 BN oil? It should be near 140 C and move about 6 C or more for ship 4's feed.
3. Warming the wall by 15 to 20 C should cut acid wear about fourfold (WG67, if the 2014 bypass figure is the size of the step, which the paper does not say). GGS's 20 C of cooling water gave a factor of 2.5.
4. The 9S90ME-C8.2 at 25 % load and 2.7 % sulphur should run out of alkali between 42 and 57 mg KOH/kWh.
5. Specific against hourly wear: print both.
6. Both dew points at the crank angle where the top ring uncovers its highest line, dry air and saturated, every load.
