bl_info = {
    "name": "SDFX SDF Renderer",
    "author": "SDFX Team",
    "version": (0, 1, 0),
    "blender": (3, 6, 0),
    "location": "Render Engine",
    "description": "GPU-first SDF renderer (MVP scaffolding)",
    "warning": "MVP stub",
    "category": "Render",
}

if 'bpy' in locals():
    import importlib
    importlib.reload(engine)
    importlib.reload(depsgraph_sync)
    importlib.reload(properties)
    importlib.reload(panels)
    importlib.reload(aovs)
    importlib.reload(operators)
else:
    from . import engine
    from . import depsgraph_sync
    from . import properties
    from . import panels
    from . import aovs
    from . import operators

import bpy

classes = (
    engine.SDFXRenderEngine,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    if hasattr(properties, 'register'): properties.register()
    if hasattr(panels, 'register'): panels.register()
    if hasattr(aovs, 'register'): aovs.register()
    if hasattr(operators, 'register'): operators.register()


def unregister():
    if hasattr(operators, 'unregister'): operators.unregister()
    if hasattr(aovs, 'unregister'): aovs.unregister()
    if hasattr(panels, 'unregister'): panels.unregister()
    if hasattr(properties, 'unregister'): properties.unregister()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
