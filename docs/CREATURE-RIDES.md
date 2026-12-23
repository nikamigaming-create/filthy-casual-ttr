# Creature rides — local test build

These optional modes belong to the Vehicles addon. They use the player's owned
Fallout creature meshes and animations; no game assets are included.

The Vehicles build for TTWVR 1.3h4 and 1.3.1 enables creature rides with the Driving
feature. Optional settings go in `NVSE/Plugins/FilthyCasualVehicles.ini`.
Restart after changing them.

```ini
[Bighorner]
ChallengeSeconds=5

[Deathclaw]
ChallengeSeconds=60

[ShoulderRide]
BongoVolume=65
BongoHaptics=100
```

The **Bighorner** value applies to bareback Bighorners. **Deathclaw**
covers the three sneak mounts below. A value of **0** unlocks steering
after a valid mount. It keeps all approach and hostility checks. An
invalid setting falls back to the listed default.

[Illustrated field guide](../outputs/FC-Riding-Guide.pdf) and
[Headset checklist](../outputs/Filthy-Casuals-1.3-Checklist.html#core-plus)

## Getting aboard

Put away your weapon, reach to the mount with both hands and squeeze
both grips together. Once seated, release and grip again at the animal
or beside the collar. Keep at least one hand attached when **HOLD ON**
appears. During each buck, losing both contacts for more than 0.65 seconds
throws you off. A controller squeezed in midair does not count. If a
message interrupts you, keep holding your grip and dismiss it with A.

| Mount | Default time to steering | Approach |
| --- | --- | --- |
| Recruited mutant companion | Immediate | Reach to either side of the back |
| [Giddyup Buttercup](BUTTERCUP.md) | Immediate | Wait until full size and grip both sides |
| Brahmin, including pack Brahmin | 1.5 seconds | Grip the flank |
| Bighorner | 5 seconds, immediate with tack | Grip the flank |
| Nightstalker | 5 seconds | Grip the body |
| Yao Guai and Giant Radscorpion | 6 seconds | Grip the body |
| Deathclaw and Super Mutant Behemoth | 60 seconds | Sneak up unseen from behind, out of combat |
| Eligible hostile super mutant or Nightkin | 60 seconds | Same unseen rear approach |

**Left stick** moves forward or back. **Right stick** turns. Center
both sticks to stop. Look around and use a weapon independently.
**B** returns you to the ground and clears the ride. Every new bareback
attempt starts its own challenge. Previously hostile creatures can attack
again after release.

## Recruited companions

Fawkes, Lily Bowen and Dog/God use the supported shoulder rigs. They
must be active teammates. Marcus needs a mod that makes him a teammate.
A friendly NPC standing nearby is insufficient. The ride does not
recruit or dismiss anyone, and the **Bring companions** car setting is
independent. Only Fawkes has completed the mounted firefight fixture.

* **Talk** by stopping near a vendor. Keep the left hand away from
  the collar. Reach toward the vendor with your right hand, check the
  name and press **A**. Use the stick and **A** to choose a
  reply. Choose Goodbye and continue riding.
* **Fight** by steering toward a clear shot. You still aim your own
  weapon and fire with its trigger. An unrestrained companion can pick
  and attack targets using the game's combat AI. Steering stays with the
  rider. Give a melee fighter room and bring them within reach. A quest
  restraint stays in effect. Damage, ammo and the decision to engage
  still belong to the game.

## One wild ride

A generic, hostile, nonessential, nonpersistent and unscripted mutant
can carry you for one ride. Start behind it in sneak mode, undetected
and outside combat. When the challenge finishes, a neck injector engages.
The mutant temporarily fights on your side while you steer. On dismount
the injector pops free with a short visual burst. It deals no damage.
The surviving mutant turns on you. Have an escape route.

Dropping during a buck cancels the attempt before any injector engages.
Teammates skip the injector entirely. Deathclaws and behemoths keep
their own hostile dismount behavior. There is no permanent taming.

## Playing the bongos

Ride Fawkes as a teammate with the weapon put away. Release one or both
grips, keep the triggers released and tap the top of his head with a free
palm. The left hand plays a low drum and the right a higher one. Lift your
hand about a hand's breadth between notes. A faster stroke plays louder
and sends a stronger 35 ms pulse to that controller. Resting on his head
and the movement of his stride cannot play a rhythm on their own.
You can steer with the sticks throughout. Watch the [third-person
ride](../outputs/FC-Fawkes-Bongos.mp4) or the [view from his
shoulders](../outputs/FC-Fawkes-Bongos-VR.mp4). The rider's view starts
with three taps on the left, then three on the right. The other hand
holds the collar before both hands join in.

`BongoVolume` and `BongoHaptics` each accept 0 to 100. Zero mutes that
channel. Set both to zero to turn the feature off. The addon synthesizes
both drums in the game process through XAudio2. Haptics can still work
if audio is unavailable. No attack, inventory action or damage is issued.
This interaction is for recruited companions on the two mutant shoulder
rigs in 1.3h4 and 1.3.1. The private spectator camera is for filming only.

## Frame and state ownership

The rider's camera, body and UI share the existing mounted publication pipeline.
The camera uses a level locomotion frame, without inheriting spine animation.
On the Capital mutant rig, the visible pelvis follows a point behind the
base of the neck. The legs bend around the collar and each boot follows
its ankle. A forward change of stance keeps the eyes clear when he runs.
The game still owns head tracking and the actual player position.
On 1.3h4 and 1.3.1 each pose borrows the attached-camera flag only when the
native game has left it clear. The next native pose or dismount returns
the flag so the normal standing-height adjustment works immediately.
Deathclaw hand contacts follow the current animated shoulder frame. The native
arm solver retains responsibility for the player's arms.

The addon borrows a restraint only when the carrier was unrestrained.
The shoulder rider uses the input layer for travel. Native interaction
stays available. In combat the addon lifts its own restraint, limits the
AI travel actions and leaves attacks available. Dismount clears these
temporary actions without removing a different mod's replacement policy.
The addon records the original movement/restraint ownership in one namespaced
JIP auxiliary array, `_FC_CreatureRide`, on the player. Ordinary dismount removes
the record. Loading a save made during a ride restores those owned states,
detaches the player safely and resets the challenge. It does not restore items,
change inventory, or rewrite save files. Dismount before uninstalling the addon.

## Verification

Use a fresh private session for each check. The first six suites below use
gameplay telemetry without recording. Both restart cases use a
disposable save and a second game process.

```powershell
.\tests\run-race-regression.ps1 -Suite buttercup
.\tests\run-race-regression.ps1 -Suite pocket-restart
.\tests\run-race-regression.ps1 -Suite vendor
.\tests\run-race-regression.ps1 -Suite companions
.\tests\run-race-regression.ps1 -Suite ride-restart
.\tests\run-race-regression.ps1 -Suite mutant
.\tests\run-race-regression.ps1 -Suite fawkes-vr
.\tests\run-race-regression.ps1 -Suite fawkes-third
.\tests\run-race-regression.ps1 -Suite fawkes-bongos
.\tests\run-race-regression.ps1 -Suite fawkes-bongos-vr
.\tests\run-race-regression.ps1 -Suite fawkes-bongos-controls
```

The controls suite checks simultaneous strikes, a held touch, deliberate
misses, and both hands during the transition from walking to sprinting.
It makes no recording. Each film suite replaces its MP4 in `outputs/` after checking
the final eye, carrier, pose trace, grip retention, movement and dismount.
Each run repeats the starting head pose on foot and checks the rendered
head height against the player root five times after pressing B.
The first-person takes use the full composed right eye. The third-person
takes use a separate XR camera. All include the game's audio. Each
bongo run checks each note against the audio, palm position and
controller pulse on that side, then verifies both actors' health.

The earlier rhythm and shoulder shots use the original MQ08FawkesRef with the teammate flag set
in the private fixture. AI detection and combat are paused for the take.
The fixture restrains Fawkes and unequips his hammer. The rider is the
stock adult human. The separate vendor fixture releases the temporary
restraint before gripping, leaves combat AI enabled and checks shots
by both actors, dialogue, steering, percussion and friendly dismount.
The wild fixture checks actual hostility and the release effects on
a staged generic enemy. The companions case moves the original Lily and
Dog/God references into the private scene with teammate status enabled,
then checks boarding, movement and friendly release for each. It does
not test recruitment quests or separate Dog/God personality branches.
Physical headset comfort and controller feel remain separate checks.

Prior native simulator checks cover front/standing/detected refusal, hidden
rear mounting, body contact, the previous 60/120-second timers, earned steering,
dismount, native hostile reaction and loading a mid-ride save. Final capture and
physical-headset acceptance are tracked in `STATUS.md`; simulator checks alone
do not certify comfort or controller haptics.

Focused C++ checks cover the 5/60-second defaults, custom durations, zero
unlock, invalid configuration fallback, pause and missed-hold ejection.
