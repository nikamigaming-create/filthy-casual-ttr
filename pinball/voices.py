"""What the machines say: New Vegas's own voices, played from the player's own game. Only the names of the files are here.

Name, voice, the file's own beginning, number of the line, number of the answer. The remarks tell what each is for.
"""

VOICES = [
    ('GoodsLook', 'femaleadult01default', 'vfreeformg_greeting', 0x105cc5, 1),
    ('GoodsGang1', 'maleadult01defaultb', 'ves04factr_greeting', 0x15d128, 1),
    ('GoodsGang2', 'maleadult01defaultb', 'ves04factr_greeting', 0x15d129, 1),
    ('GoodsGang3', 'maleadult01defaultb', 'ves04factr_greeting', 0x15d127, 1),
    ('GoodsWin', 'femaleadult01default', 'vfreeformg_greeting', 0x105d0f, 1),
    ('StripWelcome', 'robotvictor', 'vdialogues_greeting', 0x15d82e, 1),
    ('StripBenny', 'maleuniquebenny', 'vdialogueb_vdialoguebennyb', 0x11c8e6, 1),
    ('StripWin', 'maleuniquebenny', 'vdialogueb_vdialoguebennyb', 0x11c8df, 1),
    ('StripLost', 'maleuniquebenny', 'vdialogueb_vdialoguebennyb', 0x11c8df, 4),
    ('HeliosWelcome', 'maleadult03', 'vms03_greeting', 0x175808, 1),
    ('HeliosWin', 'maleuniquearcade', 'vdialoguea_greeting', 0x1676c3, 1),
    ('HeliosOld', 'maleold02', 'vfreeformnellis_greeting', 0x10417c, 1),
    ('PrimmAsk', 'maleadult01defaultb', 'vdialoguen_greeting', 0x156f93, 1),
    ('PrimmRobot1', 'robotprotectron', 'genericrob_normaltocombat', 0x0819f6, 1),
    ('PrimmRobot2', 'robotprotectron', 'genericrobot_attack', 0x0819af, 1),
    ('PrimmWin', 'robotprotectron', 'genericrob_combattonormal', 0x0819e8, 1),
    ('NovacReady', 'maleghoul02', 'vdialoguec_chrishavtellsja', 0x0ce867, 1),
    ('NovacBoone', 'maleuniquecraigboone', 'vnpcfollowers_attack', 0x13ab9e, 1),
    ('NovacWin', 'femaleadult01default', 'vdialoguenovac_greeting', 0x0bb9e0, 1),
    ('DamStart', 'maleadult01defaultb', 'vdialogueg_greeting', 0x17566d, 1),
    ('DamYesMan', 'robotyesman', 'vmqtops_vmqtopsvmqtopsyesm', 0x160735, 4),
    ('DamLanius1', 'maleuniquelanius', 'vfreeformh_startcombatresp', 0x15a0a1, 1),
    ('DamLanius2', 'maleuniquelanius', 'vfreeformhooverdam_murder', 0x15a0a7, 1),
    ('DamLanius3', 'maleuniquelanius', 'vfreeformh_startcombatresp', 0x15a0a0, 1),
    ('DamLost', 'maleuniquelanius', 'vfreeformh_vfreeformhoover', 0x15941f, 1),
    ('DamWin', 'maleadult03', 'vms03_greeting', 0x175809, 1),
    ('Welcome1', 'maleuniquemrnewvegas', 'radionewvegas_radiohello', 0x14dfcb, 1),
    ('Welcome2', 'maleuniquemrnewvegas', 'radionewvegas_rnvnewspost', 0x14f161, 1),
    ('Welcome3', 'robotvictor', 'vfreeformg_greeting', 0x10777d, 1),
    ('Yeehaw', 'robotvictor', 'vfreeformg_losttocombat', 0x126e94, 1),
    ('Jackpot', 'robotvictor', 'vfreeformg_normaltocombat', 0x126e75, 1),
    ('Goner', 'robotvictor', 'vfreeformg_murdernocrime', 0x126e66, 1),
    ('NuclearWinter', 'femaleadult01default', 'vdialoguen_greeting', 0x1754c6, 1),
    ('Roar', 'malechild01', 'vfreeformnellis_greeting', 0x10617d, 1),
    ('VaultLock', 'maleadult01defaultb', 'vdialoguev_greeting', 0x1449a6, 1),
    ('Watch1', 'maleadult05', 'vhdassassi_greeting', 0x15c231, 1),
    ('Watch2', 'femaleadult01default', 'genericadu_playerfireweapo', 0x175136, 1),
    ('Tilt', 'robotvictor', 'vdialogues_greeting', 0x15d837, 1),
    ('Lost1', 'creatureuniquemrhouse', 'vdialoguem_vdialoguemrhous', 0x1599cb, 1),
    ('Lost2', 'robotvictor', 'ves01avict_greeting', 0x15ffe9, 1),
    ('GameOver', 'maleuniquemrnewvegas', 'radionewvegas_rnvnewspost', 0x14dfc4, 1),
    ('Record', 'creatureuniquemrhouse', 'vhdhousebattle_greeting', 0x1554d8, 1),
    ('NiceShot', 'femaleadult01default', 'vcg02_vcg02sunnyshotreacti', 0x10a1ea, 1),
    ('Nuka', 'maleadult01defaultb', 'vdialoguen_attack', 0x1751eb, 1),
    ('Combo', 'robotvictor', 'vdialoguel_vdialoguesecuri', 0x1650f6, 1),
    ('Haul1', 'femaleuniquecass', 'vnpcfollow_followerstactic', 0x15ca58, 1),
    ('Haul2', 'femaleuniquecass', 'vnpcfollow_followerstactic', 0x15ca56, 1),
    ('Haul3', 'femaleuniqueveronica', 'vdialoguev_vdialogueveroni', 0x147789, 2),
    ('OffTheRoad', 'femaleuniquecass', 'vdialoguec_vcasslocationge', 0x15fa64, 1),
    ('Convoy', 'femaleuniquecass', 'vdialoguec_vcasslocationge', 0x15fa69, 1),
    ('Delivered', 'maleuniquemrnewvegas', 'radionewve_rnvnewsstory2', 0x14dfba, 1),
    ('SpecialDelivery', 'creaturesmartsm', 'vdialogues_fireexplosive', 0x15ccf9, 1),
    ('Dangerous', 'maleadult01defaultb', 'vtechatticup_greeting', 0x15734a, 1),
    ('MojaveProblems', 'maleuniquemrnewvegas', 'radionewvegas_rnvnewspost', 0x14f162, 1),
]


def file(voice):
    """Where the game keeps the line, below its Sound folder."""
    _, person, stem, line, answer = voice
    return f'Voice\\FalloutNV.esm\\{person}\\{stem}_{line:08x}_{answer}.ogg'
