# The sound of the engine

`sound.js` makes every sound from the computed cycle as it plays. There are no recordings. Nobody on this project has stood beside this engine with a microphone, and nobody has yet listened to this module and compared it with the real thing. What has been done is below.

`node page/src/sound/test.mjs` checks it without a loudspeaker (add a folder name to get WAV files). `node page/src/sound/balance.mjs` refits the loudness when you change the engine. The interface is at the top of `sound.js`.

## The law of slow time

If a slowed engine simply played slower, its 23.8 firings a second would become one in 42 seconds at a thousandth, and there would be nothing to hear. So:

- **Rhythm is true.** At 1/N speed every event lasts N times longer and comes N times later.
- **Pitch is held.** It falls by N^0.15 only: an octave and a half at a thousand.
- **Struck steel** rings N^0.5 longer. This one is taste. Full stretch would smear every knock into the next.

It works because each source is a carrier (a column of gas, a jet, a bar of steel) whose loudness, pitch and brightness follow the computed pressure, temperature, flow and piston position at that crank angle. At true speed you hear a thump. Slowed, you hear the quantity. The falling note in a slowed firing stroke is the gas column between crown and cover growing longer as the piston goes down. Stand in the middle and you hear the neighbours start the same slide after it. The exponents are assumed; they are a choice, not physics.

## Where each sound comes from

| You hear | Made from | Kind |
|---|---|---|
| The beat, 14 a turn | rate of change of cylinder pressure, `cycle.js`, through an assumed frame | computed; frame resonance near 135 Hz assumed |
| The gas column | first cross mode 0.586 c/bore, and length mode c/2L from piston position; c from gas temperature | computed; how much gets through the steel is fitted |
| Exhaust blowdown | valve lift, pressure and temperature; jet note 0.2 x speed / gap | computed; 0.2 is the usual jet figure, assumed here |
| Scavenge air, and the short blow back before it | ports and pressure difference | computed; tone assumed |
| Valve landing | spindle 1865 mm long (published), bar speed 5000 m/s (assumed): 1340 Hz | computed |
| Actuator knock | oil pipe 3 m (assumed), 1300 m/s (assumed), third harmonic 325 Hz | assumed |
| Turbocharger whine | rotor speed from the model x 11 blades, and twice that for the splitters | computed |
| Guide shoe crossing its clearance | change of the computed side force at each end of the stroke | strength computed, pitch assumed |
| Gear mesh in mid engine | 122 teeth (published) x engine speed: 207 Hz | computed; loudness assumed |
| Oil rain, webs, guide shoes, blowers, hull, hall | speed and angle | assumed |

**Eleven blades.** No page we could open gives the number for an MET83SEII. The ship's own turbocharger manual draws the wheel (FD11, PDF page 133, fig. 4-6). Six blade tips are clear; equal steps round a tilted circle fit them best at 11.1 +/-0.3, with a splitter between each pair. Riviera Maritime Media (23 September 2008) prints 11 full and 11 splitter blades for the MET-SD, the series before.

**The engine waltzes, and you can hear it.** Low in mid engine, where no cylinder is nearer than the rest, the strongest line is the firing rate, 14 a turn. Beside cylinder 4 a second line stands up at 11 a turn, 18.7 Hz. That is 14 less 3: the firing order goes one end, the middle, the other end, three beats to a turn, and you are standing at one of the ends. Nobody put it there. The firing order itself is computed, not published.

## Stopped, blown round, astern

- **Standing still she is silent.** Every flow of gas, the hull and the hall are tied to the shaft and fade below 12% of full speed (assumed). A real engine room is never silent, because generators, pumps and fans go on. We leave them out and say so.
- **Two things outlast the shaft.** The turbochargers wind down against their own air: 13 seconds to half speed, then ever slower. That is a sum by hand with a guessed rotor (94 kg m2 of inertia, 8 MW at the wheel); it settles with the maker's inertia. The maker's manual only says the head tank feeds their bearings "for about 20 minutes", long enough to stop (FD11, PDF page 118). And oil drops from the webs for about half a minute (assumed).
- **Turned by the propeller:** cylinders without fuel are compressed from what the slowing turbochargers still deliver, so they soften as the whine falls.
- **Starting air:** each valve opens with a clack, the cylinder fills, and what is left puffs out when the exhaust valve opens. Loudness, 22 bar and the 0.15 s to fill are assumed.
- **Astern** the timing is mirrored, as an engine with electronic valves and injection can do.

