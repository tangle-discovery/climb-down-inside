# What is not ours

Everything else in this repository is free under MIT or Apache-2.0, whichever you like.

## Inside the files

| What | Whose | Licence | Where |
|---|---|---|---|
| three.js 0.180.0 | three.js authors | MIT, `page/licences/three-LICENSE` | packed into `page/index.html`, its licence in a comment at the top |
| [Routed Gothic](https://webonastick.com/fonts/routed-gothic/), cut down and renamed "Plate Letters" | Darren Embry | SIL Open Font License 1.1, `page/fonts/routed-gothic-LICENSE.md` | `page/fonts/plate.woff2`, packed into the page |
| Kalam, cut down | Indian Type Foundry | SIL Open Font License 1.1, `page/fonts/kalam-LICENSE` | `page/fonts/book-hand.woff2`, packed into the page |
| Besley, cut down | The Besley Project Authors | SIL Open Font License 1.1, `page/fonts/besley-LICENSE` | `page/fonts/book-head.woff2`, `book-text.woff2`, packed into the page |
| DejaVu Sans | DejaVu fonts team, from Bitstream Vera | [DejaVu licence](https://dejavu-fonts.github.io/License.html), free to embed | the lettering inside the PDFs in `drawings/` |
| The body of the person | made with [MakeHuman](http://www.makehumancommunity.org) | CC0 | `page/assets/person.glb` and the pictures |
| The surroundings of the workshop pictures | [Machine Shop 02](https://polyhaven.com/a/machine_shop_02), Poly Haven | CC0 | behind the engine in `renders/`. The file itself is fetched when needed and is not here |

The typefaces stay under their own licence, also when you take them out of the page.

## Numbers and words we read

The makers' papers are theirs. None is copied here; the numbers in them are used with the page named beside each. `refs/sources.json` lists all 91 sources, 88 of them with an address. The three without: the finished drawings of an 11-cylinder engine (FD11, Mitsubishi Heavy Industries, 2008) and two WinGD papers (WINGD437, WINGDGUIDE2024). We have no address for them that you could open.

| Source | Used for |
|---|---|
| Wärtsilä, RT-flex96C and RTA96C Technology Review, 2008 (TR2008) | bore, stroke, speed, power, length, height, weight |
| Mitsubishi, RT-flex96C Operating Instructions, 2006 (OPS11) | sections we scaled, the curve of highest pressure, governor and alarms |
| Mitsubishi, Final Drawing 11RT-flex96C, 2008 (FD11) | connecting rod, piston, valve and bedplate sizes; the shop test of 5 July 2007 |
| Wärtsilä, RT-flex96C Maintenance Manual, 2014 (MM2014) | clearances, weights of single parts, bolts |
| Cordtz and others, Technical University of Denmark, 2015 and 2017 | acid and water on the liner, before us |
| Guan and others, 2014 and 2015; the second paper's figures are CC BY | shop trials of two MAN engines |
| Hosseini and others, Chalmers, 2026 | shop test of a third |

`frontier.jsonl`, `page/notes/` and `refs/notes/` quote books, papers and accident reports in a few words each, with author, year and page. Those words are their authors'. `cad/dense/LOOK.md` describes photographs of real engines and links them; none is in this repository.

Engine and company names belong to their owners, who have no part in this and have not seen it.

## Programs it was made with

None is copied here: Python, NumPy, SciPy, Numba, Matplotlib, build123d on Open CASCADE, ezdxf, trimesh, manifold3d, meshoptimizer (MIT, it thins the solids for the page), Blender, esbuild and Node.
