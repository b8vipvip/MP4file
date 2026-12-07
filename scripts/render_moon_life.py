#!/usr/bin/env python3
"""Procedurally build and render a five-second lunar settlement short.

Run with:
  blender --background --factory-startup --python scripts/render_moon_life.py

No external models, textures, fonts or network downloads are required.
"""
import math
import os
import random

import bpy
from mathutils import Vector

SEED = 20261207
FPS = 24
FRAME_START = 1
FRAME_END = 120
WIDTH = 1920
HEIGHT = 1080


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def set_input(node, names, value):
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            socket.default_value = value
            return True
    return False


def make_material(name, color, metallic=0.0, roughness=0.5, transmission=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    set_input(shader, ["Base Color"], (*color, 1.0))
    set_input(shader, ["Metallic"], metallic)
    set_input(shader, ["Roughness"], roughness)
    set_input(shader, ["Transmission", "Transmission Weight"], transmission)
    return material


def make_emission(name, color, strength=1.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1.0)
    emission.inputs["Strength"].default_value = strength
    material.node_tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return material


def add_uv_sphere(name, location, scale, material, segments=32, rings=20, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_cube(name, location, scale, material, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        modifier = obj.modifiers.new("Soft machined edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_cylinder(name, location, radius, depth, material, vertices=48, rotation=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_between(name, start, end, radius, material, parent=None, vertices=20):
    start_v = Vector(start)
    end_v = Vector(end)
    direction = end_v - start_v
    obj = add_cylinder(name, (start_v + end_v) * 0.5, radius, direction.length, material, vertices=vertices, parent=parent)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    return obj


def add_torus(name, location, major_radius, minor_radius, material, rotation=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64,
        minor_segments=12,
        location=location,
        major_radius=major_radius,
        minor_radius=minor_radius,
        rotation=rotation,
    )
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def add_poly_curve(name, points, material, bevel=0.025):
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 2
    curve.bevel_depth = bevel
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coordinate in zip(spline.points, points):
        point.co = (*coordinate, 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def create_ground_material():
    material = make_material("Lunar regolith | fine dust", (0.22, 0.235, 0.25), roughness=0.94)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.78
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.105, 0.115, 0.13, 1)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.36, 0.37, 0.39, 1)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.12
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def create_earth_material():
    material = make_material("Earth | oceans and continents", (0.025, 0.12, 0.34), roughness=0.48)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.15
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.68
    ramp = nodes.new("ShaderNodeValToRGB")
    colors = [
        (0.28, (0.008, 0.025, 0.12, 1)),
        (0.48, (0.015, 0.11, 0.32, 1)),
        (0.56, (0.035, 0.27, 0.15, 1)),
        (0.69, (0.24, 0.32, 0.16, 1)),
        (0.77, (0.72, 0.76, 0.8, 1)),
    ]
    first = ramp.color_ramp.elements[0]
    first.position, first.color = colors[0]
    second = ramp.color_ramp.elements[1]
    second.position, second.color = colors[1]
    for position, color in colors[2:]:
        element = ramp.color_ramp.elements.new(position)
        element.color = color
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.045
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def create_crater(x, y, radius, ground_material, index):
    segments = 48
    ring_radii = [0.16, 0.42, 0.72, 0.94, 1.12]
    ring_heights = [-0.315, -0.30, -0.235, -0.16, -0.29]
    vertices = [(x, y, -0.315)]
    for ring_radius, height in zip(ring_radii, ring_heights):
        for segment in range(segments):
            angle = 2.0 * math.pi * segment / segments
            irregular = 1.0 + 0.035 * math.sin(angle * 5 + index) + 0.02 * math.cos(angle * 9 - index)
            vertices.append((
                x + radius * ring_radius * irregular * math.cos(angle),
                y + radius * ring_radius * irregular * math.sin(angle),
                height + 0.012 * math.sin(angle * 4 + index),
            ))
    faces = []
    for segment in range(segments):
        faces.append((0, 1 + segment, 1 + (segment + 1) % segments))
    for ring in range(len(ring_radii) - 1):
        inner = 1 + ring * segments
        outer = inner + segments
        for segment in range(segments):
            a = inner + segment
            b = inner + (segment + 1) % segments
            c = outer + (segment + 1) % segments
            d = outer + segment
            faces.append((a, d, c, b))
    mesh = bpy.data.meshes.new("Crater mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(ground_material)
    mesh.update()
    obj = bpy.data.objects.new("Crater %02d" % index, mesh)
    bpy.context.collection.objects.link(obj)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return obj


def create_moon_environment(materials):
    ground = add_cube("Moon surface", (0, 5, -0.48), (180, 180, 0.3), materials["ground"], bevel=0.0)
    for index, (x, y, radius) in enumerate([
        (-8, -3, 2.2), (-4, 11, 1.8), (8, 12, 2.8), (12, -4, 2.0),
        (-12, 20, 3.2), (3, 22, 1.6), (15, 18, 1.7), (-16, 1, 1.5),
    ], start=1):
        create_crater(x, y, radius, materials["ground"], index)
    random.seed(SEED)
    for index in range(105):
        x = random.uniform(-25, 25)
        y = random.uniform(-15, 32)
        if abs(x) < 3.2 and 3 < y < 11:
            continue
        size = random.uniform(0.08, 0.42)
        rock = add_uv_sphere(
            "Lunar rock %03d" % index,
            (x, y, -0.23 + size * 0.28),
            (size * 1.2, size, size * random.uniform(0.45, 0.9)),
            materials["rock"],
            segments=10,
            rings=6,
        )
        rock.rotation_euler = (random.random(), random.random(), random.random() * math.tau)
    return ground


def create_habitat(materials):
    # Main pressurized dome and its machined foundation.
    add_cylinder("Habitat foundation", (0, 7, 0.02), 2.45, 0.48, materials["white"], vertices=64)
    add_cylinder("Foundation lower shadow ring", (0, 7, -0.24), 2.52, 0.12, materials["metal"], vertices=64)
    dome = add_uv_sphere("Main transparent habitat dome", (0, 7, 1.15), (2.18, 2.18, 1.72), materials["glass"], 64, 40)
    dome.modifiers.new("Dome smooth normals", "WEIGHTED_NORMAL")

    frame_material = materials["metal"]
    for z in (0.72, 1.12, 1.52, 1.88):
        normalized = (z - 1.15) / 1.72
        ring_radius = 2.18 * math.sqrt(max(0.12, 1.0 - normalized * normalized))
        add_torus("Dome horizontal pressure rib", (0, 7, z), ring_radius, 0.035, frame_material)
    for azimuth in (0, math.pi / 4, math.pi / 2, 3 * math.pi / 4, math.pi, 5 * math.pi / 4, 3 * math.pi / 2, 7 * math.pi / 4):
        points = []
        for step in range(33):
            phi = -math.pi / 2 + math.pi * step / 32
            points.append((
                2.18 * math.cos(phi) * math.cos(azimuth),
                7 + 2.18 * math.cos(phi) * math.sin(azimuth),
                1.15 + 1.72 * math.sin(phi),
            ))
        add_poly_curve("Dome meridian support", points, frame_material, bevel=0.028)

    # Airlock and two connected habitation modules.
    add_cylinder("Airlock module", (2.75, 7.0, 0.52), 0.62, 1.35, materials["white"], rotation=(math.pi / 2, 0, 0))
    add_cylinder("Airlock end cap", (2.75, 6.30, 0.52), 0.52, 0.12, materials["metal"], rotation=(math.pi / 2, 0, 0))
    add_cube("Connecting corridor", (1.95, 7.0, 0.48), (1.1, 0.68, 0.55), materials["white"], bevel=0.12)
    add_cube("Observation window", (2.76, 6.91, 0.72), (0.46, 0.045, 0.32), materials["glass"], bevel=0.04)

    # Solar panel arrays with thin grid rails.
    for side in (-1, 1):
        center_x = side * 4.35
        panel = add_cube("Solar array panel", (center_x, 7.35, 1.0), (2.6, 1.65, 0.09), materials["solar"], bevel=0.035)
        panel.rotation_euler[1] = side * -0.10
        for offset in (-0.78, -0.39, 0, 0.39, 0.78):
            rail = add_cube("Solar cell divider", (center_x, 7.35 + offset, 1.055), (2.52, 0.018, 0.018), materials["solar_line"])
        for offset in (-0.86, -0.43, 0, 0.43, 0.86):
            rail = add_cube("Solar cell divider", (center_x + offset, 7.35, 1.055), (0.018, 1.58, 0.018), materials["solar_line"])
        add_between("Solar array support", (center_x, 7.35, 0.15), (center_x, 7.35, 0.95), 0.055, materials["metal"])

    # Communications mast and dish.
    add_cylinder("Communications mast", (-2.8, 8.1, 1.0), 0.055, 2.0, materials["metal"])
    dish = add_uv_sphere("Communications dish", (-2.8, 8.1, 2.0), (0.62, 0.12, 0.62), materials["white"], 32, 20)
    dish.rotation_euler[1] = -0.45
    add_between("Dish feed arm", (-2.8, 8.1, 1.85), (-2.8, 7.95, 2.25), 0.025, materials["metal"])

    # Small service rover gives the settlement a sense of scale.
    add_cube("Lunar rover chassis", (-4.2, 3.9, 0.30), (1.45, 0.92, 0.36), materials["white"], bevel=0.12)
    add_cube("Rover instrument deck", (-4.2, 3.9, 0.58), (0.78, 0.62, 0.22), materials["metal"], bevel=0.06)
    for wheel_x in (-4.78, -3.62):
        for wheel_y in (3.48, 4.32):
            add_cylinder("Rover wheel", (wheel_x, wheel_y, 0.20), 0.28, 0.16, materials["rubber"], vertices=24, rotation=(math.pi / 2, 0, 0))
    add_between("Rover antenna", (-4.2, 3.9, 0.65), (-4.2, 3.9, 1.15), 0.018, materials["metal"])


def create_astronaut(materials):
    root = bpy.data.objects.new("Astronaut motion root", None)
    bpy.context.collection.objects.link(root)
    root.empty_display_type = "SPHERE"
    root.empty_display_size = 0.25

    suit = materials["suit"]
    joint = materials["metal"]
    add_uv_sphere("Astronaut torso", (0, 0, 1.34), (0.43, 0.30, 0.61), suit, parent=root)
    add_cube("Life support backpack", (0, 0.30, 1.48), (0.58, 0.35, 0.78), materials["white"], bevel=0.10, parent=root)
    add_cube("Backpack status panel", (0, 0.49, 1.50), (0.30, 0.025, 0.34), materials["solar"], bevel=0.025, parent=root)

    add_uv_sphere("Astronaut helmet", (0, -0.035, 2.12), (0.43, 0.39, 0.43), materials["white"], parent=root)
    add_uv_sphere("Gold helmet visor", (0, -0.365, 2.13), (0.305, 0.075, 0.265), materials["visor"], parent=root)
    add_torus("Helmet neck seal", (0, -0.015, 1.78), 0.31, 0.055, joint, parent=root)

    # Chest control panel and suit details.
    add_cube("Chest control unit", (0, -0.302, 1.43), (0.32, 0.055, 0.28), materials["metal"], bevel=0.045, parent=root)
    add_cube("Chest display", (0, -0.337, 1.45), (0.19, 0.012, 0.12), materials["solar"], bevel=0.018, parent=root)

    # Arms: slightly asymmetric pose for a natural EVA stance.
    for side in (-1, 1):
        shoulder = (side * 0.39, 0.0, 1.62)
        elbow = (side * 0.60, -0.08, 1.23 if side < 0 else 1.30)
        hand = (side * 0.57, -0.24, 0.99 if side < 0 else 1.08)
        add_uv_sphere("Shoulder joint", shoulder, (0.18, 0.18, 0.18), suit, parent=root)
        add_between("Upper suit arm", shoulder, elbow, 0.135, suit, parent=root)
        add_uv_sphere("Elbow joint", elbow, (0.14, 0.14, 0.14), joint, parent=root)
        add_between("Lower suit arm", elbow, hand, 0.115, suit, parent=root)
        add_uv_sphere("EVA glove", hand, (0.14, 0.13, 0.16), materials["white"], parent=root)

    # Legs and broad boots; the offset feet imply a slow walking stride.
    for side, foot_x, foot_y in ((-1, -0.22, -0.20), (1, 0.24, 0.15)):
        hip = (side * 0.19, 0.0, 0.91)
        knee = (foot_x * 0.85, foot_y, 0.50)
        ankle = (foot_x, foot_y - 0.02, 0.19)
        add_uv_sphere("Hip joint", hip, (0.18, 0.18, 0.18), joint, parent=root)
        add_between("Upper suit leg", hip, knee, 0.16, suit, parent=root)
        add_uv_sphere("Knee pad", knee, (0.17, 0.17, 0.17), materials["white"], parent=root)
        add_between("Lower suit leg", knee, ankle, 0.135, suit, parent=root)
        add_cube("Astronaut boot", (foot_x, foot_y - 0.10, 0.12), (0.32, 0.48, 0.22), materials["white"], bevel=0.07, parent=root)

    # Subtle suit lamps.
    for side in (-1, 1):
        add_uv_sphere("Helmet side lamp", (side * 0.39, -0.04, 2.12), (0.055, 0.055, 0.055), materials["lamp"], parent=root)

    root.location = (4.4, 1.2, 0.0)
    for frame, location in (
        (73, (4.55, 1.2, 0.0)),
        (96, (4.18, 1.2, 0.035)),
        (120, (3.92, 1.2, 0.0)),
    ):
        root.location = location
        root.keyframe_insert(data_path="location", frame=frame)
    return root


def create_earth_and_stars(materials):
    earth = add_uv_sphere("Earth in the lunar sky", (-6.6, 18.0, 10.4), (2.15, 2.15, 2.15), materials["earth"], segments=64, rings=40)
    earth.rotation_euler = (math.radians(18), math.radians(-12), math.radians(28))
    earth.keyframe_insert(data_path="rotation_euler", frame=1)
    earth.rotation_euler[2] += math.radians(2.0)
    earth.keyframe_insert(data_path="rotation_euler", frame=120)

    random.seed(SEED + 1)
    star_material = materials["star"]
    for index in range(160):
        x = random.uniform(-65, 65)
        y = random.uniform(28, 75)
        z = random.uniform(4, 48)
        size = random.uniform(0.018, 0.045)
        add_uv_sphere("Distant star %03d" % index, (x, y, z), (size, size, size), star_material, segments=8, rings=6)


def add_light(name, light_type, location, energy, color, target=None, size=5.0):
    bpy.ops.object.light_add(type=light_type, location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = color
    if light_type == "AREA":
        light.data.shape = "DISK"
        light.data.size = size
    if target is not None:
        direction = Vector(target) - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light


def aim_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def create_camera(name, lens, frames):
    camera_data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, camera_data)
    bpy.context.collection.objects.link(camera)
    camera.data.lens = lens
    camera.data.dof.use_dof = False
    for frame, location, target in frames:
        camera.location = location
        aim_camera(camera, target)
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
    return camera


def configure_scene():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version >= (4, 0, 0) else "BLENDER_EEVEE"
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.use_file_extension = True
    scene.render.image_settings.compression = 10
    scene.render.filepath = os.path.abspath(os.path.join("output", "frames", "frame_"))

    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "taa_samples"):
            scene.eevee.taa_samples = 32

    scene.world.color = (0.001, 0.002, 0.006)
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.0015, 0.003, 0.012, 1.0)
    background.inputs["Strength"].default_value = 0.18

    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass

    # A restrained glow gives the habitat lamps and Earth a cinematic highlight.
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    render_layers = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.4
    composite = tree.nodes.new("CompositorNodeComposite")
    tree.links.new(render_layers.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], composite.inputs["Image"])
    return scene


def build():
    reset_scene()
    os.makedirs(os.path.join("output", "frames"), exist_ok=True)

    materials = {
        "ground": create_ground_material(),
        "rock": make_material("Basalt rocks", (0.12, 0.13, 0.145), roughness=0.98),
        "white": make_material("Habitat ceramic white", (0.72, 0.78, 0.83), metallic=0.28, roughness=0.32),
        "metal": make_material("Titanium structure", (0.30, 0.38, 0.46), metallic=0.82, roughness=0.28),
        "glass": make_material("Habitat blue glass", (0.11, 0.30, 0.40), metallic=0.24, roughness=0.18, transmission=0.18),
        "solar": make_material("Deep blue photovoltaic cells", (0.012, 0.045, 0.13), metallic=0.52, roughness=0.28),
        "solar_line": make_material("Solar cell silver traces", (0.40, 0.55, 0.68), metallic=0.78, roughness=0.26),
        "rubber": make_material("Rover wheel rubber", (0.025, 0.03, 0.035), roughness=0.96),
        "suit": make_material("Astronaut EVA suit", (0.82, 0.86, 0.88), metallic=0.12, roughness=0.48),
        "visor": make_material("Gold reflective visor", (0.72, 0.36, 0.08), metallic=0.82, roughness=0.19),
        "lamp": make_emission("Suit indicator lights", (0.18, 0.72, 1.0), 2.4),
        "star": make_emission("Distant star light", (0.58, 0.72, 1.0), 1.6),
        "earth": create_earth_material(),
    }

    create_moon_environment(materials)
    create_habitat(materials)
    create_astronaut(materials)
    create_earth_and_stars(materials)

    add_light("Sunlight from upper left", "SUN", (8, -10, 18), 2.6, (0.82, 0.88, 1.0), target=(-2, 5, 0), size=0.1)
    add_light("Soft habitat fill", "AREA", (1, -5, 8), 1050, (0.42, 0.62, 1.0), target=(0, 7, 1), size=9.0)
    add_light("Warm astronaut rim", "AREA", (8, 3, 5), 680, (1.0, 0.66, 0.36), target=(4, 1, 1), size=5.0)
    add_light("Habitat interior glow", "AREA", (0, 7, 2.4), 180, (0.24, 0.58, 1.0), target=(0, 5, 0), size=3.0)

    scene = configure_scene()
    wide = create_camera("Camera 01 | Lunar establishing shot", 48, [
        (1, (15.5, -26.0, 13.0), (0.0, 7.0, 1.3)),
        (36, (13.8, -23.5, 11.7), (0.0, 7.0, 1.25)),
    ])
    medium = create_camera("Camera 02 | Habitat approach", 52, [
        (37, (10.0, -17.0, 7.5), (0.0, 7.0, 1.25)),
        (72, (8.6, -14.5, 6.6), (0.0, 7.0, 1.25)),
    ])
    hero = create_camera("Camera 03 | Astronaut on the Moon", 42, [
        (73, (10.0, -10.0, 5.4), (3.8, 1.3, 1.35)),
        (120, (8.4, -8.6, 4.8), (3.8, 1.3, 1.35)),
    ])

    scene.camera = wide
    for frame, camera, label in (
        (1, wide, "01 — Moon and Earth"),
        (37, medium, "02 — Lunar habitat"),
        (73, hero, "03 — Astronaut"),
    ):
        marker = scene.timeline_markers.new(label, frame=frame)
        marker.camera = camera

    scene.frame_set(FRAME_START)
    bpy.context.view_layer.objects.active = None
    return scene


def main():
    scene = build()
    output_dir = os.path.abspath(os.path.join("output", "frames"))
    os.makedirs(output_dir, exist_ok=True)
    scene.render.filepath = os.path.join(output_dir, "frame_")
    print("Rendering Moon Life: %d frames at %d x %d, %d FPS" % (FRAME_END, WIDTH, HEIGHT, FPS))
    bpy.ops.render.render(animation=True)
    print("Render complete: %s" % output_dir)


if __name__ == "__main__":
    main()
