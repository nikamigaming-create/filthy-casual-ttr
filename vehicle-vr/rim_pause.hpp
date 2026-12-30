#pragma once

// MessageMenu may be raised by a discovered map marker while driving.
// A wheel or creature grip can survive the notice if already held.
// A fresh squeeze or accelerator input during the message belongs to the UI.
namespace rim_pause {
constexpr bool carried(bool message, bool onWheel, bool occupied, bool valid,
                       float previous, float current) {
    return message && onWheel && !occupied && valid &&
           previous >= .35f && current >= .35f;
}
constexpr bool attached(bool message, bool wasGrabbed, bool nearRim,
                        float separation, float scale) {
    return message && wasGrabbed && nearRim && scale > 0 &&
           separation <= 12.f * scale;
}
}
