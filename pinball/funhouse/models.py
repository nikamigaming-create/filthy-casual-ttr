"""What stands in the middle of Astr0's Funhouse: the desert, the vault, El Diablo and its trestles."""
from math import cos, pi, sin

from machine import *
from . import layout as L
from . import pictures


def patch(name):
    return pictures.SHEET.patches[name]



NOVAC_LAND = [(.0685, .862), (.147, .862), (.152, .852), (.186, .852), (.192, .905), (.197, 1.079), (.0685, 1.043)]
VAULT_LAND = [(.264, .925), (.281, .935), (.281, 1.013), (.434, 1.013), (.434, .930), (.450, .880), (.450, 1.077), (.330, 1.117), (.262, 1.097)]
REPCON_LAND = [(.5075, .864), (.543, .852), (.548, .862), (.607, .862), (.6215, .800), (.6215, 1.044), (.532, 1.093), (.5075, 1.077)]


def vault_height(x, y):
    """The mountain over the vault: steep in front, falling to the bumpers. It stays below the coaster."""
    hill = np.exp(-((x - .3575) / .062) ** 4) * np.clip((y - 1.0) / .012, 0, 1) * np.clip((1.122 - y) / .035, 0, 1)
    return L.ROOF + .080 * hill + bumpy(4, .006)(x, y) * hill


VAULT_MOUTH, VAULT_WAY = 1.013, (.3575, .064, .054)       # where the mountain opens; middle, height and half width of the arch


def vault_way():
    """What is seen when the vault's door has rolled away: rock around an arch, and a lit steel tunnel behind it."""
    middle, spring, half = VAULT_WAY
    back = L.VAULT_BACK - .002
    left, top, right, low = patch('rock')
    x = np.unique(np.r_[np.linspace(.281, .434, 40), middle - half, middle + half])
    under = np.where(np.abs(x - middle) < half, spring + np.sqrt(np.maximum(half ** 2 - (x - middle) ** 2, 0)), 0)
    over = np.maximum(vault_height(x, np.full_like(x, VAULT_MOUTH)), under + .002)
    share = (x - x[0]) / (x[-1] - x[0])
    out = []
    for k in range(len(x) - 1):                             # upright strips from the arch to the mountain's edge
        a, b = under[k], under[k + 1]
        if abs((x[k] + x[k + 1]) / 2 - middle) > half:
            a = b = 0
        corners = [(x[k], VAULT_MOUTH, a), (x[k + 1], VAULT_MOUTH, b), (x[k + 1], VAULT_MOUTH, over[k + 1]), (x[k], VAULT_MOUTH, over[k])]
        uv = [(left + (right - left) * share[k + c], low + (top - low) * min(z / .14, 1)) for c, (_, _, z) in zip((0, 1, 1, 0), corners)]
        out.append(faced(shape(GROUND, corners, np.tile((0, -1, 0), (4, 1)), uv, (.62, .60, .62), [(0, 1, 2), (0, 2, 3)])))
    angles = np.linspace(0, pi, 15)
    arch = np.array([(middle + half, .001), *((middle + half * cos(a), spring + half * sin(a)) for a in angles), (middle - half, .001)])
    for (x0, z0), (x1, z1) in zip(arch, arch[1:]):
        inward = (middle - (x0 + x1) / 2, 0, min(0, spring - (z0 + z1) / 2))
        out.append(faced(shape(Look(shine=.3, glow=.35), [(x0, VAULT_MOUTH, z0), (x1, VAULT_MOUTH, z1), (x1, back, z1), (x0, back, z0)], np.tile(inward, (4, 1)), np.zeros((4, 2)), (.20, .27, .40), [(0, 1, 2), (0, 2, 3)])))
    for y in (VAULT_MOUTH + .003, 1.031, 1.048):
        out.append(tube(METAL, [(px, y, pz) for px, pz in arch], .0024, STEEL, 6))
    fan = np.array([(middle, spring), *arch])
    out.append(faced(shape(PAINT, [(px, back, pz) for px, pz in fan], np.tile((0, -1, 0), (len(fan), 1)), np.zeros((len(fan), 2)), (.13, .20, .38), [(0, k, k % len(arch) + 1) for k in range(1, len(arch) + 1)])))
    out.append(quad(PAINT, (middle - half, back - .001, .046), (2 * half, 0, 0), (0, 0, .010), (.95, .72, .16)))
    for side in (-1, 1):
        out.append(tube(Look(bright=True), [(middle + side * .026, VAULT_MOUTH + .008, .1085), (middle + side * .026, back - .004, .1085)], .0026, (1, .90, .62), 6))
    return out


