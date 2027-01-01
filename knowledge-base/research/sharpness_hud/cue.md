# A timer can be armed without inserting a sound

Start at SHF003, battle HUD `+0x284`. Only camera tags zero and two enter this part of the tested path. The five-window clear route WSF002 independently clears the float.

1. A selected class-four action or two zero work counts at `+0x514` and `+0x516` reset the float to 20 and clear the following byte. With a nonzero count the action predicate matters.
2. A positive value normally returns to 20 if the ranged group or mask 4 at work `+0xE8` fails. If both pass, subtract the tick at clock `+0x5C` and clamp the remaining time to zero.
3. A clear byte at HUD `+0x288` admits a cue request during this step. The byte becomes one even when the actor lacks a link. A new reset can clear it on the very next update. Counting this byte alone overstates successful requests.

SHF008 accepts actions 1, 2, 3, 42, 43, 45 and 46 for kinds 4, 5, 6 and 15. Kind nine instead accepts 21, 22, 30, 40, 41 and 51. The later mask check SHF007 still requires the ranged group, so a matching action alone is insufficient. The two checks use different data.

The replay enters the [actor sound request](../actor_audio/events.md) with selector five and key 21. A valid `+0xE08` link and a free synthetic row give an insertion and a retain request. With the link cleared the counter and latch follow the same sequence, but the row stays empty. Playback is outside this measurement.

An optional track uses 20 minus the remaining time. If the node is active, the routine asks for a seek. Otherwise it requests a program binding with mode two and marks the node. Both paths request a zero step. The animation endpoints are observed here. The [seven tier clocks](tiers.md) separately execute the actual seek and stepping code.
