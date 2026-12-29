"""keeps the jet close to the scene's zero point. Far away (up to 4.7 km here) positions are rounded to half a millimetre, which draws scratchy lines in fine shadows.
centre(c): moves the whole world by -c with one parent empty; materials that use world position get c added back, so every pattern stays where it was."""
import bpy
from mathutils import Vector
def _trees():
    for m in bpy.data.materials:
        if m.node_tree: yield m.node_tree
    for g in bpy.data.node_groups:
        if g.bl_idname == 'ShaderNodeTree': yield g
    for w in bpy.data.worlds:
        if w.node_tree: yield w.node_tree
def centre(c):
    c = Vector([round(x) for x in c]); em = bpy.data.objects.get('World shift')
    if em is None: em = bpy.data.objects.new('World shift', None); bpy.context.scene.collection.objects.link(em); em.hide_render = True
    k = 0
    for o in bpy.data.objects:
        if o.parent is None and o is not em and o.users: o.parent = em; o.matrix_parent_inverse.identity(); k += 1
    em.location = -c; p = 0
    for t in _trees():
        for n in [n for n in t.nodes if n.bl_idname == 'ShaderNodeNewGeometry']:
            L = [l for l in n.outputs['Position'].links if not l.to_node.name.startswith('World shift')]
            if not L: continue
            a = next((q for q in t.nodes if q.name.startswith('World shift') and q.inputs[0].links and q.inputs[0].links[0].from_node == n), None)
            if a is None: a = t.nodes.new('ShaderNodeVectorMath'); a.name = 'World shift'; a.operation = 'ADD'; t.links.new(n.outputs['Position'], a.inputs[0])
            for s in [l.to_socket for l in L]: t.links.new(a.outputs[0], s)
        for a in t.nodes:
            if a.name.startswith('World shift'): a.inputs[1].default_value = c; p += 1
    return k, p
