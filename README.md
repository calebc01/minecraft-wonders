# Minecraft Wonders

A Python tool that rewrites a Minecraft Java world to give it more to discover: lost cities, castles, underground halls, mountain roads, and people living
(or no longer living) in them. It edits the save files directly, so there is no mod to install and the result is an ordinary world. Every run designs everything afresh.

![Lost cities, dwarf-halls, lava caverns and castles](docs/cities-and-depths.jpg)

*Pictures here come from the project's own preview renderer, not from in-game screenshots.
More: [one-of-a-kind sights](docs/one-of-a-kind.jpg), [landmarks](docs/landmarks.jpg), [mountain cities](docs/mountain-cities.jpg), [mountain roads](docs/mountain-roads.jpg), [strip mine](docs/strip-mine.jpg).*

[What it adds](#what-it-adds) | [Run it](#run-it) | [Who lives there](#who-lives-there) | [How it works](#how-it-works) | [Good to know](#good-to-know)

## What it adds

- **Dwarf-holds**: three levels, each about a third of the way down and each with its own stair: an upper level of rooms, then a pillared hall with forges and a bridge over a chasm, then mines at Y -58, where diamonds are thickest.
- **Mountain fortresses**: a gate and towers cut into a mountainside, halls behind them, and a shaft down through the mines to a lava hollow.
- **Mountain cities**: a whole city cut into a mountain. A gate and great hall at the foot, storeys of narrow passages and rooms with windows on the cliffs,
  cells and crypts far below, and one spiral stair from the lowest pit to a tower on the peak. They need a tall mountain, so a flat world has none.
- **Jungle pyramids**: stepped temples whose traps really work (see below). They only appear in jungle.
- **Sky cities** on clouds of wool and snow, high overhead. No stair or road leads up: fly, or build. They are held by breezes, evokers and worse. Somewhere up there is a worn elytra.
- **World trees**: hollow giants you climb from the inside, with walkways along the limbs and a chamber under the roots.
- **Fallen cities**: only foundations and open cellars left. Many cellars have filled with earth, so dig for the chests.
- **Lost cities**: walled, with towers, arches, a cathedral or stepped temple, and catacombs under the streets. Most have only a few great towers; now and then one
  still has a whole skyline of them.
- **Aqueducts** from high ground down to a city. They are rare: each city has at most a one-in-five chance, and no world has more than one. They stand on as many tiers of arches as the valley needs.
- **Great pits**: two buried levels to explore, then a lava cavern or a sunken city, 45 to 57 blocks down in all. Three different stairs join them, out of nine kinds:
  open shafts, twin stairs, stepwells, spiral stairs, grand stairs, timbered shafts, plunge pools and others. Each level was something once: tombs, barracks, gardens, mines...
- **Strip mines**: an open pit up to 170 blocks across, cut in five to nine steps. A railway and ramps wind from the yard to the floor, past ore showing in the walls, caves left open where the digging broke into them (flooded ones are bricked up), scaffolds up the faces, drill rigs, a conveyor, a crane and a great steam shovel. At the bottom is whatever made them stop digging.
- **Nether cities** that came up through the ground: Nether stone, scorched land all round, and a giant working portal on the plaza.
  Rare: about one world in three has one, and never more than one. Under those held by piglins, rough tunnels run to the nearest gold, which is gone; other ores are left alone.
- **One-of-a-kind sights**: 60 strange things, no more than one of each in a world: a whale with a village on her back, a crashed starship with its lights still flashing
  at the end of its furrow, a broken galleon, a beanstalk, a crab wearing a castle, a piano you can play by walking on it, a wave that stopped. A 3000-block world gets about nine, chosen to suit
  the land and never repeated, so two worlds rarely share many. Each has its own story to read and at most three chests.
- **Monuments**: 46 kinds of building and statue (chapels, mosques, pagodas, temples, tombs, colossal figures, windmills, observatories...). They stand among the houses of
  cities, on their outskirts, and now and then alone in the wild. Each city leans toward one or two traditions, which also decide whether a cathedral, grand mosque,
  pantheon or great temple stands on its plaza. Arches, wayside shrines, statues and graves line the roads. All of it decays like its neighbors.
- **Castles** on high ground, with a keep and a dungeon.
- **Cities worn away by time**: about one walled city in three. Most of it is down to footings and open cellars, with stretches of wall, a few broken
  buildings and the shell of the cathedral still standing. Nobody ever lives there. The catacombs underneath are whole.
- **Fallen stars**: now and then a city or castle has been struck, about one in thirteen, leaving a crater with something worth digging out at the bottom.
- **Old roads** to nearly every great site. They climb gently: cut into hillsides behind retaining walls, banked up over dips, carried over gaps and
  water on viaducts, and now and then tunnelled. Near villagers they are kept up; near raiders they are shabby but mostly whole; near ruins the paving is broken,
  spans have fallen and woods have grown over.
- **Ways in** that carry each road right up to the entrance, whatever lies between: steps with landings, walled ramps, arched bridges, and at some castles and fortresses
  a timber drawbridge over a ditch.
- **Forks** where a side road leaves for a hut, a shrine, a lighthouse or something stranger. Most have a signpost with the name, direction and distance of each
  place, as far as the boards and the lettering have lasted.
- **Mountain roads** that wind up to a castle on a height, or to a lone tower on a peak. Two lit pillars mark where each one begins.
- **Hermit huts**: a garden, a fire and a chest of food with worn-out gear. The most common find.
- **Cave dwellings** cut by hand into steep mountainsides, from one snug room to a warren on several levels. Hermits, monks, smugglers, miners and others lived in them.
- **Small ruins**: watchtowers, stone circles, temples, colossi, barrows and lone arches. Now and then, a lighthouse or a giant's skeleton.

This is what remains of a once great civilization. Ruins are the most common sight, then old strongholds that raiders have moved into, and now and then a city or castle that villagers still keep up. Ruins are truly abandoned. See "Who lives there" below.

![Steps to a mountain city, a bridge to a fortress, and two drawbridges](docs/roads-to-the-gate.jpg)

Chests, named relics, monster spawners and lectern journals are scattered through all of it.
Some journals point to other sites. Every run is different unless you give it a seed.

## Run it

Needs Python 3.10 or newer.

```powershell
pip install -r requirements.txt
```

Close the world in Minecraft first, then:

```powershell
python -m wonders "Discovery World"
```

This makes a **new copy** called "Discovery World Wonders" and leaves the original alone.

### New worlds: generate the land first

The tool can only build on land the game has already generated, and a world opened once has only about
1000 x 1000 blocks. Add `--size` and it generates the rest for you, with no flying:

```powershell
python -m wonders "Discovery World" --size 3000
```

That is a square 3000 blocks across, centred on spawn. It took about 3 1/2 minutes on the PC this was written on,
and 6000 took about 15. The most it accepts is 8000. It runs your installed Minecraft's own server mode in the
background, so the land is exactly what the game would have made. Nothing is downloaded, and only this computer can reach it.
The first time, it asks you to accept the Minecraft EULA. The version that last opened the world must be installed.

### How far apart things are

Great sites (everything above except roads, huts and small ruins) are spread the way the game spreads End cities: at most one in each
640-block square, never closer than about 350 blocks to each other or to spawn, and some squares stay empty.
Huts and small ruins are scattered thinly in between. Use `--spacing 1000` for rarer sites, `--spacing 400` for more.

| Option | What it does |
|---|---|
| `--plan` | List what would be built (spoilers) and change nothing |
| `--in-place` | Change the world itself; a full zip backup goes in `.minecraft/backups` first |
| `--name "..."` | Name for the new copy |
| `--seed 123` | Repeat a result (same world, same options) |
| `--size 3000` | First generate a square of land this many blocks across |
| `--spacing 640` | Typical blocks between great sites; larger is rarer |
| `--radius 800` | Only build this close to spawn |
| `--only city,road` | Only these kinds: city, ruins, hold, castle, pit, fortress, carved (mountain city), pyramid, sky, nether, strip (strip mine), tree, marvel (one-of-a-kind sights), monument, small, hut, cave, bones, lighthouse, eyrie, road |
| `--loot 0.5` | Fewer chests and filled barrels; higher for more. Every kind of place has a cap, however many rooms it has (about 22 chests in a city, 18 in a Nether city, 15 in a fortress or sky city, 14 in a castle, 1 to 4 in small places), and this scales the cap too |
| `--people 0.5` | Fewer places lived in; `0` leaves the whole world empty, mostly in ruins |
| `--no-spawners` | No monster spawners (raiders still appear; use `--people 0` for none) |
| `--protect-minutes 10` | Leave areas alone where players spent longer than this |

## Who lives there

- **Villagers** live in a few of the cities and castles, and in most world trees, lighthouses, huts and caves. They have names, beds, jobs, gardens, a bell, lit streets
  and usually an iron golem. An elder sells one relic. Masonry, roads and bridges are kept up. Only the lived-in quarter is safe: catacombs and depths keep their monsters.
- **Raiders** hold more than villagers do: old cities, castles, fortresses and mountain towers, all decaying but mostly standing. Many keep a captive in a cell: press the button to free them, but deal with the
  guards first, since they attack villagers. A freed captive sells a relic for one emerald.
- **Sky cities** always belong to the storm: about a dozen breezes, four evokers, an illusioner and a witch, with a guard of their own on the isle that holds the wings.
- **Nether cities** belong either to piglins (with brutes and hoglins) or to wither skeletons and blazes. Gold armor calms ordinary piglins, but not brutes.
- Creatures placed in these cities never despawn, so they are still there when you come back. Spawners in the streets replace the ones you kill, day or night, while you are within 24 blocks.
- **Nobody** lives in dwarf-holds, pits, pyramids, fallen cities, small ruins, or any city, castle or fortress that lies in ruins.
- **Mysteries**: once in a while a landmark stands empty but in perfect order, with the lamps lit and the beds made. Three books, by three hands, lie about the place.
  About every other 3000-block world has a great one. Empty huts, caves, lighthouses and lone towers can have a small one.

![The same castle and city held by villagers, by raiders, and by nobody](docs/villagers-raiders-ruins.jpg)

How a place looks tells you who has it. Villagers keep it whole. Where raiders live, roofs have holes, walls are chipped and a tower may have fallen. Ruined cities and castles
are real ruins: broken walls, open roofs, fallen towers with their rubble where it landed, and moss, vines and trees growing through.
The decay goes all the way down. In the catacombs, cells and mines below them, and all through a ruined mountain city, roofs have caved in, lamps have gone out,
roots and webs hang over everything, and monsters have moved in. A cave-in never blocks the way: there is always room to climb over it.
Of the walled and mountain cities and the castles, about half or more are ruins, 25 to 35% are held by raiders and 13 to 17% by villagers.

Raiders hold the whole of a place. The captain keeps a small bodyguard in the middle, and the rest stand watch in ones, twos and threes through the streets, halls and towers.

Raider strongholds come in three difficulties, and the loot follows:

| | Who | Loot |
|---|---|---|
| 1 | Pillagers and vindicators under a captain | Ordinary |
| 2 | Adds an evoker or illusioner, a witch, sometimes a ravager, and some enchanted weapons | Raiders' spoils, bigger hoards |
| 3 | About 40% more of them: evokers, an illusioner, a witch, ravagers with riders, better weapons | An extra hoard, the best chests, relics in every hoard |

Places where villagers live have less treasure than average. 

## How it works

Everything is plain Python with numpy and scipy. No Minecraft code is included or modified.

1. **Generate land (optional).** With `--size`, [grow.py](wonders/grow.py) runs the server that ships inside your installed Minecraft, reachable only from your own computer,
   and asks it to load the missing chunks. It works in batches and restarts the server between them, because one server runs out of memory on a big world.
2. **Survey.** [world.py](wonders/world.py) reads the region files, using its own small NBT and region code ([nbt.py](wonders/nbt.py), [region.py](wonders/region.py)), into height, water and biome maps.
   It also marks what must not be touched: signs of building, places where players spent time, spawn, and the game's own structures.
3. **Plan.** [planner.py](wonders/planner.py) cuts the map into squares and tries one great site in each. Candidate spots are scored on what the kind of place needs: a castle wants height,
   a mountain city wants a tall steep slope, a pit wants flat ground with deep rock below. Smaller finds then fill the gaps.
   Roads are routed over the terrain with a limit on their slope, which is what makes them wind.
4. **Decide what happened there.** [folk.py](wonders/folk.py) settles whether villagers, raiders or nobody holds each place, and how dangerous it is. That decides its upkeep, loot, guards and stories.
5. **Build.** Each kind of place has a generator in [wonders/gen](wonders/gen). It composes rooms, walls, stairs and towers in a block array and fits them to the ground.
   [decay.py](wonders/gen/decay.py) then ages the result: it breaks walls, opens roofs, topples towers and lets moss and vines in.
6. **Fill.** [loot.py](wonders/loot.py) places chests and thins them where they crowd together. [library.py](wonders/library.py) assigns the books once every site is known, so that each suits who lived there and why they left
   and no story repeats.
7. **Save.** Only the chunk sections that changed are written, and protected ones are put back exactly as they were. Minecraft works out the lighting again when you first visit.

All the randomness comes from one seed, so the same seed, world, options and version of the tool give the same result.

## Pyramid traps (spoilers)

Pressure plates among the paving fire poisoned arrows, bring down a gravel roof, open hidden walls onto rooms full of
spawners, or drop the floor into a spiked pit (there is a ladder out). One chest is a bomb. All of it is ordinary redstone and gravel,
so you can spot it, disarm it, or set it off from a distance. With `--no-spawners` the hidden rooms hold only treasure.

## Good to know

- It avoids player-made blocks, places players have spent time in, spawn and beds, and vanilla structures
  (mineshafts and dungeons nobody has opened are the exceptions). Detection is good but not perfect, so keep the backup.
- You can run it again after exploring further, or with a larger `--size`. It keeps its distance from its own earlier sites.
- `wonders.json` in the world folder lists every site with coordinates. It is all spoilers.
- Works on Java Edition worlds from 1.21 on. Bedrock is not supported. So far it has only been run on Windows.
- The first time you visit a site the game works out its lighting, so expect a brief stutter.
- Each great site has exactly one book about itself, on a lectern or in a chest: who lives there now, or why the people left (the wells dried up, raiders burned it or drove them out, monsters made it unsafe, or nobody knows, and only explorers have left notes). No book mentions any other place. Other books are tales and hermits' notes, chosen to suit
  the place and whoever lives there, and none repeats within a world. A lectern can be empty.
- Barrels hold everyday stores (food, fuel, wool, the odd tool). The treasure is in the chests.
- Villagers can die: monsters at night and any raiders they meet are a real danger to them.
- Ruins are ruined: some upper floors and tower chests need a few blocks of your own to reach.

## Developer tools

`pip install numba pillow`, then:

- `python tools/walk.py WORLD [ORIGINAL]` walks every site like a player and reports chests it cannot reach.
- `python tools/loadcheck.py WORLD` reads the changed land with Minecraft's own code and reports anything it dislikes.
- `python tools/books.py WORLD` checks that no book repeats and that each great site has one book about itself, and that none mentions another place.
- `python tools/floating.py WORLD [ORIGINAL]` checks that every aqueduct stands on the ground.
- `python tools/plugged.py WORLD ORIGINAL` checks that the dry caves a strip mine broke into still stand open, and shows what closes the flooded ones.
- `python tools/spread.py WORLD...` measures how well the enemies of each place are spread over it.
- `python tools/arrive.py WORLD...` walks the last stretch of every road and reports any entrance it cannot get to.
- `python tools/joined.py WORLD UNBUILT_LAND` follows the paving from each entrance out into open country and reports any gap. Build the world with `WONDERS_UNWORN=1` set and the roads are laid as new, so every gap it finds is a mistake rather than decay.
- `python tools/skyline.py WORLD UNBUILT_LAND` lists everything that stands 30 blocks or more above the land round it.
- `python tools/joins.py OUT.jpg HOW_MANY UNBUILT_LAND WORLD...` photographs how roads meet the places they lead to.
- `python tools/roadmap.py WORLD SEED [SPACING] [map.png]` plans a world without changing it, lists its roads and draws them on a map.
- `python tools/rails.py WORLD` follows the railway down every strip mine and reports breaks.
- `python tools/engine.py WORLD` and `python tools/alive.py WORLD` run a scratch copy in the real game engine, to see what changes and how the villagers fare. They write to the world, so never use one you play.
- `tools/render.py` draws previews using the game's own textures.

---

Released under the [MIT License](LICENSE).

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.
