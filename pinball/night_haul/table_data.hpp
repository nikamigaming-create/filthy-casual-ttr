// Made by kit.py from night_haul/layout.py. Change the table there.
#pragma once
#include "../layout.hpp"

namespace pinball::night_haul {

enum class Part { None, LeftSling, RightSling, ShooterGate, LoopGate, Bumper1, Bumper2, Bumper3, PumpF, PumpU, PumpE, PumpL, Rider1, Rider2, Rider3, Rider4, Count };

enum class Zone { TopLane1, TopLane2, TopLane3, LeftOutlane, LeftInlane, RightInlane, RightOutlane, LeftLoop, RightLoop, Kickback, ShooterTop, Dock, Diner, Odometer, Count };

enum class Lamp { TopLane1, TopLane2, TopLane3, LeftLoop, RightLoop, Kickback, LeftInlane, RightInlane, RightOutlane, ShootAgain, Bonus2, Bonus3, Bonus4, Bonus5, Bonus6, DoubleScore, ExtraBall, Combo, Fuel, Odometer, Dock, Overpass, Diner, PumpF, PumpU, PumpE, PumpL, Rider1, Rider2, Rider3, Rider4, Flagstaff, Amarillo, StLouis, Pittsburgh, Capital, Gauge1, Gauge2, Gauge3, Gauge4, Gauge5, LongHaul, Count };

enum class Picture { None, Title, Tilt, Fuel, Delivered, Convoy, Diner, Overpass, LongHaul, Count };

constexpr data::Line Lines[] = {
    {{0.00500f, 0.00000f}, {0.00500f, 1.17000f}, data::Stuff::Wood, int(Part::None), false},  // left wall
    {{0.68500f, 1.17000f}, {0.68500f, 0.00000f}, data::Stuff::Wood, int(Part::None), false},  // right wall
    {{0.69000f, 0.00000f}, {0.69000f, 1.17000f}, data::Stuff::Wood, int(Part::None), false},  // shooter lane inside
    {{0.74500f, 1.17000f}, {0.74500f, 0.00000f}, data::Stuff::Wood, int(Part::None), false},  // shooter lane outside
    {{0.06800f, 0.47800f}, {0.06800f, 0.36050f}, data::Stuff::Steel, int(Part::None), false},  // left guide
    {{0.06800f, 0.36050f}, {0.19900f, 0.26900f}, data::Stuff::Steel, int(Part::None), false},  // left guide
    {{0.62200f, 0.47800f}, {0.62200f, 0.36050f}, data::Stuff::Steel, int(Part::None), false},  // right guide
    {{0.62200f, 0.36050f}, {0.49100f, 0.26900f}, data::Stuff::Steel, int(Part::None), false},  // right guide
    {{0.13700f, 0.48200f}, {0.13700f, 0.39300f}, data::Stuff::Rubber, int(Part::None), false},  // left sling back
    {{0.13700f, 0.39300f}, {0.20300f, 0.34700f}, data::Stuff::Rubber, int(Part::None), false},  // left sling back
    {{0.55300f, 0.48200f}, {0.55300f, 0.39300f}, data::Stuff::Rubber, int(Part::None), false},  // right sling back
    {{0.55300f, 0.39300f}, {0.48700f, 0.34700f}, data::Stuff::Rubber, int(Part::None), false},  // right sling back
    {{0.20300f, 0.34700f}, {0.13700f, 0.48200f}, data::Stuff::Rubber, int(Part::LeftSling), false},  // left sling
    {{0.55300f, 0.48200f}, {0.48700f, 0.34700f}, data::Stuff::Rubber, int(Part::RightSling), false},  // right sling
    {{0.74500f, 1.17000f}, {0.74386f, 1.19118f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.74386f, 1.19118f}, {0.74044f, 1.21224f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.74044f, 1.21224f}, {0.73478f, 1.23303f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.73478f, 1.23303f}, {0.72689f, 1.25343f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.72689f, 1.25343f}, {0.71684f, 1.27332f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.71684f, 1.27332f}, {0.70467f, 1.29258f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.70467f, 1.29258f}, {0.69048f, 1.31107f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.69048f, 1.31107f}, {0.67434f, 1.32870f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.67434f, 1.32870f}, {0.65635f, 1.34535f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.65635f, 1.34535f}, {0.63663f, 1.36092f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.63663f, 1.36092f}, {0.61530f, 1.37531f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.61530f, 1.37531f}, {0.59248f, 1.38843f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.59248f, 1.38843f}, {0.56832f, 1.40021f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.56832f, 1.40021f}, {0.54298f, 1.41057f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.54298f, 1.41057f}, {0.51659f, 1.41945f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.51659f, 1.41945f}, {0.48934f, 1.42679f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.48934f, 1.42679f}, {0.46137f, 1.43254f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.46137f, 1.43254f}, {0.43288f, 1.43668f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.43288f, 1.43668f}, {0.40403f, 1.43917f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.40403f, 1.43917f}, {0.37500f, 1.44000f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.37500f, 1.44000f}, {0.34597f, 1.43917f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.34597f, 1.43917f}, {0.31712f, 1.43668f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.31712f, 1.43668f}, {0.28863f, 1.43254f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.28863f, 1.43254f}, {0.26066f, 1.42679f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.26066f, 1.42679f}, {0.23341f, 1.41945f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.23341f, 1.41945f}, {0.20702f, 1.41057f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.20702f, 1.41057f}, {0.18168f, 1.40021f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.18168f, 1.40021f}, {0.15752f, 1.38843f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.15752f, 1.38843f}, {0.13470f, 1.37531f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.13470f, 1.37531f}, {0.11337f, 1.36092f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.11337f, 1.36092f}, {0.09365f, 1.34535f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.09365f, 1.34535f}, {0.07566f, 1.32870f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.07566f, 1.32870f}, {0.05952f, 1.31107f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.05952f, 1.31107f}, {0.04533f, 1.29258f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.04533f, 1.29258f}, {0.03316f, 1.27332f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.03316f, 1.27332f}, {0.02311f, 1.25343f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.02311f, 1.25343f}, {0.01522f, 1.23303f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.01522f, 1.23303f}, {0.00956f, 1.21224f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.00956f, 1.21224f}, {0.00614f, 1.19118f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.00614f, 1.19118f}, {0.00500f, 1.17000f}, data::Stuff::Steel, int(Part::None), false},  // arch
    {{0.06800f, 1.21500f}, {0.07600f, 1.26200f}, data::Stuff::Steel, int(Part::None), false},  // inner arch left
    {{0.07600f, 1.26200f}, {0.10000f, 1.30600f}, data::Stuff::Steel, int(Part::None), false},  // inner arch left
    {{0.10000f, 1.30600f}, {0.14000f, 1.34200f}, data::Stuff::Steel, int(Part::None), false},  // inner arch left
    {{0.14000f, 1.34200f}, {0.20500f, 1.37200f}, data::Stuff::Steel, int(Part::None), false},  // inner arch left
    {{0.62200f, 1.21500f}, {0.61400f, 1.26200f}, data::Stuff::Steel, int(Part::None), false},  // inner arch right
    {{0.61400f, 1.26200f}, {0.59000f, 1.30600f}, data::Stuff::Steel, int(Part::None), false},  // inner arch right
    {{0.59000f, 1.30600f}, {0.55000f, 1.34200f}, data::Stuff::Steel, int(Part::None), false},  // inner arch right
    {{0.55000f, 1.34200f}, {0.48500f, 1.37200f}, data::Stuff::Steel, int(Part::None), false},  // inner arch right
    {{0.68800f, 1.18200f}, {0.74100f, 1.26200f}, data::Stuff::Steel, int(Part::ShooterGate), true},  // shooter gate
    {{0.20700f, 1.37400f}, {0.20000f, 1.40800f}, data::Stuff::Rubber, int(Part::LoopGate), false},  // loop gate
    {{0.21000f, 1.30500f}, {0.21000f, 1.37200f}, data::Stuff::Steel, int(Part::None), false},  // lane divider 0
    {{0.30000f, 1.30500f}, {0.30000f, 1.37200f}, data::Stuff::Steel, int(Part::None), false},  // lane divider 1
    {{0.39000f, 1.30500f}, {0.39000f, 1.37200f}, data::Stuff::Steel, int(Part::None), false},  // lane divider 2
    {{0.48000f, 1.30500f}, {0.48000f, 1.37200f}, data::Stuff::Steel, int(Part::None), false},  // lane divider 3
    {{0.68500f, 0.57000f}, {0.66000f, 0.53000f}, data::Stuff::Rubber, int(Part::None), false},  // right throw
    {{0.66000f, 0.53000f}, {0.68500f, 0.50500f}, data::Stuff::Rubber, int(Part::None), false},  // right throw
    {{0.06800f, 0.72500f}, {0.06800f, 1.04500f}, data::Stuff::Steel, int(Part::None), false},  // left loop guide
    {{0.06800f, 0.76800f}, {0.06529f, 0.77682f}, data::Stuff::Rubber, int(Part::None), false},  // behind the pumps
    {{0.06529f, 0.77682f}, {0.18329f, 0.83982f}, data::Stuff::Rubber, int(Part::None), false},  // behind the pumps
    {{0.18329f, 0.83982f}, {0.19700f, 0.84600f}, data::Stuff::Rubber, int(Part::None), false},  // behind the pumps
    {{0.19700f, 0.84600f}, {0.19700f, 1.08500f}, data::Stuff::Steel, int(Part::None), false},  // odometer left
    {{0.06800f, 1.04500f}, {0.19700f, 1.08500f}, data::Stuff::Rubber, int(Part::None), false},  // left island top
    {{0.26800f, 0.85200f}, {0.26800f, 1.05700f}, data::Stuff::Steel, int(Part::None), false},  // odometer right
    {{0.26800f, 0.85200f}, {0.31800f, 0.85800f}, data::Stuff::Rubber, int(Part::None), false},  // dock front left
    {{0.31800f, 0.85800f}, {0.32100f, 0.92800f}, data::Stuff::Steel, int(Part::None), false},  // dock
    {{0.32100f, 0.92800f}, {0.39400f, 0.92800f}, data::Stuff::Steel, int(Part::None), false},  // dock
    {{0.39400f, 0.92800f}, {0.39700f, 0.85800f}, data::Stuff::Steel, int(Part::None), false},  // dock
    {{0.39700f, 0.85800f}, {0.44650f, 0.86600f}, data::Stuff::Rubber, int(Part::None), false},  // dock front right
    {{0.44650f, 0.86600f}, {0.45000f, 0.91500f}, data::Stuff::Steel, int(Part::None), false},  // overpass way in
    {{0.45000f, 0.91500f}, {0.50700f, 0.91500f}, data::Stuff::Steel, int(Part::None), false},  // overpass way in
    {{0.50700f, 0.91500f}, {0.51050f, 0.86200f}, data::Stuff::Steel, int(Part::None), false},  // overpass way in
    {{0.51050f, 0.86200f}, {0.54300f, 0.84600f}, data::Stuff::Rubber, int(Part::None), false},  // diner front
    {{0.54300f, 0.84600f}, {0.54800f, 0.86200f}, data::Stuff::Steel, int(Part::None), false},  // diner
    {{0.54800f, 0.86200f}, {0.54800f, 0.91500f}, data::Stuff::Steel, int(Part::None), false},  // diner
    {{0.54800f, 0.91500f}, {0.60700f, 0.91500f}, data::Stuff::Steel, int(Part::None), false},  // diner
    {{0.60700f, 0.91500f}, {0.60700f, 0.86200f}, data::Stuff::Steel, int(Part::None), false},  // diner
    {{0.60700f, 0.86200f}, {0.62200f, 0.78500f}, data::Stuff::Steel, int(Part::None), false},  // diner
    {{0.26800f, 1.05700f}, {0.45000f, 1.09800f}, data::Stuff::Rubber, int(Part::None), false},  // middle island top
    {{0.45000f, 1.09800f}, {0.62200f, 1.04500f}, data::Stuff::Rubber, int(Part::None), false},  // middle island top
    {{0.62200f, 1.04500f}, {0.62200f, 0.72500f}, data::Stuff::Steel, int(Part::None), false},  // right loop guide
    {{0.07108f, 0.76857f}, {0.09842f, 0.78318f}, data::Stuff::Rubber, int(Part::PumpF), false},  // pump F
    {{0.10058f, 0.78432f}, {0.12792f, 0.79893f}, data::Stuff::Rubber, int(Part::PumpU), false},  // pump U
    {{0.13008f, 0.80007f}, {0.15742f, 0.81468f}, data::Stuff::Rubber, int(Part::PumpE), false},  // pump E
    {{0.15958f, 0.81582f}, {0.18692f, 0.83043f}, data::Stuff::Rubber, int(Part::PumpL), false},  // pump L
    {{0.01024f, 0.64204f}, {0.01276f, 0.67796f}, data::Stuff::Rubber, int(Part::Rider1), false},  // rider 1
    {{0.01276f, 0.58704f}, {0.01024f, 0.62296f}, data::Stuff::Rubber, int(Part::Rider2), false},  // rider 2
    {{0.67976f, 0.62296f}, {0.67724f, 0.58704f}, data::Stuff::Rubber, int(Part::Rider3), false},  // rider 3
    {{0.67724f, 0.67796f}, {0.67976f, 0.64204f}, data::Stuff::Rubber, int(Part::Rider4), false},  // rider 4
};

constexpr data::Round Rounds[] = {
    {{0.06800f, 0.47800f}, 0.00450f, int(Part::None)},  // left guide top
    {{0.62200f, 0.47800f}, 0.00450f, int(Part::None)},  // right guide top
    {{0.13700f, 0.48200f}, 0.00600f, int(Part::None)},  // left sling 0
    {{0.13700f, 0.39300f}, 0.00600f, int(Part::None)},  // left sling 1
    {{0.20300f, 0.34700f}, 0.00600f, int(Part::None)},  // left sling 2
    {{0.55300f, 0.48200f}, 0.00600f, int(Part::None)},  // right sling 0
    {{0.55300f, 0.39300f}, 0.00600f, int(Part::None)},  // right sling 1
    {{0.48700f, 0.34700f}, 0.00600f, int(Part::None)},  // right sling 2
    {{0.21000f, 1.30500f}, 0.00450f, int(Part::None)},  // lane 0 low
    {{0.21000f, 1.37200f}, 0.00450f, int(Part::None)},  // lane 0 high
    {{0.30000f, 1.30500f}, 0.00450f, int(Part::None)},  // lane 1 low
    {{0.30000f, 1.37200f}, 0.00450f, int(Part::None)},  // lane 1 high
    {{0.39000f, 1.30500f}, 0.00450f, int(Part::None)},  // lane 2 low
    {{0.39000f, 1.37200f}, 0.00450f, int(Part::None)},  // lane 2 high
    {{0.48000f, 1.30500f}, 0.00450f, int(Part::None)},  // lane 3 low
    {{0.48000f, 1.37200f}, 0.00450f, int(Part::None)},  // lane 3 high
    {{0.06800f, 0.72500f}, 0.00450f, int(Part::None)},  // left loop post
    {{0.62200f, 0.72500f}, 0.00450f, int(Part::None)},  // right loop post
    {{0.15000f, 1.19000f}, 0.03600f, int(Part::Bumper1)},  // bumper 1
    {{0.31000f, 1.17500f}, 0.03600f, int(Part::Bumper2)},  // bumper 2
    {{0.45000f, 1.21000f}, 0.03600f, int(Part::Bumper3)},  // bumper 3
    {{0.19700f, 0.84600f}, 0.00500f, int(Part::None)},  // odometer post left
    {{0.26800f, 0.85200f}, 0.00500f, int(Part::None)},  // odometer post right
    {{0.19700f, 1.08500f}, 0.00450f, int(Part::None)},  // odometer top left
    {{0.26800f, 1.05700f}, 0.00450f, int(Part::None)},  // odometer top right
    {{0.31800f, 0.85800f}, 0.00450f, int(Part::None)},  // dock post left
    {{0.39700f, 0.85800f}, 0.00450f, int(Part::None)},  // dock post right
    {{0.44650f, 0.86600f}, 0.00450f, int(Part::None)},  // overpass post left
    {{0.51050f, 0.86200f}, 0.00450f, int(Part::None)},  // overpass post right
    {{0.54300f, 0.84600f}, 0.00400f, int(Part::None)},  // diner post
};

constexpr data::Place Places[] = {  // in the order of Zone
    {{0.25500f, 1.33800f}, 0.01400f, data::Holds::No},  // TopLane1
    {{0.34500f, 1.33800f}, 0.01400f, data::Holds::No},  // TopLane2
    {{0.43500f, 1.33800f}, 0.01400f, data::Holds::No},  // TopLane3
    {{0.03650f, 0.39000f}, 0.01800f, data::Holds::No},  // LeftOutlane
    {{0.10250f, 0.42000f}, 0.01800f, data::Holds::No},  // LeftInlane
    {{0.58750f, 0.42000f}, 0.01800f, data::Holds::No},  // RightInlane
    {{0.65350f, 0.39000f}, 0.01800f, data::Holds::No},  // RightOutlane
    {{0.03650f, 0.90000f}, 0.01800f, data::Holds::No},  // LeftLoop
    {{0.65350f, 0.90000f}, 0.01800f, data::Holds::No},  // RightLoop
    {{0.03650f, 0.21500f}, 0.02000f, data::Holds::No},  // Kickback
    {{0.71750f, 1.15000f}, 0.02000f, data::Holds::No},  // ShooterTop
    {{0.35750f, 0.90200f}, 0.02600f, data::Holds::Hidden},  // Dock
    {{0.57750f, 0.88500f}, 0.01600f, data::Holds::Hidden},  // Diner
    {{0.23250f, 0.95500f}, 0.02200f, data::Holds::No},  // Odometer
};

constexpr data::Spot Track[] = {
    {0.47850f, 0.85000f, -0.00000f},
    {0.47850f, 0.85416f, 0.00097f},
    {0.47850f, 0.85829f, 0.00190f},
    {0.47850f, 0.86242f, 0.00279f},
    {0.47850f, 0.86654f, 0.00367f},
    {0.47850f, 0.87067f, 0.00455f},
    {0.47850f, 0.87479f, 0.00545f},
    {0.47850f, 0.87893f, 0.00637f},
    {0.47850f, 0.88309f, 0.00734f},
    {0.47850f, 0.88727f, 0.00838f},
    {0.47850f, 0.89147f, 0.00949f},
    {0.47850f, 0.89572f, 0.01069f},
    {0.47850f, 0.90000f, 0.01200f},
    {0.47850f, 0.90484f, 0.01360f},
    {0.47851f, 0.90971f, 0.01533f},
    {0.47851f, 0.91460f, 0.01717f},
    {0.47852f, 0.91952f, 0.01911f},
    {0.47852f, 0.92447f, 0.02112f},
    {0.47853f, 0.92945f, 0.02319f},
    {0.47853f, 0.93446f, 0.02530f},
    {0.47853f, 0.93950f, 0.02745f},
    {0.47853f, 0.94458f, 0.02961f},
    {0.47853f, 0.94968f, 0.03176f},
    {0.47852f, 0.95482f, 0.03390f},
    {0.47850f, 0.96000f, 0.03600f},
    {0.47850f, 0.96563f, 0.03826f},
    {0.47853f, 0.97130f, 0.04056f},
    {0.47857f, 0.97700f, 0.04289f},
    {0.47862f, 0.98274f, 0.04523f},
    {0.47867f, 0.98852f, 0.04759f},
    {0.47871f, 0.99434f, 0.04997f},
    {0.47872f, 1.00020f, 0.05234f},
    {0.47869f, 1.00609f, 0.05471f},
    {0.47862f, 1.01201f, 0.05706f},
    {0.47848f, 1.01797f, 0.05940f},
    {0.47828f, 1.02397f, 0.06172f},
    {0.47800f, 1.03000f, 0.06400f},
    {0.47767f, 1.03647f, 0.06643f},
    {0.47736f, 1.04301f, 0.06889f},
    {0.47704f, 1.04962f, 0.07137f},
    {0.47670f, 1.05628f, 0.07384f},
    {0.47630f, 1.06297f, 0.07631f},
    {0.47582f, 1.06970f, 0.07875f},
    {0.47525f, 1.07644f, 0.08115f},
    {0.47454f, 1.08319f, 0.08349f},
    {0.47369f, 1.08993f, 0.08576f},
    {0.47267f, 1.09666f, 0.08794f},
    {0.47144f, 1.10335f, 0.09003f},
    {0.47000f, 1.11000f, 0.09200f},
    {0.46837f, 1.11679f, 0.09390f},
    {0.46663f, 1.12370f, 0.09573f},
    {0.46477f, 1.13070f, 0.09749f},
    {0.46277f, 1.13774f, 0.09917f},
    {0.46061f, 1.14477f, 0.10079f},
    {0.45829f, 1.15175f, 0.10233f},
    {0.45579f, 1.15863f, 0.10380f},
    {0.45309f, 1.16537f, 0.10519f},
    {0.45017f, 1.17192f, 0.10651f},
    {0.44703f, 1.17824f, 0.10775f},
    {0.44364f, 1.18428f, 0.10891f},
    {0.44000f, 1.19000f, 0.11000f},
    {0.43638f, 1.19510f, 0.11093f},
    {0.43252f, 1.20014f, 0.11177f},
    {0.42844f, 1.20507f, 0.11255f},
    {0.42415f, 1.20988f, 0.11325f},
    {0.41968f, 1.21452f, 0.11388f},
    {0.41506f, 1.21898f, 0.11446f},
    {0.41029f, 1.22321f, 0.11499f},
    {0.40539f, 1.22719f, 0.11546f},
    {0.40040f, 1.23089f, 0.11590f},
    {0.39532f, 1.23428f, 0.11629f},
    {0.39018f, 1.23733f, 0.11666f},
    {0.38500f, 1.24000f, 0.11700f},
    {0.38003f, 1.24219f, 0.11728f},
    {0.37490f, 1.24413f, 0.11750f},
    {0.36962f, 1.24581f, 0.11767f},
    {0.36423f, 1.24723f, 0.11780f},
    {0.35874f, 1.24841f, 0.11790f},
    {0.35320f, 1.24935f, 0.11796f},
    {0.34761f, 1.25004f, 0.11799f},
    {0.34201f, 1.25050f, 0.11801f},
    {0.33643f, 1.25071f, 0.11801f},
    {0.33088f, 1.25070f, 0.11801f},
    {0.32539f, 1.25046f, 0.11800f},
    {0.32000f, 1.25000f, 0.11800f},
    {0.31444f, 1.24928f, 0.11799f},
    {0.30878f, 1.24831f, 0.11797f},
    {0.30306f, 1.24710f, 0.11794f},
    {0.29731f, 1.24563f, 0.11789f},
    {0.29158f, 1.24391f, 0.11782f},
    {0.28590f, 1.24195f, 0.11774f},
    {0.28031f, 1.23974f, 0.11765f},
    {0.27484f, 1.23728f, 0.11754f},
    {0.26954f, 1.23458f, 0.11742f},
    {0.26444f, 1.23163f, 0.11729f},
    {0.25958f, 1.22844f, 0.11715f},
    {0.25500f, 1.22500f, 0.11700f},
    {0.25041f, 1.22100f, 0.11682f},
    {0.24601f, 1.21658f, 0.11662f},
    {0.24180f, 1.21178f, 0.11639f},
    {0.23778f, 1.20666f, 0.11615f},
    {0.23394f, 1.20125f, 0.11589f},
    {0.23028f, 1.19563f, 0.11563f},
    {0.22680f, 1.18983f, 0.11535f},
    {0.22350f, 1.18391f, 0.11508f},
    {0.22037f, 1.17791f, 0.11480f},
    {0.21741f, 1.17189f, 0.11452f},
    {0.21462f, 1.16591f, 0.11426f},
    {0.21200f, 1.16000f, 0.11400f},
    {0.20959f, 1.15411f, 0.11376f},
    {0.20741f, 1.14811f, 0.11352f},
    {0.20543f, 1.14200f, 0.11330f},
    {0.20365f, 1.13580f, 0.11308f},
    {0.20204f, 1.12953f, 0.11286f},
    {0.20058f, 1.12320f, 0.11263f},
    {0.19925f, 1.11684f, 0.11240f},
    {0.19804f, 1.11045f, 0.11215f},
    {0.19693f, 1.10406f, 0.11190f},
    {0.19590f, 1.09767f, 0.11162f},
    {0.19493f, 1.09132f, 0.11132f},
    {0.19400f, 1.08500f, 0.11100f},
    {0.19322f, 1.07868f, 0.11065f},
    {0.19266f, 1.07217f, 0.11029f},
    {0.19228f, 1.06553f, 0.10989f},
    {0.19204f, 1.05883f, 0.10949f},
    {0.19189f, 1.05212f, 0.10907f},
    {0.19180f, 1.04547f, 0.10863f},
    {0.19172f, 1.03893f, 0.10819f},
    {0.19160f, 1.03256f, 0.10775f},
    {0.19142f, 1.02642f, 0.10731f},
    {0.19112f, 1.02058f, 0.10686f},
    {0.19066f, 1.01508f, 0.10643f},
    {0.19000f, 1.01000f, 0.10600f},
    {0.18951f, 1.00689f, 0.10572f},
    {0.18904f, 1.00391f, 0.10545f},
    {0.18858f, 1.00105f, 0.10517f},
    {0.18810f, 0.99830f, 0.10489f},
    {0.18759f, 0.99565f, 0.10461f},
    {0.18703f, 0.99309f, 0.10434f},
    {0.18640f, 0.99060f, 0.10406f},
    {0.18569f, 0.98819f, 0.10378f},
    {0.18489f, 0.98583f, 0.10350f},
    {0.18396f, 0.98352f, 0.10322f},
    {0.18290f, 0.98125f, 0.10294f},
    {0.18169f, 0.97900f, 0.10267f},
    {0.18033f, 0.97677f, 0.10239f},
    {0.17884f, 0.97457f, 0.10211f},
    {0.17723f, 0.97241f, 0.10183f},
    {0.17550f, 0.97029f, 0.10156f},
    {0.17368f, 0.96823f, 0.10128f},
    {0.17177f, 0.96623f, 0.10100f},
    {0.16977f, 0.96432f, 0.10072f},
    {0.16771f, 0.96250f, 0.10044f},
    {0.16559f, 0.96077f, 0.10017f},
    {0.16343f, 0.95916f, 0.09989f},
    {0.16123f, 0.95767f, 0.09961f},
    {0.15900f, 0.95631f, 0.09933f},
    {0.15671f, 0.95506f, 0.09906f},
    {0.15431f, 0.95390f, 0.09878f},
    {0.15183f, 0.95283f, 0.09850f},
    {0.14928f, 0.95186f, 0.09822f},
    {0.14667f, 0.95098f, 0.09794f},
    {0.14402f, 0.95022f, 0.09767f},
    {0.14134f, 0.94955f, 0.09739f},
    {0.13864f, 0.94901f, 0.09711f},
    {0.13594f, 0.94857f, 0.09683f},
    {0.13326f, 0.94826f, 0.09656f},
    {0.13061f, 0.94806f, 0.09628f},
    {0.12800f, 0.94800f, 0.09600f},
    {0.12539f, 0.94806f, 0.09572f},
    {0.12274f, 0.94826f, 0.09544f},
    {0.12006f, 0.94857f, 0.09517f},
    {0.11736f, 0.94901f, 0.09489f},
    {0.11466f, 0.94955f, 0.09461f},
    {0.11198f, 0.95022f, 0.09433f},
    {0.10933f, 0.95098f, 0.09406f},
    {0.10672f, 0.95186f, 0.09378f},
    {0.10417f, 0.95283f, 0.09350f},
    {0.10169f, 0.95390f, 0.09322f},
    {0.09929f, 0.95506f, 0.09294f},
    {0.09700f, 0.95631f, 0.09267f},
    {0.09477f, 0.95767f, 0.09239f},
    {0.09257f, 0.95916f, 0.09211f},
    {0.09041f, 0.96077f, 0.09183f},
    {0.08829f, 0.96250f, 0.09156f},
    {0.08623f, 0.96432f, 0.09128f},
    {0.08423f, 0.96623f, 0.09100f},
    {0.08232f, 0.96823f, 0.09072f},
    {0.08050f, 0.97029f, 0.09044f},
    {0.07877f, 0.97241f, 0.09017f},
    {0.07716f, 0.97457f, 0.08989f},
    {0.07567f, 0.97677f, 0.08961f},
    {0.07431f, 0.97900f, 0.08933f},
    {0.07306f, 0.98129f, 0.08906f},
    {0.07190f, 0.98369f, 0.08878f},
    {0.07083f, 0.98617f, 0.08850f},
    {0.06986f, 0.98872f, 0.08822f},
    {0.06898f, 0.99133f, 0.08794f},
    {0.06822f, 0.99398f, 0.08767f},
    {0.06755f, 0.99666f, 0.08739f},
    {0.06701f, 0.99936f, 0.08711f},
    {0.06657f, 1.00206f, 0.08683f},
    {0.06626f, 1.00474f, 0.08656f},
    {0.06606f, 1.00739f, 0.08628f},
    {0.06600f, 1.01000f, 0.08600f},
    {0.06606f, 1.01261f, 0.08572f},
    {0.06626f, 1.01526f, 0.08544f},
    {0.06657f, 1.01794f, 0.08517f},
    {0.06701f, 1.02064f, 0.08489f},
    {0.06755f, 1.02334f, 0.08461f},
    {0.06822f, 1.02602f, 0.08433f},
    {0.06898f, 1.02867f, 0.08406f},
    {0.06986f, 1.03128f, 0.08378f},
    {0.07083f, 1.03383f, 0.08350f},
    {0.07190f, 1.03631f, 0.08322f},
    {0.07306f, 1.03871f, 0.08294f},
    {0.07431f, 1.04100f, 0.08267f},
    {0.07567f, 1.04323f, 0.08239f},
    {0.07716f, 1.04543f, 0.08211f},
    {0.07877f, 1.04759f, 0.08183f},
    {0.08050f, 1.04971f, 0.08156f},
    {0.08232f, 1.05177f, 0.08128f},
    {0.08423f, 1.05377f, 0.08100f},
    {0.08623f, 1.05568f, 0.08072f},
    {0.08829f, 1.05750f, 0.08044f},
    {0.09041f, 1.05923f, 0.08017f},
    {0.09257f, 1.06084f, 0.07989f},
    {0.09477f, 1.06233f, 0.07961f},
    {0.09700f, 1.06369f, 0.07933f},
    {0.09929f, 1.06494f, 0.07906f},
    {0.10169f, 1.06610f, 0.07878f},
    {0.10417f, 1.06717f, 0.07850f},
    {0.10672f, 1.06814f, 0.07822f},
    {0.10933f, 1.06902f, 0.07794f},
    {0.11198f, 1.06978f, 0.07767f},
    {0.11466f, 1.07045f, 0.07739f},
    {0.11736f, 1.07099f, 0.07711f},
    {0.12006f, 1.07143f, 0.07683f},
    {0.12274f, 1.07174f, 0.07656f},
    {0.12539f, 1.07194f, 0.07628f},
    {0.12800f, 1.07200f, 0.07600f},
    {0.13061f, 1.07194f, 0.07572f},
    {0.13326f, 1.07174f, 0.07544f},
    {0.13594f, 1.07143f, 0.07517f},
    {0.13864f, 1.07099f, 0.07489f},
    {0.14134f, 1.07045f, 0.07461f},
    {0.14402f, 1.06978f, 0.07433f},
    {0.14667f, 1.06902f, 0.07406f},
    {0.14928f, 1.06814f, 0.07378f},
    {0.15183f, 1.06717f, 0.07350f},
    {0.15431f, 1.06610f, 0.07322f},
    {0.15671f, 1.06494f, 0.07294f},
    {0.15900f, 1.06369f, 0.07267f},
    {0.16123f, 1.06233f, 0.07239f},
    {0.16343f, 1.06084f, 0.07211f},
    {0.16559f, 1.05923f, 0.07183f},
    {0.16771f, 1.05750f, 0.07156f},
    {0.16977f, 1.05568f, 0.07128f},
    {0.17177f, 1.05377f, 0.07100f},
    {0.17368f, 1.05177f, 0.07072f},
    {0.17550f, 1.04971f, 0.07044f},
    {0.17723f, 1.04759f, 0.07017f},
    {0.17884f, 1.04543f, 0.06989f},
    {0.18033f, 1.04323f, 0.06961f},
    {0.18169f, 1.04100f, 0.06933f},
    {0.18292f, 1.03875f, 0.06905f},
    {0.18401f, 1.03647f, 0.06877f},
    {0.18498f, 1.03415f, 0.06848f},
    {0.18584f, 1.03178f, 0.06818f},
    {0.18660f, 1.02935f, 0.06789f},
    {0.18727f, 1.02685f, 0.06760f},
    {0.18786f, 1.02428f, 0.06731f},
    {0.18838f, 1.02163f, 0.06703f},
    {0.18885f, 1.01888f, 0.06676f},
    {0.18927f, 1.01603f, 0.06649f},
    {0.18965f, 1.01308f, 0.06624f},
    {0.19000f, 1.01000f, 0.06600f},
    {0.19042f, 1.00519f, 0.06567f},
    {0.19067f, 1.00006f, 0.06536f},
    {0.19077f, 0.99463f, 0.06506f},
    {0.19074f, 0.98896f, 0.06479f},
    {0.19057f, 0.98309f, 0.06453f},
    {0.19029f, 0.97707f, 0.06429f},
    {0.18992f, 0.97092f, 0.06406f},
    {0.18945f, 0.96471f, 0.06383f},
    {0.18892f, 0.95847f, 0.06362f},
    {0.18832f, 0.95224f, 0.06341f},
    {0.18768f, 0.94607f, 0.06320f},
    {0.18700f, 0.94000f, 0.06300f},
    {0.18620f, 0.93351f, 0.06279f},
    {0.18529f, 0.92699f, 0.06258f},
    {0.18428f, 0.92043f, 0.06239f},
    {0.18317f, 0.91383f, 0.06220f},
    {0.18198f, 0.90721f, 0.06202f},
    {0.18071f, 0.90055f, 0.06186f},
    {0.17938f, 0.89386f, 0.06170f},
    {0.17798f, 0.88714f, 0.06154f},
    {0.17654f, 0.88039f, 0.06140f},
    {0.17506f, 0.87362f, 0.06126f},
    {0.17354f, 0.86682f, 0.06113f},
    {0.17200f, 0.86000f, 0.06100f},
    {0.17029f, 0.85266f, 0.06088f},
    {0.16848f, 0.84526f, 0.06079f},
    {0.16658f, 0.83782f, 0.06071f},
    {0.16461f, 0.83034f, 0.06065f},
    {0.16258f, 0.82282f, 0.06060f},
    {0.16051f, 0.81528f, 0.06055f},
    {0.15842f, 0.80773f, 0.06050f},
    {0.15630f, 0.80017f, 0.06044f},
    {0.15419f, 0.79261f, 0.06036f},
    {0.15209f, 0.78505f, 0.06027f},
    {0.15003f, 0.77751f, 0.06015f},
    {0.14800f, 0.77000f, 0.06000f},
    {0.14598f, 0.76248f, 0.05983f},
    {0.14392f, 0.75494f, 0.05964f},
    {0.14183f, 0.74739f, 0.05945f},
    {0.13974f, 0.73982f, 0.05924f},
    {0.13764f, 0.73226f, 0.05901f},
    {0.13555f, 0.72470f, 0.05878f},
    {0.13349f, 0.71716f, 0.05852f},
    {0.13147f, 0.70965f, 0.05825f},
    {0.12950f, 0.70217f, 0.05797f},
    {0.12759f, 0.69473f, 0.05766f},
    {0.12575f, 0.68733f, 0.05734f},
    {0.12400f, 0.68000f, 0.05700f},
    {0.12241f, 0.67319f, 0.05667f},
    {0.12085f, 0.66643f, 0.05632f},
    {0.11931f, 0.65972f, 0.05597f},
    {0.11781f, 0.65305f, 0.05560f},
    {0.11636f, 0.64640f, 0.05522f},
    {0.11495f, 0.63978f, 0.05482f},
    {0.11361f, 0.63316f, 0.05441f},
    {0.11232f, 0.62656f, 0.05397f},
    {0.11112f, 0.61994f, 0.05352f},
    {0.10999f, 0.61332f, 0.05304f},
    {0.10895f, 0.60667f, 0.05253f},
    {0.10800f, 0.60000f, 0.05200f},
    {0.10718f, 0.59335f, 0.05144f},
    {0.10648f, 0.58670f, 0.05084f},
    {0.10590f, 0.58004f, 0.05021f},
    {0.10540f, 0.57338f, 0.04956f},
    {0.10497f, 0.56671f, 0.04888f},
    {0.10460f, 0.56004f, 0.04819f},
    {0.10427f, 0.55336f, 0.04749f},
    {0.10395f, 0.54669f, 0.04678f},
    {0.10363f, 0.54001f, 0.04607f},
    {0.10330f, 0.53334f, 0.04537f},
    {0.10293f, 0.52667f, 0.04468f},
    {0.10250f, 0.52000f, 0.04400f},
};

constexpr data::Layout Layout{Lines, Rounds, Places, {Track, 0.47850f, 0.85000f, 0.03000f, 84, 84}, int(Lamp::Count)};

}
