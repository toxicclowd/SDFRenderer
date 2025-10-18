# Minimal Blender RenderEngine with MVP viewport glue and a Python Core stub
try:
    import bpy  # type: ignore
except Exception:
    bpy = None

# Optional GPU imports (guarded so the add-on still registers even if unavailable)
try:
    import gpu  # type: ignore
    from gpu_extras.presets import draw_texture_2d  # type: ignore
    _HAS_GPU = True
except Exception:
    gpu = None  # type: ignore
    draw_texture_2d = None  # type: ignore
    _HAS_GPU = False

try:
    from . import depsgraph_sync
except Exception:
    depsgraph_sync = None


class _CoreBridgeStub:
    """Python stub mimicking C++ Core API for viewport plumbing MVP."""
    def __init__(self):
        self._w = 0
        self._h = 0
        self._accum = False
        self._pixels = []  # float32 RGBA

    def load_scene(self, scene_desc):
        return None

    def configure_viewport(self, size, vp=None, sdf=None):
        self._w, self._h = size
        self._accum = False
        self._pixels = [0.0] * (self._w * self._h * 4)

    def render_viewport_frame(self):
        if self._w <= 0 or self._h <= 0:
            return
        self._accum = True
        # Render a simple lit sphere at origin with dir light +Z
        cx = self._w * 0.5
        cy = self._h * 0.5
        r = max(1.0, min(self._w, self._h) * 0.35)
        light_dir = (0.0, 0.0, 1.0)
        for y in range(self._h):
            for x in range(self._w):
                dx = (x - cx) / r
                dy = (y - cy) / r
                dist2 = dx*dx + dy*dy
                idx = (y * self._w + x) * 4
                if dist2 <= 1.0:
                    z = (1.0 - dist2) ** 0.5
                    n = (dx, dy, z)
                    ndotl = max(0.0, n[0]*light_dir[0] + n[1]*light_dir[1] + n[2]*light_dir[2])
                    c = 0.15 + 0.85 * ndotl
                    self._pixels[idx+0] = c
                    self._pixels[idx+1] = c
                    self._pixels[idx+2] = c
                    self._pixels[idx+3] = 1.0
                else:
                    t = y / max(1, self._h - 1)
                    self._pixels[idx+0] = 0.2 * (1.0 - t) + 0.05
                    self._pixels[idx+1] = 0.4 * (1.0 - t) + 0.05
                    self._pixels[idx+2] = 0.8 * (1.0 - t) + 0.05
                    self._pixels[idx+3] = 1.0

    def viewport_accumulating(self):
        return self._accum

    def get_viewport_pixels(self, out_list):
        if self._w <= 0 or self._h <= 0:
            return False
        out_list[:] = self._pixels
        return True


class SDFXRenderEngine(bpy.types.RenderEngine if bpy else object):
    bl_idname = "SDFX"
    bl_label = "SDFX SDF Renderer"
    bl_use_preview = False
    bl_use_gpu_context = True

    # Do not override __init__; Blender passes internal args. Lazily init attributes.

    def _ensure_state(self):
        if not hasattr(self, "core"):
            self.core = _CoreBridgeStub()
        if not hasattr(self, "_tex"):
            self._tex = None
        if not hasattr(self, "_last_size"):
            self._last_size = (0, 0)

    def view_update(self, context, depsgraph):
        if not bpy:
            return
        self._ensure_state()
        if depsgraph_sync:
            scene_desc = depsgraph_sync.build_scene_desc(depsgraph)
            self.core.load_scene(scene_desc)
        w = int(getattr(context.region, "width", 0))
        h = int(getattr(context.region, "height", 0))
        if w <= 0 or h <= 0:
            return
        self.core.configure_viewport((w, h), None, None)
        self._last_size = (w, h)

    def view_draw(self, context, depsgraph):
        if not bpy or not _HAS_GPU:
            return
        self._ensure_state()
        w = int(getattr(context.region, "width", 0))
        h = int(getattr(context.region, "height", 0))
        if w <= 0 or h <= 0:
            return
        if self._last_size != (w, h):
            self.core.configure_viewport((w, h), None, None)
            self._last_size = (w, h)
        self.core.render_viewport_frame()
        pix = []
        if not self.core.get_viewport_pixels(pix):
            return
        # Wrap Python list into a GPU Buffer of float to satisfy GPUTexture API
        data_buf = gpu.types.Buffer('FLOAT', len(pix), pix)
        # Recreate texture every frame (Blender 4.5: GPUTexture has no update())
        if self._tex is not None:
            try:
                self._tex.free()
            except Exception:
                pass
        self._tex = gpu.types.GPUTexture((w, h), format='RGBA32F', data=data_buf)
        try:
            self.bind_display_space_shader(context.scene)
        except Exception:
            pass
        draw_texture_2d(self._tex, (0, 0), w, h)
        try:
            self.unbind_display_space_shader()
        except Exception:
            pass
        if self.core.viewport_accumulating():
            self.tag_redraw()

    def __del__(self):
        try:
            if hasattr(self, "_tex") and self._tex is not None:
                self._tex.free()
        except Exception:
            pass
