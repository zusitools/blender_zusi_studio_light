bl_info = {
    "name": "Zusi-Lichtberechnung",
    "author": "Johannes",
    "version": (0, 0, 1),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Zusi",
    "description": "Beleuchtung in der 3D-Ansicht ähnlich wie Zusi",
    "category": "3D View",
}

import math

import bpy
from bpy.props import FloatProperty

from .zusi_lighting import (
    calculate_lighting,
    workbench_diffuse_color,
    workbench_direction,
)


def _view3d_spaces():
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    yield space


def _apply_viewport_modes():
    for space in _view3d_spaces():
        space.shading.light = "STUDIO"
        space.shading.use_world_space_lighting = True
        space.shading.show_specular_highlight = False
        space.shading.show_shadows = False
        space.shading.show_cavity = False


def _apply_passthrough_color_management():
    for scene in bpy.data.scenes:
        settings = scene.view_settings
        scene.display_settings.display_device = "None"
        settings.view_transform = "Standard"
        settings.look = "None"
        settings.exposure = 0.0
        settings.gamma = 1.0
        settings.use_curve_mapping = False


def _values_match(actual, expected):
    return len(actual) == len(expected) and all(
        math.isclose(a, b, rel_tol=0.0, abs_tol=1e-6) for a, b in zip(actual, expected)
    )


def _workbench_direction(direction):
    scene = bpy.context.scene
    rotate_z = scene is not None and scene.get("zusi_coordinate_system") == 0  # Vehicle
    return workbench_direction(direction, rotate_z=rotate_z)


def _lighting_matches(hour, season):
    system = bpy.context.preferences.system
    lights = system.solid_lights
    spaces = list(_view3d_spaces())
    scenes = list(bpy.data.scenes)
    if not lights or not spaces or not scenes or not system.use_studio_light_edit:
        return False

    result = calculate_lighting(hour, season)
    if not _values_match(system.light_ambient, result.ambient_color):
        return False

    expected_direction = _workbench_direction(result.direction)
    expected_diffuse = workbench_diffuse_color(result.diffuse_color)
    for index, light in enumerate(lights):
        if light.use != (index == 0):
            return False
        if index == 0 and (
            not _values_match(light.direction, expected_direction)
            or not math.isclose(light.smooth, 0.0, rel_tol=0.0, abs_tol=1e-6)
            or not _values_match(light.diffuse_color, expected_diffuse)
            or not _values_match(light.specular_color, (0.0, 0.0, 0.0))
        ):
            return False

    for space in spaces:
        shading = space.shading
        if (
            shading.light != "STUDIO"
            or not shading.use_world_space_lighting
            or shading.show_specular_highlight
            or shading.show_shadows
            or shading.show_cavity
        ):
            return False

    for scene in scenes:
        settings = scene.view_settings
        if (
            scene.display_settings.display_device != "None"
            or settings.view_transform != "Standard"
            or settings.look != "None"
            or not math.isclose(settings.exposure, 0.0, rel_tol=0.0, abs_tol=1e-6)
            or not math.isclose(settings.gamma, 1.0, rel_tol=0.0, abs_tol=1e-6)
            or settings.use_curve_mapping
        ):
            return False
    return True


def _images_with_non_raw_colorspace():
    return [
        image for image in bpy.data.images if image.colorspace_settings.name != "Raw"
    ]


def _apply_lighting(hour, season):
    result = calculate_lighting(hour, season)

    _apply_passthrough_color_management()

    system = bpy.context.preferences.system
    if not system.solid_lights:
        raise RuntimeError("Blender exposes no solid-shading lights to configure")
    system.use_studio_light_edit = True
    system.light_ambient = result.ambient_color
    for index, light in enumerate(system.solid_lights):
        light.use = index == 0
        if index == 0:
            light.direction = _workbench_direction(result.direction)
            light.smooth = 0.0
            light.diffuse_color = workbench_diffuse_color(result.diffuse_color)
            light.specular_color = (0.0, 0.0, 0.0)
    _apply_viewport_modes()


def _update_lighting(self, _context):
    _apply_lighting(self.zusi_hour, self.zusi_season)


class ZUSI_OT_apply_studio_lighting(bpy.types.Operator):
    bl_idname = "zusi.apply_studio_lighting"
    bl_label = "Zusi-Lichtberechnung anwenden"
    bl_description = (
        "Blender so einstellen, dass die Beleuchtung der in Zusi entspricht"
    )

    def execute(self, context):
        window_manager = context.window_manager
        _apply_lighting(window_manager.zusi_hour, window_manager.zusi_season)
        return {"FINISHED"}


class ZUSI_OT_set_images_to_raw(bpy.types.Operator):
    bl_idname = "zusi.set_images_to_raw"
    bl_label = "Alle auf Raw setzen"
    bl_description = "Setzt den Farbraum aller Bilder auf Raw"

    def execute(self, _context):
        images = _images_with_non_raw_colorspace()
        for image in images:
            image.colorspace_settings.name = "Raw"
        self.report({"INFO"}, f"{len(images)} Bilder auf Raw gesetzt")
        return {"FINISHED"}


class ZUSI_PT_studio_lighting(bpy.types.Panel):
    bl_label = "Zusi Studio Lighting"
    bl_idname = "ZUSI_PT_studio_lighting"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Zusi"

    def draw(self, context):
        layout = self.layout
        window_manager = context.window_manager

        active = _lighting_matches(window_manager.zusi_hour, window_manager.zusi_season)
        layout.operator(
            ZUSI_OT_apply_studio_lighting.bl_idname,
            text="Zusi-Lichtberechnung",
            depress=active,
        )
        controls = layout.column()
        controls.enabled = active
        controls.prop(window_manager, "zusi_hour", text="Stunde")
        controls.prop(window_manager, "zusi_season", text="Jahreszeit")

        if active:
            images = _images_with_non_raw_colorspace()
            if images:
                image_box = layout.box()
                image_box.label(text="Bilder mit Farbraum ≠ Raw")
                image_box.operator(ZUSI_OT_set_images_to_raw.bl_idname)
                for image in images:
                    image_box.label(
                        text=f"{image.name} ({image.colorspace_settings.name})",
                        icon="IMAGE_DATA",
                    )


CLASSES = (
    ZUSI_OT_apply_studio_lighting,
    ZUSI_OT_set_images_to_raw,
    ZUSI_PT_studio_lighting,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)

    bpy.types.WindowManager.zusi_hour = FloatProperty(
        name="Stunde",
        description="Lokale Sonnenzeit (0=1=Mitternacht)",
        subtype="FACTOR",
        default=0.5,
        min=0.0,
        max=1.0,
        update=_update_lighting,
    )
    bpy.types.WindowManager.zusi_season = FloatProperty(
        name="Jahreszeit",
        description="Jahreszeit (0=1. Januar, 1=31. Dezember)",
        subtype="FACTOR",
        default=0.25,
        min=0.0,
        max=1.0,
        update=_update_lighting,
    )


def unregister():
    del bpy.types.WindowManager.zusi_season
    del bpy.types.WindowManager.zusi_hour

    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
