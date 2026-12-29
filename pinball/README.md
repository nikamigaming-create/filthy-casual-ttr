# Astr0's Funhouse

Arcade machines for Fallout: New Vegas, flat and in VR. There are two pinball tables, a boxing ring and a shooting gallery, and `MACHINES.md` lists the games that will fill the room below the Long Haul's roadside stop.

- **Astr0's Funhouse:** the Mojave in miniature, with a roller coaster above it. It stands in the Prospector Saloon in Goodsprings.
- **Night Haul:** loads from the Mojave to the Capital on a tank that runs dry. The optional arcade patch places it below the Long Haul stop.
- **Scrap Boxers:** two small robots in a ring, a lever for each fist, until a head pops off its spring. The arcade patch places it in the same room.
- **Bottle Row** is a twenty-shot gallery with moving targets. It has its own activator and no permanent placement.

**State: playable, not released.** See "What has been seen in the game" below for what is proven and what is not.

## Playing

The pinball tables:

| | Keyboard and mouse | Gamepad | Headset |
|---|---|---|---|
| Flippers | A and D, both Shift keys, left and right arrows, or the mouse buttons | Triggers or bumpers | Triggers |
| Plunger | Hold Space, S or the down arrow, then let go | Hold A, then let go | Take the knob with your right hand, pull and let go |
| Start a game | Space, Enter or A | A | A or X |
| Shove the cabinet | W, Q and R | D-pad up, left and right | Push against its side or front |
| Leave | E | B | B or Y, or walk away |

Scrap Boxers:

| | Keyboard and mouse | Gamepad | Headset |
|---|---|---|---|
| Left and right fist | A and D, both Shift keys, left and right arrows, or the mouse buttons | Triggers or bumpers | Take the lever's knob (grip or trigger) and push it away |
| Guard with both arms | Hold Space, S or the down arrow | Hold A | Pull a lever back: that arm guards |
| Start a game | Space, Enter or A | A | A or X |
| Leave | E | B | B or Y, or walk away |

A game takes one bottle cap, or nothing if you have none. The prizes are paid out in caps.

## Bottle Row

Start with Enter, Space or the gamepad's A button. Aim with the normal
first-person look controls or use WASD or the arrows. Click the left mouse
button, press F or squeeze the right trigger to fire. Release between shots.
E or the gamepad's B button leaves.

Each round gives you twenty shots. The brass lights count the remaining shots.
Cans score 100 points, bottles 150 and tin bandits 250. The fourth consecutive
hit doubles the target value and the seventh triples it. A miss ends the streak.
The three chains speed up every five shots. A struck target folds down until
its spring brings it back upright.

| Hits | Caps won |
|---|---|
| 0 through 7 | 0 |
| 8 through 13 | 1 |
| 14 through 17 | 3 |
| 18 or 19 | 5 |
| 20 | 8 |

The gallery remembers five high scores in a separate list. Leaving partway
through a game keeps the remaining shots in that machine for this session.

## Repairing the arcade

The original Prospector Saloon table is ready to play. Only the three placements
in `FCArcade.esp` start broken. Activate one to see which parts you lack. With
a full set, activation takes one of each part and repairs that cabinet. Nothing
is charged in caps until you start a game. Activate the cabinet again to play.

| Cabinet | Parts |
|---|---|
| Astr0's Funhouse | Conductor, sensor module, scrap electronics |
| Night Haul | Steam gauge assembly, vacuum cleaner, duct tape |
| Scrap Boxers | Toaster, pressure cooker, camera |

The three persistent references `000810`, `000811` and `000812` in that order
each remember `_FCPinballRepaired = 1` in the save. The room controls its own
lights and visitors. The common activator prompt still reads "Play" even on a
broken machine.

## What to aim for on Astr0's Funhouse

- **Coaster:** up the ramp, around the loop and back to a lane. Several rides in a row raise the prize.
- **Dinky:** swallows the ball, chews and spits it out with a prize.
- **Vault:** the three Securitrons guard it. Behind the door it keeps balls. The third one launches the REPCONN rocket and all of them come back at once.
- **Five places:** Goodsprings, the Strip, HELIOS One, Primm and Novac each act out their own story with small people, their guns and their voices. Knock their enemies over with the ball.
- **Hoover Dam:** play all five places and the last stand begins.

## What to aim for on Night Haul