def islands():
    flat = lambda seed, much: (lambda x, y: L.ROOF + bumpy(seed, much)(x, y))
    ground, rock = patch('ground'), patch('rock')
    out = land(NOVAC_LAND, flat(2, .0022), ground, rock) + land(REPCON_LAND, flat(3, .0018), ground, rock) + land(VAULT_LAND, vault_height, rock, rock, .0065, mouth=VAULT_MOUTH)
    out += horizon(MACHINE) + vault_way()
    # A launch pad for the rocket.
    out.append(lathe(PAINT, [(.026, .044), (.026, .050), (.023, .051), (0, .051)], (.62, .60, .58), 24, (.5775, .900, 0)))
    out.append(tube(METAL, [(.602, .905, .046), (.602, .905, .150), (.590, .904, .150)], .0016))
    for z in (.07, .095, .12):
        out.append(tube(PAINT, [(.602, .905, z), (.590, .903, z)], .0012, RED))
    return out


def coaster():
    """El Diablo: its rails, and trestles where they stand in nobody's way."""
    track = L.RAIL.track
    centre = np.array(track) + (0, 0, L.BALL)
    first = next(k for k, p in enumerate(L.COASTER) if tuple(p) == tuple(LOOP[0])) * L.RAIL.dense
    last = first + (len(LOOP) - 1) * L.RAIL.dense
    up = np.tile((0., 0, 1), (len(centre), 1))
    middle = np.array((0, .860, .078 + .066 + L.BALL))
    for k in range(first - L.RAIL.dense, last + L.RAIL.dense):       # in the loop the rails lie outside of it
        up[k] = middle - centre[k]
        up[k][0] = 0
    start = 26
    out, under, side = rails(centre, RED, start, up)
    # Trestles of white wood.
    stands = [(np.array(p), z) for p, z in ((NOVAC_LAND, L.ROOF), (VAULT_LAND, L.ROOF), (BACK_LAND, L.SKY))]
    for k in every(centre, start, .034):
        x, y, top = under[k]
        if first - 4 <= k <= last + 4 and k > first:
            continue
        for outline, floor in stands:
            if inside(np.array([[x, y]]), outline)[0] and top > floor + .012:
                foot = .009 + .10 * (top - floor)
                for hand in (-1, 1):
                    out.append(tube(PAINT, [(x, y, top), (x + side[k][0] * foot * hand, y + side[k][1] * foot * hand, floor - .002)], .0014, CREAM, 5))
                for z in np.arange(floor + .018, top - .006, .022):
                    wide = foot * (top - z) / (top - floor)
                    out.append(tube(PAINT, [(x - side[k][0] * wide, y - side[k][1] * wide, z), (x + side[k][0] * wide, y + side[k][1] * wide, z)], .0010, CREAM, 5))
                break
        else:
            if x < .05 and top > .05:
                out.append(tube(PAINT, [(.0, y, top), (x, y, top)], .0018, CREAM, 6))
    return out


LOOP = [p for p in L.COASTER if len(p) == 3 and p in L.loop(.030, .068, .078, .066, .860)]


def vault_disc():
    """The middle of the vault's door: the game's own gear is only the ring around it."""
    left, top, right, low = patch('vault door')
    a = np.linspace(0, 2 * pi, 37)[:-1]
    v = np.c_[.047 * np.cos(a), np.zeros(36), .047 * np.sin(a)]
    uv = np.c_[(left + right) / 2 + (right - left) / 2 * np.cos(a), (top + low) / 2 - (low - top) / 2 * np.sin(a)]
    front = faced(shape(THINGS, np.r_[[(0, 0, 0)], v], np.tile((0, -1, 0), (37, 1)), np.r_[[((left + right) / 2, (top + low) / 2)], uv], WHITE, [(0, k + 1, (k + 1) % 36 + 1) for k in range(36)]))
    return Part('VaultDisc', (.3575, 1.004, .064), 0, [front])


def stands():
    return islands() + coaster()


def moves():
    return [spinner(L.MILL, patch('mill')), vault_disc(), *(Part(f'Person{k}', hidden=True, keeps=True) for k in range(8))]


MACHINE = Table('funhouse', 'Funhouse', L, pictures, stands, moves)
