#include "../holster_hover.hpp"
#include <cassert>
#include <initializer_list>

int main() {
    for (unsigned hz : {30u, 60u, 72u, 90u, 120u, 144u}) {
        HolsterHover hover;
        unsigned queries = 0;
        for (unsigned frame = 0; frame < 10 * hz; ++frame) {
            auto now = 1000ull * frame / hz;
            queries += hover.enter(2, now);
            assert(hover.expired(now) == (now >= 1800));
        }
        assert(queries == 1);
        assert(hover.enter(1, 10000));
        assert(!hover.expired(11799) && hover.expired(11800));
        hover = {};
        assert(hover.enter(1, 11801));
    }
}
