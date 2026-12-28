# Astr0's Funhouse

Pinball for Fallout: New Vegas, flat and in VR. There are two tables so far, and `MACHINES.md` lists the games that will fill the room below the Long Haul's roadside stop.

- **Astr0's Funhouse:** the Mojave in miniature, with a roller coaster above it. It stands in the Prospector Saloon in Goodsprings.
- **Night Haul:** loads from the Mojave to the Capital on a tank that runs dry. It is in the mod, but stands nowhere until the room for it is built.

**State: playable, not released.** See "What has been seen in the game" below for what is proven and what is not.

## Playing

| | Keyboard and mouse | Gamepad | Headset |
|---|---|---|---|
| Flippers | A and D, both Shift keys, left and right arrows, or the mouse buttons | Triggers or bumpers | Triggers |
| Plunger | Hold Space, S or the down arrow, then let go | Hold A, then let go | Take the knob with your right hand, pull and let go |
| Start a game | Space, Enter or A | A | A or X |
| Shove the cabinet | W, Q and R | D-pad up, left and right | Push against its side or front |
| Leave | E | B | B or Y, or walk away |

A game takes one bottle cap, or nothing if you have none. The prizes are paid out in caps.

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
    build/hands-test.exe             the hands of a headset
    python preview.py night_haul picture.png player     draws a table without the game

A test inside the game can steer the table through environment variables. They are listed in `trial.hpp` and `funhouse/film.hpp`. `reel/` makes the films: `reel/build.cmd` and Blender for the one from our own models, `reel/cut.py` for sound and cutting.

Each table has a folder: `funhouse/` and `night_haul/`. Its `layout.py` holds every place on it, and the models, the physics and the pictures all read that. The cabinets, the playfields, the ball and the rails are our own models. Everything else is New Vegas's own: the plugin names those models and voices and the game reads them from the player's files. None of them is in this folder or in the mod.

| File | |
|---|---|
| `kit.py`, `solids.py`, `machine.py`, `paint.py` | What all tables share: measures, shapes, the cabinet, painting |
| `table.hpp` | The ball, flippers, walls and rails |
| `game.hpp` | Coins, balls, bonus, tilt, points and high scores |
| `table_view.hpp`, `native_model.hpp`, `speaker.hpp`, `talk.hpp`, `effects.hpp` | Shows and sounds all of that in the game |
| `machine.hpp` | What the plugin asks of every machine |
| `headset.hpp`, `input_layer.cpp` | Hands in a headset |
| `plugin.cpp` | Finding the machines, using one and leaving it, light, saved scores, the menu page |
| `trial.hpp`, `self_player.hpp` | What tests may ask for, and the player that plays by itself |
| `<table>/game.hpp`, `view.hpp`, `talk.hpp`, `machine.hpp` | The table's own rules, moving things and voices |
| `<table>/layout.py`, `pictures.py`, `models.py` | Its places, its paint and what stands in its middle |
| `funhouse/story.hpp`, `figure.hpp`, `funhouse/people.hpp` | The small people and how they move |

Needs xNVSE, JIP LN NVSE and JohnnyGuitar NVSE. The menu page needs The Mod Configuration Menu.

## What has been seen in the game

Seen on December 27 and 28, always by test scripts, never by a person at the controls.

**Night Haul**, in New Vegas alone and flat, placed by a script beside Astr0's Funhouse in the Atomic Wrangler: it is found and lit, a game costs its cap, plays to its end with 306,400 points and pays 3 caps, the high score stays, and a save loaded in the same room shows both tables clean. 47 to 75 pictures a second there, with both tables. Not seen: the headset, Tale of Two Wastelands, the convoy and the Long Haul itself (only the tests outside the game reach them), a person playing.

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