- **The diner:** hands out the next haul. On the way it adds a third of a tank, and it gives the extra ball when that is lit.
- **Miles:** the loops, the overpass, the odometer and the tyres drive the little truck along the road behind the arch.
- **F-U-E-L:** the four pumps fill the tank. When it is dry the truck parks: the miles stay, and the diner sends it off again.
- **The dock:** a full tank or the lanes R-I-G open it. Two rigs parked there roll out as a convoy, with jackpots on the overpass and the loops.
- **Four hitchhikers:** all aboard, and every score counts double for a while.
- **Five towns:** Flagstaff, Amarillo, St. Louis, Pittsburgh, the Capital. Then the diner starts the Long Haul, with two balls and six shots.

Shove any table too often and it tilts.

## How to win at Scrap Boxers

- **Wait for the spring.** A fist that has just come back is soft. After a bit more than half a second it hits with all it has.
- **Hit while the other one swings.** That counts more, and it breaks off the blow.
- **Guard late.** An arm that goes up at the last moment stops the blow and leaves the other one open. Held up for long, it tires.
- **Mind the temper.** The lamps on the right show it. When a rival boils over, nothing stops its fists: guard until it is out of breath, then hit it.
- **Three rivals:** Mannerly Mort, Sgt. Kettle and the Auditor. Your neck is mended between fights. One, two or three beaten pay 1, 3 or 8 caps.

## Installing

1. In Mod Organizer 2 choose *Install a new mod from an archive* and take `build/Astr0sFunhouse.zip`.
2. Tick the mod on the left and `FCPinball.esp` on the right.
3. Start the game through Mod Organizer. The table stands in the Prospector Saloon in Goodsprings.

It works with New Vegas alone and with Tale of Two Wastelands. The headset part switches itself on when TTWVR is there. If TTWVR's menu has Ray Tracing on, the table glows less by itself, because traced light carries further.

## Building

    python build.py                  the whole mod, in build/mod
    python build.py pack             the same as build/Astr0sFunhouse.zip
    build-test.cmd                   builds the tests
    build/table-test.exe 100 1       plays 100 games by itself
    build/table-test.exe story 25 1  the same with the small people
    build/table-test.exe talk        which voice speaks when
    build/night-haul-test.exe 100 1  plays 100 games of Night Haul
    build/scrap-boxers-test.exe 1500 1  plays 1500 games of Scrap Boxers, badly, fairly and well
    build/hands-test.exe             the hands of a headset
    build/repair-test.exe            placement, missing parts, payment and rollback
    build/bottle-row-test.exe        target contours, trigger, prizes and simulated rounds
    build/replay-time-test.exe       compare game durations with and without automatic flippers
    python -m bottle_row.layout      refresh the gallery dimensions after a layout change
    python -B ../tests/pinball-bottle-model.py    verify its geometry without a game
    python -B preview.py bottle_row picture.png gallery    inspect sight lines and target positions
    python preview.py night_haul picture.png player     draws a machine without the game

The [private flat checks](../tests/pinball-game/README.md) play one cabinet
through to its score and verify that the player leaves.

A test inside the game can steer the table through environment variables. They are listed in `trial.hpp` and `funhouse/film.hpp`. `reel/` makes the films: `reel/build.cmd` and Blender for the one from our own models, `reel/cut.py` for sound and cutting.

Each machine has a folder: `funhouse/`, `night_haul/` and `scrap_boxers/`. Its `layout.py` holds every place on it, and the models, the physics and the pictures all read that. The cabinets, the playfields, the ball, the rails, the ring, and the boxers' posts, springs, arms and eyes are our own models. Everything else is New Vegas's own: the plugin names those models and voices and the game reads them from the player's files. None of them is in this folder or in the mod.

| File | |
|---|---|
| `kit.py`, `solids.py`, `machine.py`, `paint.py` | What all tables share: measures, shapes, the cabinet, painting |
| `table.hpp` | The ball, flippers, walls and rails |
| `arcade.hpp`, `model_view.hpp` | What all machines share: coins, points, high scores, lamps and display |
| `game.hpp`, `table_view.hpp`, `pinball_machine.hpp` | What the pinball tables add: balls, bonus, tilt, plunger, shoves |
| `native_model.hpp`, `speaker.hpp`, `talk.hpp`, `effects.hpp` | Shows and sounds all of that in the game |
| `machine.hpp` | What the plugin asks of every machine |
| `headset.hpp`, `input_layer.cpp` | Hands in a headset |
| `plugin.cpp` | Finding the machines, using one and leaving it, light, saved scores, the menu page |
| `trial.hpp`, `self_player.hpp` | What tests may ask for, and the player that plays by itself |
| `<table>/game.hpp`, `view.hpp`, `talk.hpp`, `machine.hpp` | The table's own rules, moving things and voices |
| `<table>/layout.py`, `pictures.py`, `models.py` | Its places, its paint and what stands in its middle |
| `scrap_boxers/boxer.hpp`, `rival.hpp`, `hands.hpp`, `self_player.hpp` | How a boxer moves, what the rivals think, the two levers, and the player that boxes by itself |
| `funhouse/story.hpp`, `figure.hpp`, `funhouse/people.hpp` | The small people and how they move |

