# Minimal property scaffolding; safely no-op outside Blender
try:
    import bpy
    from bpy.props import (
        BoolProperty, IntProperty, FloatProperty, EnumProperty, IntVectorProperty
    )
except Exception:
    bpy = None

if bpy:
    class SDFXRenderSettings(bpy.types.PropertyGroup):
        gpu_backend: EnumProperty(items=[('AUTO','AUTO',''),('VULKAN','VULKAN',''),('OPENGL','OPENGL','')], name="GPU Backend", default='AUTO')
        samples: IntProperty(name="Samples", default=64, min=1)
        time_limit: FloatProperty(name="Time Limit (s)", default=0.0, min=0.0)
        adaptive_sampling: BoolProperty(name="Adaptive Sampling", default=False)
        target_noise: FloatProperty(name="Target Noise", default=0.01, min=0.0)
        max_bounces: IntProperty(name="Max Bounces", default=4, min=0)
        rr_start_depth: IntProperty(name="RR Start", default=3, min=0)
        clamp_radiance: FloatProperty(name="Clamp Radiance", default=0.0, min=0.0)
        enable_nee: BoolProperty(name="NEE", default=True)
        enable_mis: BoolProperty(name="MIS", default=True)
        enable_denoise: BoolProperty(name="Denoise", default=False)

    class SDFXSDFSettings(bpy.types.PropertyGroup):
        max_steps: IntProperty(name="Max Steps", default=256, min=1)
        max_distance: FloatProperty(name="Max Distance", default=1000.0, min=0.0)
        hit_epsilon: FloatProperty(name="Hit Epsilon", default=1e-4, min=0.0)
        normal_epsilon: FloatProperty(name="Normal Epsilon", default=2e-4, min=0.0)
        step_safety: FloatProperty(name="Step Safety", default=0.9, min=0.0, max=1.0)
        refinement_steps: IntProperty(name="Refinement Steps", default=3, min=0)
        bound_grid_resolution: IntVectorProperty(name="Bound Grid Res", default=(32,32,32), size=3, min=1)
        bound_grid_levels: IntProperty(name="Bound Levels", default=0, min=0)

    class SDFXViewportSettings(bpy.types.PropertyGroup):
        mode: EnumProperty(items=[('INTERACTIVE','Interactive',''),('INTERACTIVE_PATH','Interactive Path','')], name="Mode", default='INTERACTIVE')
        resolution_scale: FloatProperty(name="Resolution Scale", default=1.0, min=0.1, max=1.0)
        taa: BoolProperty(name="TAA", default=False)
        denoise_on_freeze: BoolProperty(name="Denoise on Freeze", default=False)
        shadow_quality: IntProperty(name="Shadow Quality", default=1, min=0)
        ao_quality: IntProperty(name="AO Quality", default=1, min=0)
        reflection_budget: IntProperty(name="Reflection Budget", default=0, min=0)
        debug_view: EnumProperty(items=[('BEAUTY','Beauty',''),('ALBEDO','Albedo',''),('NORMAL','Normal',''),('DEPTH','Depth',''),('AO','AO',''),('STEP_COUNT','StepCount',''),('ID','ID','')], name="Debug View", default='BEAUTY')

    def register():
        bpy.utils.register_class(SDFXRenderSettings)
        bpy.utils.register_class(SDFXSDFSettings)
        bpy.utils.register_class(SDFXViewportSettings)
        bpy.types.Scene.sdfx_render = bpy.props.PointerProperty(type=SDFXRenderSettings)
        bpy.types.Scene.sdfx_sdf = bpy.props.PointerProperty(type=SDFXSDFSettings)
        bpy.types.Scene.sdfx_view = bpy.props.PointerProperty(type=SDFXViewportSettings)

    def unregister():
        del bpy.types.Scene.sdfx_render
        del bpy.types.Scene.sdfx_sdf
        del bpy.types.Scene.sdfx_view
        bpy.utils.unregister_class(SDFXViewportSettings)
        bpy.utils.unregister_class(SDFXSDFSettings)
        bpy.utils.unregister_class(SDFXRenderSettings)
else:
    def register():
        pass
    def unregister():
        pass
