# Stub AOV registration
try:
    import bpy
except Exception:
    bpy = None


def register_passes(engine, view_layer):
    if not bpy:
        return
    # In scaffold, no passes beyond Combined
    pass
