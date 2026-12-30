# The machines of Astr0's Funhouse

A room below the roadside stop at the Long Haul, full of games. Every one is a thing that somebody in this world could
have built, found, or kept alive. The names and ideas are ours. What stands on and around the machines is New Vegas's
own, from the player's own files. All are played flat and in the headset.

| | Machine | What it is, and how it is played | Why it is here |
|---|---|---|---|
| 1 | **Astr0's Funhouse** *(plays)* | Pinball: the Mojave in miniature with a coaster, a vault, a rocket and gunfights. | Astr0 built it first, so that people would stop. |
| 2 | **Night Haul** *(plays)* | Pinball: loads from the Mojave to the Capital in one night, on a tank that runs dry. | The drivers of the stop made it from three dead trucks, about the road they no longer drive. |
| 3 | **Pop Goes the Gecko** | Nine holes and a mallet; geckos come up faster and faster, and one in ten is a brahmin calf that must not be hit. Flat: nine keys or look and click. Headset: swing the mallet. | A trapper's children wanted to help. It is made from a workbench, pistons and stuffed hides. |
| 4 | **Bottle Row** *(plays in the flat test)* | A shooting gallery with bottles, cans and tin raiders on three moving chains. Aim by looking or with the arrow keys. Twenty shots per round. | Guards must practise, and here the bullets stay in a sandbag wall. The rifle's own chain stops theft. |
| 5 | **Hands Off** | A claw game. The arm comes from a broken Mister Handy and grabs real goods: stimpaks, caps, a teddy bear. Flat: four directions and drop. Headset: a stick and a button. | The trader's way to be rid of what nobody buys. The robot still apologises when it misses. |
| 6 | **Eighty Miles** | A driving game without any screen: a painted road runs around a drum, and a tin car must stay on it while wrecks and brahmin come. Flat: left and right. Headset: hold the wheel. | An old driving-school trainer from before the war. It only needs a motor and a lamp. |
| 7 | **Scrap Boxers** *(plays)* | Two small robots made of junk slug it out in a ring until a head pops off its spring. Three rivals, each with a temper of its own: a toaster with manners, a sergeant under steam, and a cash register that wants its money. Flat: left, right and guard. Headset: a lever in each hand. | A robot mechanic's test bench, until people started to bet on it. |
| 8 | **Cap Slide** | Drop a cap on a moving shelf, and it may push others over the edge. Flat and headset: choose where, and let go. | The only machine that earns. It pays for the lamps of the whole room. |

Two more pinball tables would cost least after these, followed by *Cap Slide*, which needs few new parts.

## What a second pinball table shares

`kit.py`, `solids.py`, `machine.py`, `paint.py` for the models; `table.hpp`, `game.hpp`, `table_view.hpp`, `talk.hpp`,
`speaker.hpp`, `headset.hpp` and `plugin.cpp` for the game. So the ball, flippers, slings, bumpers, top lanes, plunger, tilt,
bonus, coins, high scores, display, cabinet, camera, light, sounds, hands and the test player are the same for every table.

A table is a folder with:

- `layout.py`: walls, targets, holes, rail, lamps and miniatures of its middle,
- `pictures.py` and `models.py`: its paint and what stands in the middle,
- `game.hpp`: its own rules,
- `view.hpp`, `talk.hpp`, `machine.hpp`: what moves on it alone and who speaks.

Then it needs a line in `kit.py` (`TABLES`), `build.py` (`MACHINES`) and `plugin.cpp` (`Kinds`), and a test like
`../tests/pinball-night-haul.cpp`. The arcade machines share the finding, coins, high scores, light, display, hands
and voices, but need rules and a body of their own. `scrap_boxers/` shows how: its rules build on `arcade.hpp`, its view on
`model_view.hpp`, its machine on `machine.hpp`, and its `models.py` says itself what its parts, its body and its corners are.

## How to put a machine into a room

Make `FCPinball.esp` a master and place one of its activators. Nothing else is needed: the plugin finds the machine, and
hangs its miniatures and its lamp by itself.

| Machine | Form in `FCPinball.esp` | Editor id |
|---|---|---|
| Astr0's Funhouse | `000800` | `FCPinballTable` |
| Night Haul | `000806` | `FCPinballNightHaul` |
| Scrap Boxers | `000807` | `FCPinballScrapBoxers` |
| Bottle Row | `000808` | `FCPinballBottleRow` |

The origin is on the floor under the middle of the machine's front; the player stands before it and looks along +Y. Several machines of
one kind may stand at once. They share one list of high scores.

## Room

70 game units are 1 metre. A pinball cabinet takes 58 units across, 128 deep (from 5 before its origin to 123 behind) and
141 high. The player stands 43 units before it when flat and 30 in the headset, and needs a way to pass behind.

Scrap Boxers takes 58 units across, 70 deep (from 7 before its origin to 63 behind) and 128 high. Its player stands 43 units
before it as well.

- For each machine: a bay 100 wide and 250 deep, with 122 for the player and those who pass.
- For all eight, four on each long wall with a shared walk between them: **at least 480 wide (along the walls) and 520 deep,
  256 high** inside; better 640 by 640, with a counter, a jukebox and a door that no machine blocks.
- Bottle Row needs a separate bay across the short end. Its bounds are 322 units wide,
  350 deep and 186 high, from 6 units in front of the origin to 344 behind it.
  Leave room in front for the player at 43 units and a passage behind the player.
  It has no fixed placement in the three-machine repair room.
- The ceiling above a machine must be free up to 190: its lamp hangs 150 above the floor, and a tall player in the
  headset leans over the glass.
