# What the playback inputs establish

`J12-18870` receives a mode byte and uses the incoming floating values for position and rate. The tests compare a range starting at four with a full range from zero to twenty, use both signs of rate, and include a reversed input as a control.

The full range is selected by mode two in the direct tests. The tested program with start minus one also falls back to the full extent. With a valid explicit interval, modes zero and one use that pair. A negative rate sets a separate direction bit. `J12-18875` toggles the hold bit at byte 46.

`J12-18873` clears per-target progress and merges parked links back into the active list. `J12-18874` clears both lists and resolves a new program on the retained resource. A valid new address can coexist with zero target links until another call repopulates them.

Keep three measurements separate. The source key positions are numbers stored as floats. The clock input is supplied by the caller. The service's resulting state can later affect rendering. These tests establish no display cadence, framerate or time unit in seconds.
