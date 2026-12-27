# What is not in this repository

## Never made

- An exact STEP file of the present shape of 24 parts. `cad/stl/` has their meshes. See fault 38 in `faults.md`.
- STEP files of the dense model.
- The air side of the dense model in `page/dense.html`: receiver, coolers, blowers. The program that draws them is `cad/dense/air.py`. See fault 44.
- A trial of the build order: no part has been moved along its way in.
- The finished page round the dense model. `page/build_new.mjs` and the files it uses in `page/src/` are as far as the team got. `page/dense.html` shows the model without it.
- A closed set of drawings. There are seven sheets for 82 kinds of part.

## Left out

- The makers' manuals, drawings and test sheets. They are not ours. `refs/sources.json` says where to find them; three have no address.
- Photographs of real engines. `cad/dense/LOOK.md` links them.
- The environment picture behind the engine in the workshop pictures: 4K, HDR, from [Poly Haven](https://polyhaven.com/a/machine_shop_02), CC0. Save it as `machine_shop_02_4k.hdr` or set `SHOP_HDR`.
- The agents' conversations, plans, diary and working instructions, and the history of the team's own repository. So nothing here proves in which order predictions and runs were made.
- The three original files of the typeface Routed Gothic. No program here used them; `CREDITS.md` links them.
- An early copy of the page, older pictures, and small programs that only compared pictures.

## Changed

Against the team's own last files we changed the following. No size and no result was touched.

- New or written again: `README.md`, `PARTS.md`, `SIZES.csv`, `CREDITS.md`, `NOT-INCLUDED.md`, the licences, `page/dense.html` with `page/dense-view.html` and `page/dense_page.py`, `cad/stl/` with `cad/stl_from_glb.py`, `renders/front.jpg` (from `page/still/front-wide.webp`) and `renders/dense-viewer.jpg`.
- `faults.md` is the team's list, reworded, with eight more faults (37 to 44).
- **`page/index.html`** is the finished page. Its three blocks of data are packed as ordinary gzip instead of raw deflate and LZMA, so that Disco can read them; they unpack to the same bytes, but for these words: four folder names of our own disks are gone from the list of sources, "81 files, one a part" became "57 exact files that match this engine, one a part ... The rest are meshes, in cad/stl", the licence line names MIT or Apache-2.0, one file name, one remark on a source and two sentences were reworded, and three dead links lead to the Internet Archive now. A comment at its top carries the licence of three.js and the names behind the typefaces. One typeface inside has a new name. Its list of defects is the one of 24 December.
- `page/src/index.html` has the same comment, `page/book.mjs` and `frontier.jsonl` the same sentences.
- `page/build.mjs`, `page/build_new.mjs`, `page/src/main.js`, `page/src/scene.js` and `page/src/app.js` now write and read gzip. A page built from here is not byte for byte the finished one, and it takes its defect list from the new `faults.md`.
- The 23 STEP files that are older than the model, and the whole engine as STEP, moved to `cad/step/earlier/`.
- A few folders and files have plainer names, among them `cad/dense/` and `refs/notes/what-we-had-wrong.md`.
- `validation/second_reading_shoptest.json` lay in another folder.
- Paths of the computers it was made on, and remarks about who did what, came out of these files, or their mention of a moved file was put right:

`analysis/common.py`, `analysis/crank_throw_fe.py`, `analysis/tie_rods_fe.py`, `cad/dense/air.py`, `cad/dense/bedplate.py`, `cad/dense/clash.py`, `cad/dense/closeups.py`, `cad/dense/covers.py`, `cad/dense/crankshaft.py`, `cad/dense/cut.py`, `cad/dense/exhaust.py`, `cad/dense/export.py`, `cad/dense/frames.py`, `cad/dense/fuel.py`, `cad/dense/galleries.py`, `cad/dense/jackets.py`, `cad/dense/kit.py`, `cad/dense/layout.py`, `cad/dense/look.py`, `cad/dense/partslist.py`, `cad/dense/pipework.py`, `cad/dense/pistons.py`, `cad/dense/remix.py`, `cad/dense/room.py`, `cad/dense/run.py`, `cad/dense/running.py`, `cad/dense/scenes.py`, `cad/dense/shoot.py`, `cad/dense/stage.py`, `cad/dense/supply.py`, `cad/dense/swatch.py`, `cad/dense/test_kit.py`, `cad/dense/turbos.py`, `cad/dense/valves.py`, `cad/dense/wiring.py`, `edge.md`, `engine.json`, `page/book.mjs`, `page/build.mjs`, `page/build_new.mjs`, `page/notes/cold.jsonl`, `page/pack.py`, `page/src/app.js`, `page/src/ask.js`, `page/src/eye.js`, `page/src/follow.js`, `page/src/machine/index.js`, `page/src/machine/motion.js`, `page/src/main.js`, `page/src/motion.js`, `page/src/scene.js`, `page/src/sound/test.mjs`, `page/src/talk.js`, `page/src/trouble.js`, `page/still/light/j_env.py`, `page/still/light/j_floor.py`, `page/still/light/j_in.py`, `page/still/light/j_room.py`, `page/still/light/j_vol.py`, `page/still/light/li.sh`, `page/still/light/li_in.sh`, `page/still/light/pack_light.py`, `refs/notes/measured-96C.md`, `refs/notes/slow-steaming-two-eras.md`, `refs/notes/stop-start-surge.md`, `refs/sources.json`, `renders/README.md`, `tools/check.py`, `validation/README.md`.
