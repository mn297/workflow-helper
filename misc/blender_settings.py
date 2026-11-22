"""Blender add-on: Alt+Shift mouse navigation and three object gizmos.

Install from Edit > Preferences > Add-ons > menu > Install from Disk,
enable "Alias-style Navigation + All Transform Gizmos", and save preferences.

Blender 4.2+ (legacy single-file add-on).  Does not change the default keymap.
"""

bl_info = {
    "name": "Alias-style Navigation + All Transform Gizmos",
    "author": "OpenAI",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "Preferences > Add-ons; 3D Viewport > Gizmos",
    "description": (
        "Alt+Shift+LMB drag: orbit; Alt+Shift+RMB drag: pan; "
        "show Move, Rotate, and Scale gizmos in every loaded workspace"
    ),
    "category": "3D View",
}

import bpy
from bpy.app.handlers import persistent


# Only the items created by this add-on are removed when disabled.
_addon_keymaps = []


def enable_object_gizmos():
    """Enable the combined transform gizmos in every existing 3D View editor.

    Blender stores these properties in workspace/screen areas inside .blend files,
    so we reapply them whenever another file is opened.
    """
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type != 'VIEW_3D':
                    continue
                space.show_gizmo = True
                space.show_gizmo_context = True  # active-object gizmos
                space.show_gizmo_object_translate = True
                space.show_gizmo_object_rotate = True
                space.show_gizmo_object_scale = True


@persistent
def _after_file_load(_dummy):
    enable_object_gizmos()


def register():
    # An add-on keymap works alongside the standard Blender shortcuts.
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name='3D View', space_type='VIEW_3D')
        for operator, mouse_button in (
            ('view3d.rotate', 'LEFTMOUSE'),
            ('view3d.move', 'RIGHTMOUSE'),
        ):
            kmi = km.keymap_items.new(
                operator,
                mouse_button,
                'CLICK_DRAG',
                alt=True,
                shift=True,
            )
            _addon_keymaps.append((km, kmi))

    if _after_file_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_after_file_load)
    enable_object_gizmos()


def unregister():
    if _after_file_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_after_file_load)

    for km, kmi in _addon_keymaps:
        km.keymap_items.remove(kmi)
    _addon_keymaps.clear()
    # Existing .blend gizmo settings are intentionally left as-is when disabled.


if __name__ == '__main__':
    register()
