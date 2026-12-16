from pathlib import Path
r=Path(r'D:\code\ttwvr-seated-controls');p=r/'pool-vr/plugin.cpp';s=p.read_text();s=s.replace('// center, not around the visual tip. Allow only 1mm beyond surface contact.','// center, not around the visual tip. Equipped native weapons stop at\n  // a small avoidance skin: the measured sweep stopped 3.4mm outside the\n  // visual envelope. Accept up to 5mm for that path; held props keep 1mm.');s=s.replace(')/70.f+.001f;',')/70.f+(nativeCue?.005f:.001f);');p.write_text(s)
p=r/'tests/pool-cue.cpp';s=p.read_text();pos=s.index(' puts("PASS cue:');s=s[:pos]+''' // Regression: a native equipped cue stops short at its avoidance skin.
 const float equippedContact=(2.66666675f+.51f)/70.f+.005f;
 s.reset();s.update({-.12f,0,0},axis,ball,.016f,true,equippedContact);
 s.update({-.08f,0,0},axis,ball,.016f,true,equippedContact);
 assert(s.update({-.0488f,0,0},axis,ball,.016f,true,equippedContact)>0);
 assert(s.update({-.0487f,0,0},axis,ball,.016f,true,equippedContact)==0);
 s.reset();s.update({-.12f,.055f,0},axis,ball,.016f,true,equippedContact);
 s.update({-.08f,.055f,0},axis,ball,.016f,true,equippedContact);
 assert(s.update({-.0488f,.055f,0},axis,ball,.016f,true,equippedContact)==0);
'''+s[pos:];p.write_text(s)
