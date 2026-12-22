# HotDox V1 EZ-style case with printed tenting legs

A 3D-printable replacement case for the 76-key **HotDox V1** split keyboard. It looks like an ErgoDox EZ case, and each half gets three printed legs that lock in 24 positions (15° steps). You print everything. No tenting kit, springs or glue to buy.

![Both halves tented, feet toward the typist](images/keyboard-tented.png)

![My printed green case next to my white ErgoDox EZ](images/printed-case-next-to-ergodox-ez.jpg)

*My printed case (green) next to my white ErgoDox EZ. The green is [translucent filament](https://www.amazon.com/dp/B0DPMNYFVY).*

## Why I made this

I use an ErgoDox EZ at home and at work. A few years ago I joined the crowdfunding for the HotDox V1 from Alpaca Keyboards. It's a great board. I soldered in some LEDs, and it's the one I take when I travel. But I always missed my EZ's tenting.

So I set out to build a case with legs. I don't know much about CAD or 3D design, so I let AI do the heavy lifting (more on that [below](#how-this-was-made)). After a lot of iterations and a lot of wasted filament, these are the files I ended up with. I'm sharing them under an open license for other HotDox fans.

## What you get

| Folder | Content |
| --- | --- |
| `print/` | Ready-to-slice STL files in print orientation |
| `test-prints/` | Small pieces to calibrate your printer before the full print |
| `cad/` | The same parts as STEP files |
| `images/` | Renders |
| `src/` | FreeCAD and Python generators, and the check script |
| `geometry/hotdox_v1.json` | Board outline, key opening, screw posts and leg mounts |
| `docs/BUILD.md` | How to rebuild every file and how to make the renders |

## Test print first

Save yourself some filament: print [`test-prints/`](test-prints/README.md) first. They are small pieces cut from the real trays and bezels, and they show if your printer gets the joint, the cable opening and the screw posts right.

![Test prints](images/test-prints.png)

## Parts to print

| File | Per half | Per keyboard |
| --- | --- | --- |
| `tray.stl` (in `right-hand/` or `left-hand/`) | 1 | 2 |
| `bezel.stl` (in `right-hand/` or `left-hand/`) | 1 | 2 |
| `legs/leg.stl` | 3 | 6 |
| `legs/insert.stl` | 3 | 6 |
| `legs/pin.stl` | 3 | 6 |
| `legs/washer.stl` | 3 | 6 |
| `legs/key.stl` | 3 | 6 |

- The leg parts are the same for both hands, so there is one set of leg files.
- `right-hand/` has the thumb cluster on the left. `left-hand/` has the thumb cluster on the right. Do not mirror a part in the slicer.
- Use the orientation of each STL. You need no supports. Each shell needs a bed of at least 215 × 170 mm.
- What worked for me (Creality K2 Pro, 0.4 mm nozzle): PETG, 0.16 mm layers, 0.20 mm first layer, 4 walls. I used 25% gyroid infill for the tray and bezel, and 100% infill for the legs and all joint parts (leg, insert, pin, washer, key).
- Each shell has nine screw posts (Ø7.8 mm, hole Ø4.6 mm) at the stock positions, so reuse the screws from the stock case. The stock hardware is M3 sleeve screws: a cylindrical sleeve with a small M3 x 6 mm screw in it. A bare M3 screw is thinner than the sleeve, so the holes are too wide for one on its own.
- Print the tray first. Test-fit your screws before you print the bezel.

## Assemble

![Locking assembly, exploded](images/lock-exploded.png)

Do this at each of the three leg mounts. Work from the inside out.

1. Put the **pin** into the tray. The head goes in through the slot in the pocket. The square shaft points out through the wall.
2. Seat the **insert** on the outside of the wall. It fits only one way. The teeth face out.
3. Fit the bezel with the board and plate, as with the stock case. The bezel holds the pin head in its pocket.
4. Push the **leg** over the shaft onto the teeth. Then add the **washer**.
5. Slide the **key** through the slot near the tip of the pin. This locks the leg.

![Locking assembly](images/lock-assembled.png)

The cross-section shows how the parts stack: [`images/lock-section.png`](images/lock-section.png).

**Why a separate insert?** The toothed ring is its own part on purpose. It prints flat with the teeth facing up, so the teeth come out crisp and need no supports. And because the teeth are not part of the tray wall, the tray prints floor-down with no supports either. Printed straight into the wall, the teeth would have been a row of overhangs.

## Set the tent angle

To change a leg angle: remove the key and washer, lift the leg off the teeth, turn it, and fit it again. Do not turn the leg while the key is in.

## Checks and status

- `build.sh` rebuilds all files from the scripts and compares the STL files with `print/`. It also runs `src/verify.py` on `cad/`. The checks cover valid solids, no overlap between tray and bezel, the screw holes, the cable opening, and no clash between the hardware and the shell in all 24 leg positions, on both hands.
- Fit data: the outline, screw positions and key opening in `geometry/hotdox_v1.json` were checked with calipers against a real HotDox V1 board.
- I printed and built this version, and it works great.
- The left hand is the exact mirror of the right hand. It passes the same automatic checks.
- Fit reports are welcome. If something does not fit your board, please open an issue.

## How this was made

The design and scripts were mostly written by AI (OpenAI Astra 6.3 and Claude Sonnet 5.5). I said what I wanted, printed what they came up with, and told them what was wrong. I also checked the board dimensions with calipers.

The AI got plenty of things wrong along the way. Test prints and the automatic checks in `build.sh` caught most of it. I can't promise it caught everything, so tell me if you find a problem.

## License

- Models, images and documentation: [CC BY 4.0](LICENSES/CC-BY-4.0.txt). You may print, sell and change them. Give credit to Filip Frącz.
- Scripts in `src/`, `tools/` and `build.sh`: [MIT](LICENSES/MIT.txt).

See [LICENSE](LICENSE) for the exact split and a suggested credit line. See [SOURCES.md](SOURCES.md) for sources.

HotDox and ErgoDox EZ are names of products from other companies. This project is independent. It is not made, endorsed or supported by them.
