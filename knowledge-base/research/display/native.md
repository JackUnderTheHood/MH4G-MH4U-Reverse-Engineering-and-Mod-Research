# Native display, map and target ownership

The first experiment used the JPN 1.2 image and retained the 400 × 240 upper canvas and 320 × 240 lower canvas. It relocated the ordinary assigned map through the game's established path for an unassigned panel. This is important because map position, map information, child markers and touch input belong to different native systems. A moving marker and an appropriate route after returning to the area are stronger acceptance criteria than a submitted map background alone.

## Layout objects

The JPN class descriptors identify the layout manager at DTI 0x010C8088 and the MH-specialized manager at 0x0109433C. Resource relocation at 0x00AD6050 uses the layout payload and supplies texture services. The register routine at 0x00BF52D8 chooses the view and allocates groups via 0x00AECB0C. The group lookup at 0x00BF544C and descendants resolve named group keys. Transform nodes and text nodes have separate finders at 0x00ACE944 and 0x00ACEB94. A wrong key was rejected by each tested finder for both supplied language archives.

The layout object is constructed at 0x00BF6D08. Its byte fields +0x249 and +0x24A begin at 0 and 7. The camera pass builds a tag equivalent to twice the view plus the display bit. During list traversal at 0x00AED590, the current context word at +0x1BC supplies view bits. A layout group's +0x44 contains view bits and a visibility condition. Its +0x48 links to the following group. Filtering on the display bit alone is insufficient. Native setup at 0x00AED6D4, submission at 0x00ACFB84 and teardown at 0x00AC9904 delimit the controlled list experiment.

A missing resource or exhausted group pool can reach initialization with an invalid object. A robust extension checks resource, capacity, font, initialization and owner before moving it. The earlier fixture exhausted an allocator and stopped before calling native initialization on null. That is evidence for a refusal condition, with no new allocator behavior inferred. (HS001, HS004)

## Map dispatch and panel policy

| JPN location | Role |
| --- | --- |
| 0x00B7F9B0 | Map update dispatch |
| 0x00B848E4 | Update bucket selection |
| 0x00B8105C | Panel placement |
| 0x00B6ED14 | Panel assignment query |
| 0x00DD01D4 | Eight-byte map descriptors |
| 0x00EB27C4 | Eighteen three-byte panel descriptions |
| 0x010635B4 | Panel state, six halfword slots beginning at +0x7A |
| 0x010655CC | Map marker binding |

The ordinary map is panel 6 in bucket 5. HUD bytes +0x2A8, +0x2A9 and +0x2AB distinguish absent, hidden, ordinary assignment and special handling. At 0x00B810AC, the narrowly admitted ordinary-map case takes the same native placement as an unassigned map. The callback only alters the comparison result for that case. It does not store a new panel setting. A controlled m01 case changed the root translations from (30, −20) in view 7 to (−272, −16) in view 0. Removing the panel from the fixture produced the same positions as the redirected route. These are root translations in the test coordinate system.

Across the tested 24 layout cases, turning the module off restored view and panel bytes. The map hides according to native conditions. In one shared layout, a child can re-enable a group in both the candidate and unassigned control. This discourages any forced visibility fix. Marker binding at 0x0058F628 and traversal at 0x00B7F270 retain their separate native routes. An isolated synthetic moving monster underwent 99 state checks per locale and linkage, 792 total. Actor availability, discovery, area and flag conditions were varied. This does not measure every species or real player motion. (HS001, HS004)

## Target selection and touch

The target panel is ui601, with native identity 0x0D. JPN input sampling at 0x0059E784 accepts the extension raw trigger with the appropriate pad flags. The native logical mapper at 0x0067E264 and edge producer at 0x0067DF6C distinguish a rise from a held key. Stock Type 4 maps raw ZR to the target request. The target handler at 0x00B7E5D8 queries panel availability, emits a pulse at HUD +0x27E, and reaches 0x00B76E50. Eligibility and selection use HUD +0x274/+0x275 and the camera manager's +0xED5. The end path clears the pulse at 0x00B88130. The isolated cycles for zero, one and two actors give no selection, 1 → none and 1 → 2 → none. Removing the panel clears the fixture's selection. A held input across absence does not count as a fresh rise.

The [history header](../field_checks/touch.md) starts at pad +0xBC. The first of 32 six-byte samples is four bytes later at +0xC0. The index word follows at +0x180. Coordinates at +0x3E0 and state words around +0x3E8 feed the one-target and two-target entry points at 0x00D70A88 and 0x00D714FC. The native transform at 0x00ADCC80 converts a screen point to (160−x,120−y) below or (200−x,120−y) above. The native boundary check is at 0x00CE625C.

The two unshifted hit rectangles share the exact x=80 edge. The first slot wins on that edge and the second wins at x=81. A release coordinate outside the rectangle can commit the prior held coordinate, whereas an outside held sample cancels it. Merely clearing the current pad record can preserve or even complete a pending native gesture. The constructed case of temporary panel absence and return produced delayed selection even under the stock control. The fixture does not model real scene teardown. It establishes why a new input owner needs explicit gesture retirement and release fencing. (HS001, HS004)

## Comparison outside JPN

The historical MHXX ARM comparison identified a compatible view/list filter structure in its separate native path. Its quest map factory has two map objects at offsets +0x58 and +0x5C, while the enemy panel factory has objects at +0x4C and +0x50. Allocation and binding services were supplied artificially. Resource-name matches alone cannot establish which object selects a texture. The comparison informs role discovery; offsets used in MH4G remain tied to the MH4G build. (HS001)
