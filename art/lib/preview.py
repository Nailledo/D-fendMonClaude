"""Planches de contrôle rendues par Cycles : face, trois quarts, profil, dos et vue du jeu."""
import bpy
import math
import os
import numpy as np


def _mat():
    m = bpy.data.materials.new('apercu')
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    c = nt.nodes.new('ShaderNodeVertexColor'); c.layer_name = 'Color'
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = '_MAT'
    s = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(a.outputs['Vector'], s.inputs[0])
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value = 0.75; r.inputs[4].default_value = 0.22
    nt.links.new(s.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    nt.links.new(c.outputs[0], b.inputs['Base Color']); nt.links.new(c.outputs[0], b.inputs['Emission Color'])
    nt.links.new(s.outputs[1], b.inputs['Emission Strength'])
    return m


def planche(ob, m, path, h, vues=((0, 8), (38, 14), (90, 8), (180, 12), (25, 50)), px=400):
    if os.environ.get('VUES'): vues = [tuple(map(float, v.split(','))) for v in os.environ['VUES'].split(';')]; px = int(os.environ.get('PX', 800))
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('ECH', 12)); sc.cycles.use_denoising = False
    sc.view_settings.view_transform = 'Standard'
    ob.data.materials.clear(); ob.data.materials.append(_mat())
    larg = float(np.abs(m['v'][:, [0, 2]]).max()) * 2
    ech = max(h, larg) * 1.06
    pas = max(larg * 1.12, ech * 0.72)
    # plusieurs copies côte à côte, tournées, vues par une même caméra orthographique
    ob.hide_render = True
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = pas * len(vues)
    cam.location = (pas * (len(vues) - 1) / 2, -20, h / 2); cam.rotation_euler = (math.pi / 2, 0, 0)
    for i, (yaw, pitch) in enumerate(vues):
        piv = bpy.data.objects.new('p', None); sc.collection.objects.link(piv)
        piv.location = (i * pas, 0, h / 2); piv.rotation_euler = (math.radians(pitch), 0, 0)
        o = bpy.data.objects.new('o', ob.data); sc.collection.objects.link(o)
        o.parent = piv; o.location = (0, 0, -h / 2); o.rotation_euler = (0, 0, math.radians(yaw))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.78, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
    for rot, e, col in (((50, 0, 35), 3.0, (1, 0.94, 0.84)), ((60, 0, -140), 1.4, (0.7, 0.85, 1))):
        l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(l)
        l.data.energy = e; l.data.color = col; l.data.angle = 0.3; l.rotation_euler = [math.radians(x) for x in rot]
    sc.render.resolution_x = px * len(vues); sc.render.resolution_y = int(px * ech * 1.12 / pas)
    sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
