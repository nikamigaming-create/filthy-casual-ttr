# Factions at the fort

Open **Filthy → Build → Who’s Who** on the Pip-Boy or Wrist-Boy with Workshop enabled. Choose **Mojave groups**, **Capital Wasteland groups** or **All factions**. Choose an alphabetical range to reach a faction. Each screen has at most five choices. Back returns to the previous range.

**Representative** names the actor used for the new guard’s appearance and gear. A group with no identifiable actor uses a local wastelander volunteer and says so on its page. The directory includes hidden and internal factions. The original NPCs stay in their quests. **Compare factions** shows two rows because the game can give each direction a different relationship.

**Recruit to fort** stations one representative of the selected faction at the established Wasteland Forts settlement. Each hire uses ten fort food and one open guard slot. You can recruit multiple guards from the same faction. Each additional guard costs another ten food and uses another slot.

The **Rival factions** setting is on the Workshop home page. **Separate enemies** is the default. It checks for enemies in either direction among company recruits, housed Forts settlers, and deployed Atomic Shop guards. Neutral, friendly and allied groups are eligible. **Allow rivals** admits enemies too. Both settings preserve the game's combat relationships. The setting applies to new hires and is saved with the fort. Switching it leaves the current roster in place.

## Local build

Use the MO2 profile that will load the addon. Enable Wasteland Forts, its TTW addon and their masters. Run **settlement-vr/build-company.ps1** with the profile, mods and game Data directories. Install the resulting local ZIP in MO2 and enable **Filthy Casual Faction Company.esp** and the Workshop feature. Restart after changing the Workshop feature. The importer uses the assets and plugins installed on that computer. Keep its **import/faction-ids.json** when rebuilding for an existing save.

The optional plugin contains new guards and form lists. The native Forts scripts implement recruitment. The existing settlement and device DLLs expose the pages and route selection to the scripts. The importer adds no global faction overrides.

## Tested on TTR 1.1.7

The installed TTW profile produced 930 faction entries. Of these, 806 have a source member and 124 use the labelled volunteer. The shortlists contain 14 Mojave groups and 12 Capital Wasteland groups. A different load order can produce different counts.

The in-game test recruited an NCR trooper and a Kings gang member while their factions were neutral. With both stationed, the default policy refused a Legion recruit and left fort food untouched. Enabling **Allow rivals** admitted the Legion recruit. The three hires cost 30 food in total. Saving, changing the policy and reloading restored the saved policy and the same guard reference. Both the game save and the NVSE co-save were checked on disk.

The simulator navigated from the Workshop to the Kings on both native displays. The current captures are [Wrist-Boy](../evidence/company-kings-wrist_right.png) and [full-size Pip-Boy](../evidence/company-kings-pipboy_right.png).

At the saved Goodsprings outpost, the NCR and Kings guards stood 39 game units apart. Both stayed out of combat with unchanged health across five samples. On a disposable load, admitting a Legion guard made the NCR and Legion guards target each other. Both took damage. The test issued no attack order. The playable outpost save contains the NCR and Kings guards.