## Balance

Published: MAN B&W, *Diesel Engines and the Environment: Noise*, fig. 7a, average airborne noise at about 1 m from a 6L80MC Mk 5, 20,580 kW at 93 rpm. Read from the vector lines of the PDF; A-weighting our reading gives 105.3 dB(A) where the text says about 105. **It is another maker's engine at a quarter of the power.** The RT-flex96C-B installation manual holds the right curves (figures 20.3 to 20.5). We found it listed and could not open it. That page would settle this.

| Octave band, Hz | 31.5 | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k |
|---|---|---|---|---|---|---|---|---|---|
| Published, dB | 101.1 | 100.1 | 100.6 | 99.7 | 99.6 | 100.2 | 99.5 | 95.8 | 88.7 |
| Ours, dB | 100.7 | 99.4 | 101.4 | 100.8 | 98.2 | 99.0 | 100.0 | 97.1 | 88.8 |

- Nine loudness numbers were fitted to these nine bands, so the match shows only that the sources can make such a spectrum. It proves nothing about the engine. Worst miss 1.4 dB, at 4 kHz. The fit belongs to one cycle: when `cycle.js` changes, the bands move (5 dB, once) and the test fails until you run `balance.mjs` and paste its line into `sound.js`.
- One figure was not used in the fit. MAN says the loudest place, near a turbocharger, is 3 to 5 dB(A) above the average. Ours comes out 4.6. The loss through each deck, 5 dB, is assumed, and it moves this number.
- The absolute level cannot be judged: only differences leave a loudspeaker.
- Inside the crankcase we found no published figure. Ours is assumed.

## Faults, and who says so

| Fault | What the source says | What you hear here |
|---|---|---|
| Ring blow-by | "sometimes reveals itself at an earlier stage by a hissing sound", clear at the scavenge drain cock (MAN B&W, MC operation, 703-04) | a hiss once a turn, following cylinder pressure |
| Surge | "Short, loud howling with simultaneous pressure fluctuations on the air side" (OPS11 fault sheet, scan page 148); others write bark or cough | a bark each time the receiver refills, about 1.1 s. The volume is assumed (3.1 m2 of section), and so are a 15% pressure drop and a fifth of the flow to refill it |
| Turbocharger running away | the whine rose "over approximately seven seconds", "exponential in nature and continued unabated until the moment of failure" (ATSB reports 186 and 191, printed page 66) | just that, then the burst. Bursting at 1.5 times service speed is assumed |
| Cut cylinder still firing | pulses in the fuel pipe could be *felt*, "like a machine gun" (BSU report 236/20, page 14) | a faint tick near the pipe, twelve a second; both assumed |
| Scavenge fire | alarms, temperatures, and "the turbocharger may start surging" (OPS11 0450-1). We found nobody who describes a roar | a low flutter, assumed and kept quiet |
| Leaking exhaust valve | exhaust temperature rises, pressures fall (MAN 703-04). We found no description of a sound on an engine this size | a thin blowing while the valve is shut, assumed |
| Slack tie rod | movement at the nut, seen or felt. We found no description of a sound | a dull knock you can easily miss, assumed |
| Hot bearing | we found no description of a sound | nothing. The test checks that the output is identical, sample for sample. Above 140 C, when the white metal has gone, a knock begins; that is assumed. In the crosshead it falls near 320 degrees, where `analysis/failures.json` computes that the load leaves the shell |
| Scuffing liner | we found no description of a sound | a dry squeal twice a turn near 900 Hz, from `analysis/failures.json`, assumed |

## Weak places

- Not heard on a phone, and not judged by anybody who has worked on such an engine. Either could overturn the balance.
- The four turbochargers are set within 0.8% of the computed speed, two above and two below, so that they beat. The spread is assumed.
- Cost: 11 to 20% of one core of the busy build machine, at true speed, in node. Not measured on a phone.
- 37 KB of source, 21 KB minified. The aim was 25.
