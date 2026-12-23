#pragma once

// Runtime image-relative addresses for the two field builds. Keep lookup
// entirely local to each plugin and set it only after the full host digest,
// machine type, call destinations and relocated operands pass their checks.
// See adapter-evidence.txt for the x86 contracts.
namespace ttr_field {
struct Layout {
 unsigned manager;
 unsigned settings;
 unsigned settingsData;
 unsigned worldPoint;
 unsigned trackingPoint;
 unsigned worldRotation;
 unsigned trackingRotation;
 unsigned grip;
 unsigned rawGrip;
 unsigned cookie;
 unsigned frame;
 unsigned frameFlags;
 unsigned finalSite;
 unsigned finalize;
 unsigned bodySite;
 unsigned body;
 unsigned unpin;
 unsigned motion;
 unsigned handRay;
 unsigned raycast;
 unsigned pull;
 unsigned candidate;
 unsigned drawHand;
 unsigned drawWeapon;
 unsigned grab;
 unsigned release;
 unsigned swapHands;
 unsigned cancelPull;
 unsigned stim;
 unsigned cancelStim;
 unsigned drawSource;
 unsigned drawTimer;
 unsigned drawIndex;
 unsigned activeIndex;
 unsigned drawStarted;
 unsigned drawDistance;
 unsigned drawTarget;
 unsigned secondHeld;
 unsigned secondHand;
 unsigned secondRef;
 unsigned secondNode;
 unsigned firstHeld;
 unsigned firstHand;
 unsigned firstRef;
 unsigned firstNode;
 unsigned stimHand;
 unsigned offHand;
 unsigned hasBody;
 unsigned hasRoot;
 unsigned heldPosition;
 unsigned heldRotation;
 unsigned rootPosition;
 unsigned rootRotation;
 unsigned currentMenu;
 unsigned place;
 unsigned hudTarget;
 unsigned dialoguePosition;
 unsigned dialoguePlace;
 unsigned dialogueSpeaker;
 unsigned origin, attached, yaw, manualReload;
};
inline constexpr Layout v120{
 0x17102, // manager
 0xac870, // settings
 0x13de3b0, // settingsData
 0x8a5970, // worldPoint
 0x8a7de0, // trackingPoint
 0x8a5c30, // worldRotation
 0x8a7ad0, // trackingRotation
 0x89ff40, // grip
 0x8a0240, // rawGrip
 0x13d4e80, // cookie
 0x4b1640, // frame
 0x4b1c0e, // frameFlags
 0x4b3125, // finalSite
 0x4b77a0, // finalize
 0x4b3f91, // bodySite
 0x764d0, // body
 0x4a74f0, // unpin
 0x2822f0, // motion
 0x1f1040, // handRay
 0x21f660, // raycast
 0x1328060, // pull
 0x182d5b8, // candidate
 0x25b3d0, // drawHand
 0x24cfe0, // drawWeapon
 0x204330, // grab
 0x65bf20, // release
 0x1fc3e0, // swapHands
 0x474a00, // cancelPull
 0x495930, // stim
 0x4955c0, // cancelStim
 0x1918798, // drawSource
 0x19187a0, // drawTimer
 0x132affc, // drawIndex
 0x132b140, // activeIndex
 0x1918762, // drawStarted
 0x19187b0, // drawDistance
 0x19187c0, // drawTarget
 0x182cadc, // secondHeld
 0x182cae0, // secondHand
 0x182cae4, // secondRef
 0x182cae8, // secondNode
 0x182ca0d, // firstHeld
 0x1328050, // firstHand
 0x182d7e8, // firstRef
 0x182d7ec, // firstNode
 0x1333784, // stimHand
 0x1914e1e, // offHand
 0x182ca0f, // hasBody
 0x182d866, // hasRoot
 0x182d86c, // heldPosition
 0x182d570, // heldRotation
 0x182d88c, // rootPosition
 0x182c9c4, // rootRotation
 0x1004b, // currentMenu
 0x89c3c0, // place
 0x1f7790, // hudTarget
 0x89f7c4, // dialoguePosition
 0x89f892, // dialoguePlace
 0x8a6b66, // dialogueSpeaker
 0xd04,0xd45,0xd60,0x4d0
};
inline constexpr Layout v130{
 0x5ee830, // manager
 0x45860, // settings
 0x1318148, // settingsData
 0x5f8860, // worldPoint
 0x5fa370, // trackingPoint
 0x5f8ae0, // worldRotation
 0x5fa100, // trackingRotation
 0x5f3870, // grip
 0x5f3b50, // rawGrip
 0x1311300, // cookie
 0x30f310, // frame
 0x30f907, // frameFlags
 0x311054, // finalSite
 0x3146f0, // finalize
 0x311f96, // bodySite
 0x1b6c0, // body
 0x307e00, // unpin
 0x1a46e0, // motion
 0x129a30, // handRay
 0x126000, // raycast
 0xfde1a0, // pull
 0x1668598, // candidate
 0x180020, // drawHand
 0x172cb0, // drawWeapon
 0x139ec0, // grab
 0x12ff80, // release
 0x1337b0, // swapHands
 0x1244b0, // cancelPull
 0x2fcba0, // stim
 0x2fc8e0, // cancelStim
 0x1741fe8, // drawSource
 0x1741ff0, // drawTimer
 0xfe0e1c, // drawIndex
 0xfe0f60, // activeIndex
 0x1741fb2, // drawStarted
 0x1742000, // drawDistance
 0x1742010, // drawTarget
 0x1667abc, // secondHeld
 0x1667ac0, // secondHand
 0x1667ac4, // secondRef
 0x1667ac8, // secondNode
 0x16679ee, // firstHeld
 0xfde190, // firstHand
 0x16687c8, // firstRef
 0x16687cc, // firstNode
 0xfe84c8, // stimHand
 0x173d286, // offHand
 0x1668846, // hasBody
 0x1668847, // hasRoot
 0x166884c, // heldPosition
 0x1668550, // heldRotation
 0x166886c, // rootPosition
 0x16679a4, // rootRotation
 0x1b2770, // currentMenu
 0x5f0470, // place
 0x12f930, // hudTarget
 0x5f3354, // dialoguePosition
 0x5f3422, // dialoguePlace
 0x5f979d, // dialogueSpeaker
 0xe0c,0xe4d,0xe68,0x4d8
};
inline constexpr Layout v130h4{
 0x5f4780, // manager
 0x45880, // settings
 0x131dc08, // settingsData
 0x5fe940, // worldPoint
 0x600450, // trackingPoint
 0x5febc0, // worldRotation
 0x6001e0, // trackingRotation
 0x5f9800, // grip
 0x5f9ae0, // rawGrip
 0x1316dc0, // cookie
 0x311220, // frame
 0x311817, // frameFlags
 0x312f64, // finalSite
 0x316600, // finalize
 0x313ea6, // bodySite
 0x1b6f0, // body
 0x309cc0, // unpin
 0x1a61b0, // motion
 0x129a30, // handRay
 0x126000, // raycast
 0xfe41a0, // pull
 0x166e058, // candidate
 0x181ad0, // drawHand
 0x1747b0, // drawWeapon
 0x139ec0, // grab
 0x12ff80, // release
 0x1337b0, // swapHands
 0x1244b0, // cancelPull
 0x2fea80, // stim
 0x2fe7c0, // cancelStim
 0x1747aa8, // drawSource
 0x1747ab0, // drawTimer
 0xfe6e1c, // drawIndex
 0xfe6f60, // activeIndex
 0x1747a72, // drawStarted
 0x1747ac0, // drawDistance
 0x1747ad0, // drawTarget
 0x166d57c, // secondHeld
 0x166d580, // secondHand
 0x166d584, // secondRef
 0x166d588, // secondNode
 0x166d4ae, // firstHeld
 0xfe4190, // firstHand
 0x166e288, // firstRef
 0x166e28c, // firstNode
 0xfee4d0, // stimHand
 0x1742d46, // offHand
 0x166e306, // hasBody
 0x166e307, // hasRoot
 0x166e30c, // heldPosition
 0x166e010, // heldRotation
 0x166e32c, // rootPosition
 0x166d464, // rootRotation
 0x1b4270, // currentMenu
 0x5f63c0, // place
 0x12f930, // hudTarget
 0x5f92e4, // dialoguePosition
 0x5f93b2, // dialoguePlace
 0x5ff87d, // dialogueSpeaker
 0xe0c,0xe4d,0xe68,0x4d8
};
inline constexpr Layout v131{
 0x61c3c0, // manager
 0x45ac0, // settings
 0x15e7f48, // settingsData
 0x626580, // worldPoint
 0x628090, // trackingPoint
 0x626800, // worldRotation
 0x627e20, // trackingRotation
 0x621440, // grip
 0x621720, // rawGrip
 0x15e0ec0, // cookie
 0x3135e0, // frame
 0x313bd7, // frameFlags
 0x315324, // finalSite
 0x3189e0, // finalize
 0x316266, // bodySite
 0x1b930, // body
 0x30c080, // unpin
 0x1a8630, // motion
 0x12af90, // handRay
 0x127560, // raycast
 0x12ae1a0, // pull
 0x19386d8, // candidate
 0x183090, // drawHand
 0x175d20, // drawWeapon
 0x13b420, // grab
 0x1314e0, // release
 0x134d10, // swapHands
 0x125a20, // cancelPull
 0x300e30, // stim
 0x300b70, // cancelStim
 0x1a12128, // drawSource
 0x1a12130, // drawTimer
 0x12b0e1c, // drawIndex
 0x12b0f60, // activeIndex
 0x1a120f2, // drawStarted
 0x1a12140, // drawDistance
 0x1a12150, // drawTarget
 0x1937bfc, // secondHeld
 0x1937c00, // secondHand
 0x1937c04, // secondRef
 0x1937c08, // secondNode
 0x1937b2e, // firstHeld
 0x12ae190, // firstHand
 0x1938908, // firstRef
 0x193890c, // firstNode
 0x12b84d8, // stimHand
 0x1a0d3c6, // offHand
 0x1938986, // hasBody
 0x1938987, // hasRoot
 0x193898c, // heldPosition
 0x1938690, // heldRotation
 0x19389ac, // rootPosition
 0x1937ae4, // rootRotation
 0x1b66c0, // currentMenu
 0x61e000, // place
 0x130e90, // hudTarget
 0x620f24, // dialoguePosition
 0x620ff2, // dialoguePlace
 0x6274bd, // dialogueSpeaker
 0xe0c,0xe4d,0xe68,0x4d8
};
inline const Layout* selected=nullptr;
inline bool v131Selected(){return selected==&v131;}
// Shared h4 behavior. 1.3.1 moved the same routines without changing them.
inline bool h4(){return selected==&v130h4||v131Selected();}
inline bool is130(){return selected==&v130||h4();}
// Only for callers that have already validated and selected the field build.
inline unsigned revision(unsigned h2Address,unsigned h4Address,unsigned v131Address){
 return v131Selected()?v131Address:h4()?h4Address:h2Address;
}
inline const Layout& get(){return *selected;}
}

