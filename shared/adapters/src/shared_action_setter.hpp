#pragma once
#include "replay_frame.hpp"

namespace SharedAdapter {
using BeforeActionReplace = void (*)(const ReplayFrame&);
bool AttachActionSetter();
using ItemActionObserver = void (*)(ReplayFrame&);
void SetItemActionObserver(ItemActionObserver observer);
// Publish before the gathering group becomes active; null removes the observer.
void SetGatheringActionObserver(BeforeActionReplace observer);
}

namespace ChargeBladeGp {
void OnActionSetter(SharedAdapter::ReplayFrame& frame);
}
