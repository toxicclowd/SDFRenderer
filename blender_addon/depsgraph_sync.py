# Stub for depsgraph sync
try:
    import bpy  # noqa: F401
    import json
except Exception:
    bpy = None


def build_scene_desc(depsgraph):
    # Return a minimal JSON-serializable dict
    return {
        "camera": {},
        "objects": [],
        "materials": [],
        "lights": [],
        "environment": {},
    }


def diff_and_upload(scene_desc, core):
    # No-op in scaffold
    pass
