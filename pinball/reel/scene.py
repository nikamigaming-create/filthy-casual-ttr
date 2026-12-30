"""Builds the table in its saloon inside Blender, and moves it as a recorded game says. film.py points the camera."""
import pickle
from math import atan2, sin, sqrt
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parents[1]
STORE = HERE / 'art/reel'
SCENE = pickle.loads((STORE / 'scene.pkl').read_bytes())
FPS, RATE = 24, 240                       # pictures a second; rows a second in the recording
PERSON = .062 / 128                       # a small person's units in metres
WIDTH, LENGTH = SCENE['size']
FIELD = Matrix.Translation(SCENE['field']) @ Matrix.Rotation(SCENE['slope'], 4, 'X')
BALLS, PUFFS, ACTORS, BONES = 5, 40, 8, 17


def on_field(x, y, z=0.):
    """A place on the table, in metres, as a place in the room."""
    return FIELD @ Vector((x, y, z))


def placed(at, around_z=0., around_x=0., scale=1.):
    return Matrix.Translation(at) @ Matrix.Rotation(around_z, 4, 'Z') @ Matrix.Rotation(around_x, 4, 'X') @ Matrix.Scale(scale, 4)


# ------------------------------------------------------------------ the recorded game


class Played:
    """The rows that play.cpp wrote, asked for by time."""
    def __init__(self, file):
        width = 16 + 16 + 5 + 38 + BALLS * 5 + PUFFS * 5 + ACTORS * (5 + 12 + BONES * 12 + 12)
        self.rows = np.fromfile(file, 'f4').reshape(-1, width)
        self.start = float(self.rows[0, 0])

    def at(self, seconds):
        spot = np.clip((seconds - self.start) * RATE, 0, len(self.rows) - 1.001)
        first, share = int(spot), spot - int(spot)
        a, b = self.rows[first], self.rows[first + 1]
        mixed = a * (1 - share) + b * share
        return State(a, b, mixed)


class State:
    def __init__(self, a, b, mixed):
        self.now, _, self.left, self.right, self.door, self.rocket, self.dinky, self.mill = mixed[:8]
        self.score, self.picture, self.phase = a[1], int(a[8]), int(a[9])
        self.blast, self.quake = mixed[10:12]
        self.there = a[12:16] > .5
        self.line = ''.join(chr(int(c)) for c in a[16:32])
        self.bumper, self.sling, self.lamps = mixed[32:35], mixed[35:37], mixed[37:75]
        at = 75
        self.balls = []
        for k in range(BALLS):
            one, two = a[at:at + 5], b[at:at + 5]
            near = one[1] > .5 and two[1] > .5 and np.linalg.norm(two[2:] - one[2:]) < .05
            self.balls.append((one[1] > .5, Vector((mixed if near else a)[at + 2:at + 5])))
            at += 5
        self.puffs = a[at:at + PUFFS * 5].reshape(PUFFS, 5)
        at += PUFFS * 5
        self.actors = a[at:].reshape(ACTORS, -1)


# ------------------------------------------------------------------ surfaces

STRENGTH = {'lamps': 5., 'letters': 1.9, 'screen': 1.9, 'backglass': 1.1, 'bulb': 14.}
made = {}


