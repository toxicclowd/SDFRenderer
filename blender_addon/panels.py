try:
    import bpy
except Exception:
    bpy = None

if bpy:
    class RENDER_PT_sdfx_main(bpy.types.Panel):
        bl_label = "SDFX Renderer"
        bl_space_type = 'PROPERTIES'
        bl_region_type = 'WINDOW'
        bl_context = 'render'

        def draw(self, context):
            layout = self.layout
            if hasattr(context.scene, 'sdfx_render'):
                col = layout.column()
                col.prop(context.scene.sdfx_render, 'samples')
                col.prop(context.scene.sdfx_render, 'max_bounces')

    def register():
        bpy.utils.register_class(RENDER_PT_sdfx_main)

    def unregister():
        bpy.utils.unregister_class(RENDER_PT_sdfx_main)
else:
    def register():
        pass
    def unregister():
        pass
