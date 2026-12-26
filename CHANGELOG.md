# Changelog

## December 2026: WebGPU, new rides, a start file for Windows
- The web park draws through WebGPU (three.js r188, all materials rewritten in TSL): same colours as the Blender pictures, reversed
  depth, 4x multisampling, the still-picture average. Browsers without WebGPU get WebGL 2, and a badge always says which one runs
- Fourteen new original rides, packed from bricks like everything else: Horizon Wheel, Orchard Carousel, Ribbon Swings, Cowbell Drop,
  Lantern Whirl, Tulip Hopper, Longsled Swing, Balloon Chaser (a coaster with a loop and banked turns), Canyon Flume, Skyline Monorail,
  Lantern Canal Glide, Icefloe Drift, Lily Pad Rafts, Mosaic Rowboats. The four older coasters have moving brick trains
- Every ride moves in the web park and in the Blender films by the same maths, has a seat with a view you can turn, and can be
  watched from outside; a button parks them all
- `start-windows.bat`: double-click to open the park on a Windows PC, nothing to install
- New Blender films (on board the Balloon Chaser, the rides from outside, a new flythrough), ten stills, new panoramas
- Checks: a fifth gate for WebGPU, its fallback and rides in step with the films; brick packing is cached, so rebuilds are quicker

## The first fifty loops
Fifty loops of plan, build, separate check and score. Scores are out of 100; every loop's plan and result is in `state/loop_NN.md`.

## Loops 41 to 50: panoramas, films, finish
- A 360° picture for each of the eleven zones, opened from the zone card (41)
- Path kerbs that reach the ground, smooth coaster curves on fewer posts, an uneven flower field with hedges, hotels and
  aquarium built from large bricks with roof studs (42, 45)
- Lawns as studded base plates, with raised studs near the camera, studded snow and paved squares (43 to 45)
- Clouds, a bluer morning, stills, ride film, flythrough, Colab notebook for 4K renders (44, 45)
- Four single trials on top of a score of 100: farmland round the flower field, wider brick tones and more light, a finer lake kerb,
  lawn studs kept clear of walls (46 to 49). None could score higher, so each was taken back
- Release: the parts of those trials the Evaluator liked better, corrected, with new panoramas, stills and films (50)

## Loops 36 to 40: the web park
- Tour and ride camera comfort, zone cards that fly to each zone, golden hour in place (36, 37)
- Clean thin lines through an averaged picture while the view rests (38)
- Zones load after the first picture (39); a light version for phones (40)

## Loops 30 to 35: the remaining zones and life
- Glasshouse Gardens, Alpine Cable Village, Balloon Fair, Windmill Polder, Frost Hollow (30 to 34)
- 1 653 brick plants, 170 visitors, lamps and benches (35)

## Loops 18 to 29: first set pieces and the look
- Citrus grove, red-rock railroad, kite meadow, mosaic lagoon, lantern market (18 to 24); loop 18 was taken back and redone
- Ground colour as one landscape (25), glossy brick plastic (26), aquarium (27), beach and flower field (28), round studs
  and golden hour (29)

## Loops 9 to 17: entrance, brick engine, matching colours
- Park wall, hedge and gate; compressed and instanced bricks; a check that every brick is held; the web park shows
  Blender's own colours, sky and sun shadow

## Loops 1 to 8: the ground
- Repository, checks and scoring; terrain, sea, terraces, paths, buildings, tour, four coasters