Needs xNVSE, JIP LN NVSE and JohnnyGuitar NVSE. The menu page needs The Mod Configuration Menu.

## What has been seen in the game

**Bottle Row**, on December 29 in flat New Vegas, played a full scripted
round in the stop yard. Twenty hits in twenty shots scored 8,400 points. The
game took one cap, paid eight and kept the record when the player travelled
to the saloon. The test never saved. The in-game view, sound, physical input,
score after a reload, headset play and Tale of Two Wastelands are not proven.

**Astr0's Funhouse** in the saloon ran in the same session. With the flippers
at rest it completed three balls, scored 73,100 points, charged one cap and
paid no prize. The game kept that score when the player left the cabinet.

The older machines were seen on December 27 and 28, always by test scripts, never by a person at the controls.

**Night Haul**, in New Vegas alone and flat, placed by a script beside Astr0's Funhouse in the Atomic Wrangler: it is found and lit, a game costs its cap, plays to its end with 306,400 points and pays 3 caps, the high score stays, and a save loaded in the same room shows both tables clean. 47 to 75 pictures a second there, with both tables. Not seen: the headset, Tale of Two Wastelands, the convoy and the Long Haul itself (only the tests outside the game reach them), a person playing.

**Scrap Boxers**, in New Vegas alone and flat, placed by a script in the Atomic Wrangler and played by the test player: whole games, one won against all three rivals (179,650 points, 8 caps) and two lost to the last of them (3 caps each), the second with the build that is in the mod now. Seen: the coin, the rivals coming up through the mat, tempers, the toast, heads flying off and lying on the mat, the end, the prize, leaving. In the simulated headset with Tale of Two Wastelands both hands took the levers and beat up 10,200 points, but the picture there stood still on the room, so the view in the headset was not seen. Not seen: a real key, mouse button or gamepad (the test tells the machine what is pressed), Tale of Two Wastelands flat, a real headset, the high score after loading a save, how it sounds, a person playing.

**Astr0's Funhouse.** Since it was taken apart into shared pieces and its own, it was played again in New Vegas alone, flat, in the Prospector Saloon and in the Atomic Wrangler. The rest of this list was seen before that:

- **New Vegas alone, flat:** stepping up, full games played by the machine, score, the cap a game costs, prizes in caps, a high score that stays, leaving, and the menu page. Also walking up through the saloon, the game's own "E) Play", and a filmed minute with the coaster, several balls and a nuke at 50 to 60 pictures a second most of the time, now and then fewer. The view while playing holds the whole table, from the front rail to the score, at 1920x1080; its height is the same on every wider screen, and by calculation it also fits 16:10, 21:9 and 4:3. (The filmed minute is older and cuts off the apron.)
- **Tale of Two Wastelands, flat:** the table, play, score and leaving.
- **VR in the simulated headset:** with ray tracing, A to start, pulling the plunger with the right hand, the triggers on the flippers and a rally; without it, stepping up from across the room, a rally to 74,300 points and leaving; also "Play" shown where the hand points at the playfield, and A and B for stepping up and leaving.
- **Every scene of the film:** the coaster's loop, the vault door, Dinky, a gunfight, a big nuke, several balls at once.

The rubber on the right side came after the ray-traced film and is not in it. With it the table was seen again in New Vegas alone and in
the simulated headset, not in Tale of Two Wastelands.

Not seen yet:

- a real headset, or a person playing with a real keyboard, mouse or gamepad;
- how the voices and sounds come across in the game. That they are played, and when, is written down by a test;
- pushing the cabinet with a hand, and the *Defaults* button of the menu page;
- the headset version together with Tale of Two Wastelands.

In the headset TTWVR can go on showing its small "Play" label over the table while a game is running.
