# Test prints

Small pieces to try on your printer before you commit to the full trays and bezels. They are cut straight out of the real right-hand tray and bezel, so they have the same walls, pockets, posts and openings. The left hand is an exact mirror, so these cover both hands.

![The test pieces](../images/test-prints.png)

Use the same settings as for the real thing (see the main [README](../README.md)). No supports. Print each file the way it is.

| File | What it checks |
| --- | --- |
| `joint-test-tray.stl` and `joint-test-bezel.stl` | One leg mount: the pin pocket, the insert seat and the bezel shoulder that holds the pin. Print them together with one set from `../print/legs/` (leg, insert, pin, washer, key). |
| `cable-opening-test.stl` | The cable opening in the rear wall. Hold it up to your own plugs. |
| `screw-post-test-tray.stl` and `screw-post-test-bezel.stl` | One screw post and its hole in the bezel. Try your own screws. |

## Joint test

1. Push the **pin** into the tray piece. The head goes into the pocket and the square shaft comes out through the wall. It should seat without force.
2. Flip the **bezel** piece over (it prints upside down) and set it over the wall, so it covers the pin head.
3. Put the **insert** on the shaft (teeth out), then the **leg**, then the **washer**.
4. Slide the **key** through the slot near the tip of the pin. Finger pressure is enough. Do not hammer it.

What you want to see:

- The pin goes in without force and does not back out when the key is out and the bezel piece is on.
- The leg lifts off the teeth, turns in 15° steps and seats again. It holds when you push on it.
- The slot and the small bridges inside the pin pocket are clean, with no strings. Clean them up if needed.

## What to do if something is off

- **Too tight:** check your slicer for horizontal expansion or elephant foot first. Then print one more piece to compare.
- **Too loose, or the pin rattles:** same idea, other direction. Check your flow and your filament.
- **Still wrong:** the clearances are in `../src/make_shell.py` (for example the 0.22 mm insert seat) and `../src/make_joint.py` (for example the 0.19 mm tooth clearance). Change them, run `../build.sh`, and print the new pieces. If you find a good value, please open an issue and tell me your printer, filament and slicer.
