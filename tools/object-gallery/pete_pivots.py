"""Blender background script: write Easy Pete's rest pivots for the gallery converter."""
import bpy, json, sys
json.dump({o.name.removeprefix('FCEP_'): list(o.matrix_world.translation) for o in bpy.data.objects if o.type == 'EMPTY'}, open(sys.argv[-1], 'w'))
