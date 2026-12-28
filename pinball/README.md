# Astr0's Funhouse

A pinball table for Fallout: New Vegas, flat and in VR. The Mojave lies in miniature under the glass, and the ball rides the roller coaster above it. The table stands in the Prospector Saloon in Goodsprings.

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

## What to aim for

- **Coaster:** up the ramp, around the loop and back to a lane. Several rides in a row raise the prize.
- **Dinky:** swallows the ball, chews and spits it out with a prize.
- **Vault:** the three Securitrons guard it. Behind the door it keeps balls. The third one launches the REPCONN rocket and all of them come back at once.
- **Five places:** Goodsprings, the Strip, HELIOS One, Primm and Novac each act out their own story with small people, their guns and their voices. Knock their enemies over with the ball.
- **Hoover Dam:** play all five places and the last stand begins.

Shove too often and the table tilts.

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
    build/hands-test.exe             the hands of a headset

A test inside the game can steer the table through environment variables. They are listed in `trial.hpp`. `reel/` makes the films: `reel/build.cmd` and Blender for the one from our own models, `reel/cut.py` for sound and cutting.

`layout.py` holds every place on the table. The models, the physics and the pictures all read it. The cabinet, the playfield, the ball and the coaster are our own models. Everything else is New Vegas's own: the plugin names those models and voices and the game reads them from the player's files. None of them is in this folder or in the mod.

| File | |
|---|---|
| `table.hpp` | The ball, flippers, walls and rails |
| `game.hpp` | The rules, points, lamps and high scores |
| `story.hpp`, `figure.hpp`, `effects.hpp` | The small people, how they move, fire and smoke |
| `table_view.hpp`, `people.hpp`, `voice.hpp`, `talk.hpp` | Shows and sounds all of that in the game |
| `headset.hpp`, `input_layer.cpp` | Hands in a headset |
| `take.hpp`, `trial.hpp` | A game that can be stopped for a film, and what tests may ask for |
| `plugin.cpp` | Using the table and leaving it, saved scores, the menu page |

Needs xNVSE, JIP LN NVSE and JohnnyGuitar NVSE. The menu page needs The Mod Configuration Menu.

## What has been seen in the game

Seen on December 27 and 28, always by test scripts, never by a person at the controls:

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
