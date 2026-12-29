# Private flat cabinet checks

These tests attach to a disposable New Vegas game already started by the private
launcher. They never start or end a game. They do not install a mod, open a save,
change desktop input, or record video. The control signals exercise the plugin
through its diagnostic buttons and self player. Physical controls remain untested.

## Build and connect

Build the test plugin with `build.cmd` in this folder. Keep `build/mod` separate
from the pinball mod. The private launcher stages it in its own profile alongside
the pinball mod and, for arcade tests, the Long Haul hall and arcade patch.

The launcher supplies these values in the child process only.

| Setting | Value |
|---|---|
| `FC_PRIVATE_WIRE` | `1` |
| `OPENNV_WIRE` | Absolute path to a fresh `wire` folder beside the launcher's disposable `game` folder |

The launcher creates empty `wire/in` and `wire/out` folders before starting the
game. The plugin checks that the running game directory matches the sibling
`game` folder. The launcher owns the process, test profile and cleanup. Its
setup scripts can use the console and xNVSE functions through this private
directory. Keep the directory private to the test.

## Bottle Row test overlay

The original three-cabinet patch has no fourth repair requirement. For an
isolated gallery check, keep the existing mod as the lower layer. Build a new
overlay from the controls repository with

    tests\pinball-game\build-gallery.cmd <private-master>

Supply a disposable test copy of `FalloutNV.esm`. This writes only under
`pinball/build/bottle-row` and refuses an existing overlay. Keep the result
private because the plugin contains the saloon cell from the supplied master.
Stage `pinball/build/bottle-row/overlay` above the ordinary pinball mod.
The overlay supplies a replacement plugin, DLL and the gallery's own geometry
and paint. The underlying mod supplies common sounds and table materials.

In a clear bay, place one `FCPinball.esp` form `000808` and store its temporary
reference with `player.AuxVarSetRef "*_BottleRowTrial" gallery`. Use
`--cabinet gallery` or `play.bottle_row(wire, log, seconds)`. This route checks
twenty shots and a consistent hit streak, score and payout before leaving.

## Play

Wait for the launcher's main-menu check, enter the target room and let its
messages close. For arcade checks, repair the cabinet first. The test stops if
the repair mark is absent. Pass the process number confirmed by the launcher.

    python -B session.py --wire <folder> --pid <number> --cabinet funhouse --seconds 240
    python -B session.py --wire <folder> --pid <number> --cabinet haul --seconds 240
    python -B box4.py --wire <folder> --pid <number> --seconds 120

For the original table, enter the Prospector Saloon and use `--cabinet saloon`.
This route uses the original placement directly and requires no repair.

If the launcher already has a wire client, it can call `play.round_on(wire, log,
index, seconds)` for indices 0, 1 or 2 in the order above, or `play.saloon(wire,
log, seconds)`. `log` is the private game's `FCPinball.log`.

The test reads only new log lines from this round. Success requires the selected
machine to seat the player, log a score and prize at game over, and report the
player leaving. The time limit bounds play, with short extra waits for seating
and leaving. A diagnostic round cannot establish what the room looks or sounds
like.

Run `python -B test_client.py -v` for synthetic checks without a game.
