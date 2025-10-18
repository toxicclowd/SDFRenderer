# Stub operators
try:
    import bpy
except Exception:
    bpy = None

if bpy:
    class SDFX_OT_reset_accumulation(bpy.types.Operator):
        bl_idname = "sdfx.reset_accumulation"
        bl_label = "Reset SDFX Accumulation"

        def execute(self, context):
            # No-op stub
            return {'FINISHED'}

    def register():
        bpy.utils.register_class(SDFX_OT_reset_accumulation)

    def unregister():
        bpy.utils.unregister_class(SDFX_OT_reset_accumulation)
else:
    def register():
        pass
    def unregister():
        pass