def nodes_of(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    return material, tree, tree.nodes.new('ShaderNodeOutputMaterial')


def picture_node(tree, file, plain=False):
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(str(STORE / 'textures' / file), check_existing=True)
    if plain:
        node.image.colorspace_settings.name = 'Non-Color'
    return node


def times(tree, a, b):
    node = tree.nodes.new('ShaderNodeMix')
    node.data_type, node.blend_type = 'RGBA', 'MULTIPLY'
    node.inputs[0].default_value = 1
    tree.links.new(a, node.inputs[6]), tree.links.new(b, node.inputs[7])
    return node.outputs[2]


def shining(tree, colour, strength):
    """Light whose strength each object sets by itself, with the red of its own colour."""
    glow, info, level = tree.nodes.new('ShaderNodeEmission'), tree.nodes.new('ShaderNodeObjectInfo'), tree.nodes.new('ShaderNodeMath')
    split = tree.nodes.new('ShaderNodeSeparateColor')
    level.operation = 'MULTIPLY'
    level.inputs[1].default_value = strength
    tree.links.new(info.outputs['Color'], split.inputs[0]), tree.links.new(split.outputs[0], level.inputs[0])
    tree.links.new(colour, glow.inputs[0]), tree.links.new(level.outputs[0], glow.inputs[1])
    return glow.outputs[0]


def see_through(tree, surface, alpha):
    clear, mix = tree.nodes.new('ShaderNodeBsdfTransparent'), tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(alpha, mix.inputs[0]), tree.links.new(clear.outputs[0], mix.inputs[1]), tree.links.new(surface, mix.inputs[2])
    return mix.outputs[0]


def own_surface(look):
    key = ('own', *look.values())
    if key in made:
        return made[key]
    material, tree, out = nodes_of(f"own {look['picture']}")
    tint = tree.nodes.new('ShaderNodeVertexColor')
    tint.layer_name = 'tint'
    file = picture_node(tree, f"own_{look['picture']}.png")
    colour = times(tree, file.outputs[0], tint.outputs[0])
    if look['bright'] or look['picture'] == 'backglass':
        kind = 'bulb' if look['picture'] == 'white' else look['picture']
        surface = shining(tree, colour, STRENGTH[kind])
        if look['clear']:
            surface = see_through(tree, surface, file.outputs[1])
    else:
        body = tree.nodes.new('ShaderNodeBsdfPrincipled')
        tree.links.new(colour, body.inputs['Base Color'])
        metal = 1. if look['chrome'] else 0.
        body.inputs['Metallic'].default_value = metal
        body.inputs['Roughness'].default_value = .04 if look['chrome'] > 1 else .20 if metal else .32 if look['shine'] > .2 else .6
        if look['picture'] in ('field', 'side') or look['shine'] == .35:
            body.inputs['Coat Weight'].default_value = .5
            body.inputs['Coat Roughness'].default_value = .06
        surface = body.outputs[0]
    tree.links.new(surface, out.inputs[0])
    made[key] = material
    return material


def game_surface(look, tinted):
    key = ('game', *look.values(), tinted)
    if key in made:
        return made[key]
    material, tree, out = nodes_of(look['picture'] or 'plain')
    file = picture_node(tree, look['picture']) if look['picture'] else None
    if file:
        colour, alpha = file.outputs[0], file.outputs[1]
    else:
        grey = tree.nodes.new('ShaderNodeRGB')
        grey.outputs[0].default_value = (.25, .22, .2, 1)
        colour, alpha = grey.outputs[0], None
    if tinted:
        tint = tree.nodes.new('ShaderNodeVertexColor')
        tint.layer_name = 'tint'
        colour = times(tree, colour, tint.outputs[0])
    if look['bright']:
        glow = tree.nodes.new('ShaderNodeEmission')
        glow.inputs[1].default_value = 1.5
        tree.links.new(colour, glow.inputs[0])
        surface = glow.outputs[0]
    else:
        body = tree.nodes.new('ShaderNodeBsdfPrincipled')
        tree.links.new(colour, body.inputs['Base Color'])
        body.inputs['Roughness'].default_value = .6
        if look['bumps']:
            bumps = picture_node(tree, look['bumps'], plain=True)
            split, turn, join = (tree.nodes.new(f'ShaderNode{n}') for n in ('SeparateColor', 'Math', 'CombineColor'))
            turn.operation = 'SUBTRACT'                         # the game's green looks down, Blender's looks up
            turn.inputs[0].default_value = 1
            way, gloss = tree.nodes.new('ShaderNodeNormalMap'), tree.nodes.new('ShaderNodeMapRange')
            gloss.inputs[3].default_value, gloss.inputs[4].default_value = .78, .30
            tree.links.new(bumps.outputs[0], split.inputs[0]), tree.links.new(split.outputs[0], join.inputs[0]), tree.links.new(split.outputs[1], turn.inputs[1])
            tree.links.new(turn.outputs[0], join.inputs[1]), tree.links.new(split.outputs[2], join.inputs[2]), tree.links.new(join.outputs[0], way.inputs['Color'])
            tree.links.new(way.outputs[0], body.inputs['Normal'])
            tree.links.new(bumps.outputs[1], gloss.inputs[0]), tree.links.new(gloss.outputs[0], body.inputs['Roughness'])
        if look['glow']:
            light = picture_node(tree, look['glow'])
            tree.links.new(light.outputs[0], body.inputs['Emission Color'])
            body.inputs['Emission Strength'].default_value = 1.5
        surface = body.outputs[0]
    if look['clear'] and alpha:
        if look['clear'] == 'cut':
            edge = tree.nodes.new('ShaderNodeMath')
            edge.operation = 'GREATER_THAN'
            edge.inputs[1].default_value = .45
            tree.links.new(alpha, edge.inputs[0])
            alpha = edge.outputs[0]
        surface = see_through(tree, surface, alpha)
    tree.links.new(surface, out.inputs[0])
    made[key] = material
    return material


# ------------------------------------------------------------------ shapes and things


def mesh_of(name, shape, material):
    mesh = bpy.data.meshes.new(name)
    points, triangles = shape['v'], np.asarray(shape['t'], 'i4')
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co', np.asarray(points, 'f4').ravel())
    mesh.loops.add(triangles.size)
    mesh.loops.foreach_set('vertex_index', triangles.ravel())
    mesh.polygons.add(len(triangles))
    mesh.polygons.foreach_set('loop_start', np.arange(0, triangles.size, 3, dtype='i4'))
    spots = np.asarray(shape['uv'], 'f4')[triangles.ravel()].copy()
    spots[:, 1] = 1 - spots[:, 1]
    mesh.uv_layers.new(name='uv').data.foreach_set('uv', spots.ravel())
    if shape.get('c') is not None:
        colours = np.ones((len(points), 4), 'f4')
        colours[:, :3] = shape['c'][:, :3]
        mesh.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', colours.ravel())
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    if shape.get('n') is not None:
        mesh.normals_split_custom_set_from_vertices(np.asarray(shape['n'], 'f4'))
    mesh.materials.append(material)
    return mesh


def thing(name, data=None, parent=None, matrix=None):
    item = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(item)
    item.rotation_mode = 'QUATERNION'
    item.parent = parent
    if matrix is not None:
        item.matrix_local = matrix
    return item


loaded = {}


def meshes_of(path):
    if path not in loaded:
        loaded[path] = [mesh_of(f'{path}:{k}', s, game_surface(s['look'], s['c'] is not None)) for k, s in enumerate(SCENE['models'][path])]
    return loaded[path]


class Machine:
    """The table with everything on it that moves."""
    def __init__(self, played, moments):
        self.nodes, self.letters, self.cells = {}, {}, {}
        self.keys = {}                                          # what each thing was last given, so that only changes are written
        for part in SCENE['table']:
            self.build(part, None)
        self.field = self.nodes['Field']
        self.movers = {}
        for number, small in enumerate(SCENE['miniatures']):
            home = placed(small['at'], small['turn'], 0, small['scale'])
            holder = thing(f"Miniature{number}", None, self.field, home)
            for mesh in meshes_of(small['model']):
                thing(mesh.name, mesh, holder)
            if small['mover']:
                self.movers[small['mover']] = (holder, home)
        self.sunk = [0., 0., 0.]
        self.dress(played, moments)

    def build(self, part, parent):
        name = part['name']
        if name[:4] == 'Line' and len(name) == 8 or name[:5] == 'Score' and len(name) == 9:      # every place holds every letter: one is enough
            place = name[:-2]
            self.letters.setdefault(place, []).append(mesh_of(name, part['shapes'][0], own_surface(part['shapes'][0]['look'])))
            if place not in self.cells:
                self.cells[place] = thing(place, self.letters[place][0], parent)
            return
        node = thing(name, None, parent, Matrix.Translation(part['at']) @ Matrix.Rotation(part['lean'], 4, 'X'))
        self.nodes[name] = node
        for k, shape in enumerate(part['shapes']):
            thing(f'{name}:{k}', mesh_of(f'{name}:{k}', shape, own_surface(shape['look'])), node)
        for below in part['parts']:
            self.build(below, node)
        if part['hidden']:
            self.level(name, 0)

    def dress(self, played, moments):
        """Everybody who appears in these moments, with bones that numbers bend."""
        self.people = {}
        for seconds in moments:
            for slot, actor in enumerate(played.at(seconds).actors):
                role, doing = int(actor[0]), int(actor[1])
                if not doing or (slot, role) in self.people:
                    continue
                clothes = SCENE['people'][role]
                holder, soft = thing(f"{clothes['name']}{slot}", None, self.field), []
                pieces = [(p, 'body') for p in clothes['body']] + [(clothes['hat'], 'hat')] * bool(clothes['hat']) + [(clothes['gun'], 'gun')] * bool(clothes['gun'])
                for path, kind in pieces:
                    for shape in SCENE['models'][path]:
                        mesh = mesh_of(f"{clothes['name']} {path}", shape, game_surface(shape['look'], shape['c'] is not None))
                        item = thing(mesh.name, mesh, holder)
                        soft.append((item, shape['v'], None if clothes['robot'] else shape['w'], kind))
                self.people[slot, role] = (holder, soft, clothes)

    # -------------------------------------------------------------- one moment

    def move(self, item, matrix, frame):
        """Sets a thing in place, with a key for the blur between pictures."""
        item.matrix_local = matrix
        numbers = tuple(round(v, 7) for row in matrix for v in row)
        last = self.keys.get(item.name)
        if last and last[0] == numbers:
            self.keys[item.name] = (numbers, frame, True)
            return
        if last and last[2]:                                    # it rested until the picture before this one
            here = item.matrix_local.copy()
            item.matrix_local = Matrix([last[0][k * 4:k * 4 + 4] for k in range(4)])
            self.key(item, frame - 1)
            item.matrix_local = here
        self.key(item, frame)
        self.keys[item.name] = (numbers, frame, False)

    @staticmethod
    def key(item, frame):
        for path in ('location', 'rotation_quaternion', 'scale'):
            item.keyframe_insert(path, frame=frame)

    def level(self, name, light):
        """How brightly a lamp shines, or 0 for none at all."""
        node = self.nodes[name]
        for item in node.children:
            item.color = (light, light, light, 1)
            item.hide_render = item.hide_viewport = light <= .02

    def shape(self, name, seen):
        for item in self.nodes[name].children:
            item.hide_render = item.hide_viewport = not seen

    def mini(self, name, by=(0, 0, 0), around_x=0., around_z=0., scale=1., frame=0):
        holder, home = self.movers[name]
        at, turn, size = home.decompose()
        self.move(holder, Matrix.Translation(at + Vector(by)) @ Matrix.Rotation(around_z, 4, 'Z') @ Matrix.Rotation(around_x, 4, 'X') @ turn.to_matrix().to_4x4() @ Matrix.Scale(size.x * scale, 4), frame)

    def show(self, s, frame, step, pulled=0., eye=Vector((.3, -.6, .9)), lights=1.):
        """``step``: seconds of the game since the picture before; ``eye``: the camera, in metres on the table."""
        for k, (seen, at) in enumerate(s.balls):
            node = self.nodes[f'Ball{k}']
            self.shape(f'Ball{k}', seen)
            if seen:
                self.move(node, Matrix.Translation(at), frame)
        left, right = SCENE['pivots']
        self.move(self.nodes['FlipperLeft'], placed((*left, 0), s.left), frame)
        self.move(self.nodes['FlipperRight'], placed((*right, 0), -s.right), frame)
        self.move(self.nodes['Plunger'], placed((SCENE['shooter'], -.045 * pulled, .0185)), frame)
        self.shape('LoopGate', bool(s.there[3]))
        for k in range(3):
            wanted = 0. if s.there[k] else 1.
            self.sunk[k] += min(max(wanted - self.sunk[k], -6 * step), 9 * step)
            node = self.nodes[f'Securitron{k + 1}']
            at = node.matrix_local.translation
            self.move(node, Matrix.Translation((at.x, at.y, -.042 * self.sunk[k])), frame)
        self.door(s.door, frame)
        chewing = s.dinky > 0
        self.mini('Dinky', (0, -.012 if chewing else 0, 0), .22 + .12 * sin(s.now * 16) if chewing else 0, frame=frame)
        self.launch(s, frame)
        for k in range(5):
            self.mini(f'Mirror{k + 1}', around_z=.35 * sin(s.now * .7 + k), frame=frame)
        node = self.nodes['Spinner']
        self.move(node, placed(node.matrix_local.translation, 0, s.mill), frame)
        for k, light in enumerate(s.lamps):
            self.level(f'Lamp{k:02d}', float(light) * lights)
        for k, light in enumerate(s.bumper):
            self.level(f'BumperGlow{k + 1}', float(light))
        for k, light in enumerate(s.sling):
            self.level(f'SlingGlow{k + 1}', float(light))
        self.level('BlastGlow', max(0., float(s.blast) - .15) * .30)
        odd = s.now % .5 < .25
        self.level('Bulbs1', lights * (.25 if odd else 1)), self.level('Bulbs2', lights * (1 if odd else .25))
        for item in self.nodes['Cabinet'].children:
            item.color = (lights, lights, lights, 1)
        self.display(s, lights)
        self.fire(s, eye, frame)
        self.act(s)
        shake = float(s.quake) * .010
        home = Vector(SCENE['field'])
        self.move(self.field, Matrix.Translation(home + Vector((shake * sin(s.now * 71), 0, .7 * shake * sin(s.now * 93)))) @ Matrix.Rotation(SCENE['slope'], 4, 'X'), frame)

    def door(self, opened, frame):
        turn, sink = 4.2 * opened, -.140 * max(0., opened - .25) / .75
        middle = Vector((.3575, 1.006, .064))
        roll = Matrix.Rotation(-turn, 4, 'Y')
        self.move(self.nodes['VaultDisc'], Matrix.Translation((.3575, 1.004, .064 + sink)) @ roll, frame)
        holder, home = self.movers['VaultDoor']
        self.move(holder, Matrix.Translation(middle + Vector((0, 0, sink))) @ roll @ Matrix.Translation(-middle) @ home, frame)

    def launch(self, s, frame):
        t = float(s.rocket)
        up = 0 if t < .6 else .55 * (t - .6) ** 2
        if t > 5.5:
            self.mini('Rocket', scale=max(.001, min(1., (t - 5.5) / 1.2)), frame=frame)
        else:
            self.mini('Rocket', (.0008 * sin(s.now * 90) if 0 < t < 2 else 0, 0, up), scale=.001 if up > 2.2 else 1, frame=frame)

    def display(self, s, lights):
        def write(name, count, text):
            text = text.strip().center(count)[:count]
            for k in range(count):
                cell = self.cells[f'{name}{k:02d}']
                cell.data = self.letters[f'{name}{k:02d}'][max(0, SCENE['letters'].find(text[k].upper()))]
                cell.color = (lights,) * 3 + (1,)
                cell.hide_render = lights <= .02 or bool(s.picture)
        write('Line', 16, s.line)
        write('Score', 12, f'{int(s.score):,}')
        for k in range(1, 9):
            self.level(f'Screen{k}', lights if k == s.picture else 0)

    def fire(self, s, eye, frame):
        used = {'Fire': 0, 'Smoke': 0, 'Flash': 0}
        counts, names = {'Fire': 14, 'Smoke': 16, 'Flash': 8}, ('Fire', 'Smoke', 'Flash')
        for kind, x, y, z, wide in s.puffs:
            if kind < 0:
                continue
            name = names[int(kind)]
            if used[name] >= counts[name]:
                continue
            node = f'{name}{used[name]:02d}'
            used[name] += 1
            way = eye - Vector((x, y, z))
            self.level(node, {'Fire': 1.2, 'Smoke': .10, 'Flash': 2.}[name])
            self.nodes[node].matrix_local = placed((x, y, z), atan2(way.x, -way.y), -atan2(way.z, sqrt(way.x ** 2 + way.y ** 2)), float(wide))
        for name, count in counts.items():
            for k in range(used[name], count):
                self.level(f'{name}{k:02d}', 0)

    def act(self, s):
        """Bends everybody's bones. The clothes follow by the weights that the game gave them."""
        def rigid(numbers):
            x, y, z, at = numbers.reshape(4, 3)
            return np.stack([x, y, z], 1), at
        for (slot, role), (holder, soft, clothes) in self.people.items():
            actor = s.actors[slot]
            seen = int(actor[1]) != 0 and int(actor[0]) == role
            for item, *_ in soft:
                item.hide_render = item.hide_viewport = not seen
            if not seen:
                continue
            size = PERSON * clothes['size']
            turn, at = rigid(actor[5:17])
            whole = Matrix(np.vstack([np.c_[turn * size, at * size + actor[2:5]], (0, 0, 0, 1)]).tolist())
            holder.matrix_local = whole
            bones = [rigid(actor[17 + 12 * k:29 + 12 * k]) for k in range(BONES)]
            gun_turn, gun_at = rigid(actor[17 + 12 * BONES:])
            down = int(actor[1]) in (4, 5, 6)
            for item, points, weights, kind in soft:
                if kind == 'gun':
                    item.hide_render = item.hide_viewport = down
                    new = points @ gun_turn.T + gun_at
                elif weights is not None:
                    new = sum(weights[:, k:k + 1] * (points @ r.T + p) for k, (r, p) in enumerate(bones) if weights[:, k].any())
                elif kind == 'hat':
                    r, p = bones[4]
                    new = (points + (0, .4, 112.8)) @ r.T + p
                else:
                    new = points
                item.data.vertices.foreach_set('co', np.asarray(new, 'f4').ravel())
                item.data.update()


# ------------------------------------------------------------------ the room and its light


def saloon():
    for item in SCENE['saloon']:
        if 'nvsign02' in item['model']:                         # stains: the game lays them on a wall, here they would hang in the air
            continue
        rx, ry, rz = item['turn']
        matrix = Matrix.Translation(item['at']) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(item['scale'], 4)
        holder = thing(item['name'], None, None, matrix)
        for mesh in meshes_of(item['model']):
            thing(mesh.name, mesh, holder)


def lamp(kind, at, colour, watts, size=.1, aim=None, seen=False, parent=None, high=None):
    light = bpy.data.lights.new('light', kind)
    light.color, light.energy = colour, watts
    if kind == 'AREA':
        light.size = size
        if high:
            light.shape, light.size_y = 'RECTANGLE', high
    else:
        light.shadow_soft_size = size
    item = thing('light', light, parent, Matrix.Translation(at))
    if aim is not None:
        item.rotation_quaternion = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y')
    item.visible_camera = item.visible_glossy = seen
    return item


def glass(front, back):
    """The pane above the playfield. Light passes; bright things mirror in it faintly."""
    half = WIDTH / 2
    shape = dict(v=np.array([(-half, front[0], front[1]), (half, front[0], front[1]), (half, back[0], back[1]), (-half, back[0], back[1])], 'f4'), t=np.array([(0, 1, 2), (0, 2, 3)]), uv=np.zeros((4, 2)))
    material, tree, out = nodes_of('glass')
    clear, mirror, edge, mix = (tree.nodes.new(f'ShaderNode{n}') for n in ('BsdfTransparent', 'BsdfGlossy', 'Fresnel', 'MixShader'))
    mirror.inputs['Roughness'].default_value = 0
    edge.inputs[0].default_value = 1.35
    tree.links.new(edge.outputs[0], mix.inputs[0]), tree.links.new(clear.outputs[0], mix.inputs[1]), tree.links.new(mirror.outputs[0], mix.inputs[2]), tree.links.new(mix.outputs[0], out.inputs[0])
    pane = thing('Glass', mesh_of('glass', shape, material))
    pane.visible_shadow = pane.visible_diffuse = False
    return pane


def light_everything():
    """The saloon's own lamps, brighter than they are in the game, and hidden lights that keep the machine readable."""
    for light in SCENE['lights']:
        if light['at'][0] > -5 and abs(light['at'][1]) < 12:
            lamp('POINT', light['at'], (1., .76, .50), 85, .12)
    lamp('AREA', (1.9, -2.6, 2.9), (1., .78, .56), 55, 1.2, (0, .3, .8))
    lamp('AREA', (2.2, 1.4, 2.6), (.62, .60, 1.), 30, .9, (.2, .6, .7))
    # Along both sides, just under the glass, out of sight: what lights a playfield.
    for side in (-1, 1):
        for y in (.30, .72, 1.14):
            at = on_field(WIDTH / 2 + side * (WIDTH / 2 - .012), y, .085 + .125 * y)
            lamp('AREA', at, (1., .90, .76), 1.5, .38, on_field(WIDTH / 2, y, 0), high=.02)
    lamp('AREA', on_field(WIDTH / 2, 1.30, .27), (.78, .50, 1.), 1.2, .6, on_field(WIDTH / 2, 1.50, .05), high=.04)
    lamp('AREA', on_field(WIDTH / 2, .06, .10), (1., .80, .58), .9, .6, on_field(WIDTH / 2, .35, .02), high=.02)
    lamp('AREA', on_field(SCENE['shooter'], .05, .085), (1., .86, .66), .10, .03, on_field(SCENE['shooter'], .13, .01))


def world():
    sky = bpy.data.worlds.new('night')
    sky.use_nodes = True
    sky.node_tree.nodes['Background'].inputs[0].default_value = (.02, .025, .05, 1)
    sky.node_tree.nodes['Background'].inputs[1].default_value = .6
    bpy.context.scene.world = sky


def prepare(samples, size=(1920, 1080)):
    scene = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    cycles = bpy.context.preferences.addons['cycles'].preferences
    cycles.compute_device_type = 'OPTIX'
    cycles.get_devices()
    for device in cycles.devices:
        device.use = device.type == 'OPTIX'
    scene.render.engine = 'CYCLES'
    settings = scene.cycles
    settings.device, settings.samples, settings.use_adaptive_sampling, settings.adaptive_threshold = 'GPU', samples, True, .012
    settings.use_denoising, settings.denoiser, settings.denoising_input_passes = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL'
    settings.denoising_use_gpu = True
    settings.max_bounces, settings.diffuse_bounces, settings.glossy_bounces, settings.transparent_max_bounces = 8, 3, 4, 24
    settings.sample_clamp_indirect, settings.caustics_reflective, settings.caustics_refractive = 3., False, False
    settings.use_animated_seed = True
    render = scene.render
    render.use_persistent_data = True
    render.resolution_x, render.resolution_y, render.resolution_percentage, render.fps = *size, 100, FPS
    render.use_motion_blur, render.motion_blur_shutter = True, .45
    render.image_settings.file_format, render.image_settings.compression = 'PNG', 15
    scene.view_settings.view_transform, scene.view_settings.look = 'Khronos PBR Neutral', 'None'
    scene.view_settings.exposure = .35
