# Dead Ringers (working title)

*Two rigs enter. Nobody leaves.* A Filthy Casuals mode for TTWVR.
**Work in progress. Nothing here has been released or tried in a headset.**

You walk up to a suit of power armour in a cage that is bolted to the edge of a pit,
and climb in. You cannot leave the spot. Down on the sand are two fighters with FEV
tanks on their backs. A coiled cord runs from your cage to one of them, and your arms
move that one. The other pilot has the other one.

## Playing it

| You do | What happens |
|---|---|
| Pull the lever on the back of the rig | You climb in and wear the armour |
| Punch the blue pad, left | Your fighter is swapped for the next one |
| Punch the red pad, right | Their fighter is swapped |
| Bang your fists together | The bell rings |
| Throw a punch | Your fighter throws it, always with a closed fist. The hands you see close when you close yours |
| Hold your forearms up | They block. Block too much in a row and your arms drop for a second and stop nothing, whoever you are and however small the other one is |
| Nothing | Fighters turn to face each other by themselves |
| Lean in, back or to a side | Your fighter leans, and past a few centimetres steps. Mostly side to side: each has their own end of the pit and cannot cross over, so the cords never tangle |
| Duck | Your fighter bends the knees |

Your side is blue and theirs is red: the suits, the cages, the pads, the gloves, the
shoulder pads and the packs. Arms stay on, always. The fight ends when a head goes or a body gives out. A
really hard straight takes the head clean off. Anything else sends it up on a stretched
neck first, and then it goes.

## How it works

`dead-ringers/fight.hpp` has the rules with no game in it: distance, footwork, hits,
recoil and the other pilot. `tests/dead-ringers.cpp` plays 300 bouts with it.
`puppet.hpp` puts a fighter's stance on a living person's skeleton, after the game has
written its own animation for the frame. `plugin.cpp` runs the bout and turns hits into
the game's own dismemberment, blood, bodies and sound. `arena.py` makes the pit, the
rigs, the gates and `FCDeadRingers.esp`. Build with `dead-ringers/build.cmd` and
`python -B dead-ringers/arena.py`.

`bodies.hpp` is the roster: 40 creatures and robots and 20 people, and for each kind of
body which bones are its arms, legs, back and head. Whoever has no arms gets boxing
gloves on springs. Everybody is brought to about the same size. `cord.hpp` is the coiled
cord: it stretches, sags, passes every punch along as a bulge, and drops back to the cage
when its fighter goes down. `tests/ringers-bodies.cpp` (run by `tests/ringers_bodies.py`)
poses every body on its real skeleton and plays them against each other.

Fighters are borrowed from the player's own game by number, adults only. No game model,
texture or sound is included.

These stay out, because there is nothing to hang a fight on or nobody solid to hit:
ceiling and sentry turrets, the Chimera tank, the spider drone, the failed FEV subject,
Mr. House and his computer, ravens, the Think Tank, the Brain Tank, the giant ant queen,
Festus, holograms and ghosts, the Guardian and Support Drones, and the Eye Intercom.

It uses the shared pose hook (`native_pose_dispatch.hpp`), which now has room for
eight add-ons. All Filthy Casuals add-ons in one release have to be built from the same
version of that file.

## Not there yet

- A way in from the world. For now the pit is only reachable by console.
- The four gates do not open. They are there to send things in while a fight is on:
  creatures, robots, more people.
- The crowd of twelve is there and can be heard, but has not been seen cheering.
- A way to climb out by hand. Tests leave by command.
- A second player. New Vegas has no multiplayer of its own, and no way to do it has
  been tried.
