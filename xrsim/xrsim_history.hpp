#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

// External synchronization is the snapshot lock. The session generation and
// predicted display time identify the XR transaction, even when WaitFrame
// for N+1 completes before submission of N. Never choose a nearby timestamp.
namespace xrsim {
enum class Lookup { Exact, Unknown, Retired, WrongSession };

template<typename Frame, std::size_t Capacity>
class DisplayHistory {
    static_assert(Capacity > 1);
    struct Entry {
        uint64_t epoch{};
        Frame frame{};
    };
    std::array<Entry, Capacity> entries_{};
    uint64_t epoch_ = 0;
    std::size_t next_ = 0;
    std::size_t count_ = 0;
public:
    bool publish(uint64_t epoch, const Frame& frame) noexcept {
        if (!epoch || epoch < epoch_ || !frame.index || frame.displayTime <= 0) return false;
        if (epoch != epoch_) {
            epoch_ = epoch;
            count_ = next_ = 0;
        }
        if (count_) {
            const auto& last=entries_[(next_+Capacity-1)%Capacity].frame;
            if (last.displayTime >= frame.displayTime || last.index >= frame.index) return false;
        }
        entries_[next_] = Entry{epoch,frame};
        next_=(next_+1)%Capacity;
        if (count_<Capacity) ++count_;
        return true;
    }

    Lookup find(uint64_t epoch, int64_t displayTime, Frame& out) const noexcept {
        if (!epoch || epoch!=epoch_) return Lookup::WrongSession;
        if (displayTime <= 0) return Lookup::Unknown;
        for (std::size_t i=0;i<count_;++i) {
            const auto& entry=entries_[(next_+Capacity-1-i)%Capacity];
            if (entry.epoch!=epoch) return Lookup::WrongSession;
            if (entry.frame.displayTime==displayTime) {
                out=entry.frame;
                return Lookup::Exact;
            }
            if (entry.frame.displayTime<displayTime) return Lookup::Unknown;
        }
        return count_==Capacity ? Lookup::Retired : Lookup::Unknown;
    }
};
} // namespace xrsim
