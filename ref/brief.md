# Reference brief (loop 02) — NEVER SHIPPED

Research notes on the reference site. Real names appear here only. Nothing in this file may be
copied into data/, build/, web/, render/, colab/ or renders. Sources: Wikipedia/Wikiwand article on
the resort and the resort's own "best rides" page (read 2026-12-13). Geometry sources (OSM, USGS,
plus one alternative each: api.openstreetmap.org, api.opentopodata.org) were refused by this
environment's network, so the layout is a coarse hand-placed schematic built from the public
descriptions below, not traced from any map or satellite image.

## Site facts
- LEGOLAND California Resort, Carlsbad CA, ~35 miles north of San Diego; opened 20 Mar 1999
  (first outside Europe) with eight areas. ~128 acres resort. Centre ≈ 33.12667 N, 117.31111 W.
- Coastal hills; I-5 and the Pacific lie to the west. Carlsbad Ranch flower fields (~50 acres of
  ranunculus in colour bands on a hillside) are a neighbouring attraction → generic flower bands only.
- Main entrance at the central south of the park. Areas radiate clockwise from the entrance.
- Central lake (1.73 acres) inside the miniature-city land, with a boat ride around it.
- Castle Hill, Imagination Zone, Land of Adventure, Ninjago World on the north and east sides.
- Aquarium (SEA LIFE, opened 2008, 36,000 sq ft, two storeys, 35 ft tunnel) and the dinosaur land
  on the south side near the entrance.
- Water park (opened 2010, 5.5 acres, Chima expansion 2014), separate ticket, next to Fun Town.
- Hotels: LEGOLAND Hotel (250 rooms, 2013) near the top of the map close to Ninjago World;
  LEGOLAND Castle Hotel (250 rooms, 2018).

## Real lands (current + former)
The Beginning (entrance) · Dino Valley (ex Explorer Island / Dino Island) · Fun Town · Miniland USA
(+ The Lake) · Castle Hill · Imagination Zone · Pirate Shores (2006) · Land of Adventure (2008,
1920s Egypt) · LEGO Ninjago World (2016) · The LEGO Movie World (2021, ex Heartlake City / DUPLO
Village) · LEGO Galaxy (2024) · former: Village Green, The Ridge, Explore Village, The Garden,
Star Wars Miniland, Playtown, Block of Fame.

## Real rides
- Coasters: The Dragon (Castle Hill), LEGO Technic Coaster (Imagination Zone, ex Project X),
  Coastersaurus (Dino Valley), GalactiCoaster (LEGO Galaxy), kids' Cargo Ace.
- Water / boat: Coast Cruise (lake), Fairy Tale Brook, Pirate Reef, Splash Battle, Soak-N-Sail,
  Deep Sea Adventure (submarine), Aquazone Wave Racers, Orange Rush, Build-A-Raft River, Splash Out.
- Others: Captain Cranky's Challenge, Ninjago The Ride, Emmet's Flying Adventure, Unikitty's Disco
  Drop, Queen Watevra's Carousel, Beetle Bounce, Driving School, Fire Academy, Safari Trek,
  Knights' Tournament, Merlin's Challenge, Sky Cruiser, Kid Power Towers, Bionicle Blaster,
  Mindstorms, Lost Kingdom Adventure, Dune Raiders, DUPLO Little Dino Trail.
- Sub-brands / licences: DUPLO, Technic, Bionicle, Mindstorms, Friends (Heartlake), Ninjago, Chima,
  City, Adventurers, The LEGO Movie (Emmet, Unikitty, Benny, Queen Watevra), Star Wars,
  Bob the Builder, Clutch Powers, Spellbreaker, SEA LIFE / Merlin Entertainments.

## Mapping: real land on each footprint → original zone (schematic wedges clockwise from south)
| zone | wedge | real land on that footprint | original zone (shipped) | why it is unrelated |
|---|---|---|---|---|
| z01 | S  | The Beginning (entrance) | Arrival Terrace — tiled arcade, sundial clock tower | generic plaza, no mascot or gateway sculpture |
| z02 | SSW| LEGO Movie World | Citrus Grove Village — orchard village, packing house | no film, no characters |
| z03 | WSW| Fun Town (+ water park beside) | Kite Meadow — windy hilltop, kite towers | not a kids' town / driving |
| z04 | centre | Miniland USA + lake | Mosaic Lagoon — giant brick mosaic tiles, tiered fountains, rowboat pond | no miniature cities, landmarks, coastal or marine theming (also keeps clear of the aquarium brand) |
| z05 | WNW| Pirate Shores | Lantern Night Market — paper-lantern stalls, string lights | no pirates, ships or nautical theming |
| z06 | NNW| Castle Hill | Canyon Railroad — red mesas, ore-cart coaster | no castle, knights or dragon |
| z07 | N  | Imagination Zone | Glasshouse Gardens — trans-clear conservatory, giant flowers | no robots, tech, build-and-test |
| z08 | NNE| Ninjago World | Alpine Cable Village — chalets, gondola | no Asian temples, ninjas or martial arts |
| z09 | ENE| Land of Adventure | Balloon Fair — hot-air balloon festival | no desert, Egypt, tombs |
| z10 | ESE| LEGO Galaxy | Windmill Polder — windmills, tulip canals | no space, rockets, planets |
| z11 | SSE| Dino Valley | Frost Hollow — snowy winter village, toboggan coaster, ice-floe drift | no dinosaurs, fossils, safari, jungle or explorer setting |

Coasters (original, on real coaster footprints): z06 ore-cart coaster (real: The Dragon),
z07 glasshouse loop (real: Technic Coaster), z10 polder spinner (real: GalactiCoaster),
z11 toboggan coaster (real: Coastersaurus). Water-ride footprints: z04 ×2 (lake cruise + paddle),
z05 ×2, z03, z06, z07, z11 → 8.

## Caveats
- Wedge angles and radii are schematic: they keep the real topology (entrance south, lake centre,
  north/east lands, water park beside the kids' town to the west, aquarium near the entrance,
  hotels north) but positions can be off by tens of metres. Refine if an OSM source becomes reachable.
- Generic English words in real names (the beginning, the lake, the ridge, the garden) are NOT on the
  denylist because they cause false positives; distinctive names are. Evaluator checks them by eye.

- Loop 2 review: first z11 theme (rainforest gorge) kept the real land's jungle/explorer setting → G4 fail; rethemed to winter. z04's first boat-ride name echoed the real lake ride; renamed.
