SDF Renderer — GPU-First Technical Design (Final + Viewport)
Below is a concrete, code-oriented design for a GPU-first SDF renderer that integrates with Blender as both a final (F12) renderer and a viewport “Rendered” engine. It enumerates repo layout, files, classes, functions, public variables, shader entry points, and key buffer layouts.

Repository layout
blender_addon/
init.py
engine.py
depsgraph_sync.py
properties.py
panels.py
operators.py
aovs.py
build.py (optional helper to build native core)
core/
CMakeLists.txt
include/sdfx/
api.hpp
log.hpp
utils.hpp
math.hpp
timers.hpp
hash.hpp
device.hpp
backend_vk.hpp
shader_manager.hpp
pipelines.hpp
buffers.hpp
film.hpp
aov.hpp
rng.hpp
sampling.hpp
camera.hpp
materials.hpp
textures.hpp
lights.hpp
scene.hpp
sdf_graph.hpp
sdf_codegen.hpp
sdf_bounds.hpp
bvh.hpp
bound_grid.hpp
integrator.hpp
viewport.hpp
final.hpp
denoise.hpp
exr_writer.hpp
interop.hpp
convert_sdf_to_mesh.hpp
convert_mesh_to_sdf.hpp
src/
api.cpp
log.cpp
utils.cpp
math.cpp
timers.cpp
hash.cpp
device.cpp
backend_vk.cpp
shader_manager.cpp
pipelines.cpp
buffers.cpp
film.cpp
aov.cpp
rng.cpp
sampling.cpp
camera.cpp
materials.cpp
textures.cpp
lights.cpp
scene.cpp
sdf_graph.cpp
sdf_codegen.cpp
sdf_bounds.cpp
bvh.cpp
bound_grid.cpp
integrator.cpp
viewport.cpp
final.cpp
denoise.cpp
exr_writer.cpp
interop.cpp
convert_sdf_to_mesh.cpp
convert_mesh_to_sdf.cpp
shaders/
common/
sdf_lib.glsl
csg.glsl
noise.glsl
triplanar.glsl
brdf.glsl
light.glsl
rng.glsl
sampling.glsl
sdf_scene_autogen.glsl (generated)
compute/
raygen.comp
intersect_sdf.comp
shade.comp
shadow_march.comp
path_compact.comp
accumulate.comp
variance.comp
taa.comp
denoise_atrous.comp
build_bound_grid.comp
ray_debug.comp
sdf_sample_grid.comp
mc_classify.comp
mc_prefixsum.comp
mc_generate.comp
mesh_to_sdf.comp (later)
third_party/ (glslang, volk, SPIRV-Reflect, stb_image_write, OpenEXR headers if needed)
tools/ (shader compiler, test scenes)
Blender add-on (Python)
blender_addon/init.py

register(): registers RenderEngine, panels, properties, operators.
unregister(): cleanup.
blender_addon/properties.py

class SDFXRenderSettings(bpy.types.PropertyGroup)
gpu_backend: EnumProperty("AUTO", "VULKAN", "OPENGL")
samples: IntProperty
time_limit: FloatProperty
adaptive_sampling: BoolProperty
target_noise: FloatProperty
max_bounces: IntProperty
rr_start_depth: IntProperty
clamp_radiance: FloatProperty
enable_nee: BoolProperty
enable_mis: BoolProperty
enable_denoise: BoolProperty
aovs: CollectionProperty of enabled AOV names
tile_size: IntProperty
write_exr: BoolProperty
exr_format: EnumProperty("HALF16", "FLOAT32")
class SDFXSDFSettings(bpy.types.PropertyGroup)
max_steps: IntProperty
max_distance: FloatProperty
hit_epsilon: FloatProperty
normal_epsilon: FloatProperty
step_safety: FloatProperty
refinement_steps: IntProperty
disp_quality: EnumProperty("LOW","MED","HIGH")
smooth_csg_quality: EnumProperty
thin_feature_hint: FloatProperty
bound_grid_resolution: IntVectorProperty(3)
bound_grid_levels: IntProperty
class SDFXViewportSettings(bpy.types.PropertyGroup)
mode: EnumProperty("INTERACTIVE","INTERACTIVE_PATH")
resolution_scale: FloatProperty
taa: BoolProperty
shadow_quality: EnumProperty
ao_quality: EnumProperty
reflection_budget: IntProperty
denoise_on_freeze: BoolProperty
debug_view: EnumProperty("BEAUTY","ALBEDO","NORMAL","DEPTH","AO","STEP_COUNT","ID")
class SDFXConversionSettings(bpy.types.PropertyGroup)
sdf_to_mesh_voxel: FloatProperty
sdf_to_mesh_band: FloatProperty
sdf_to_mesh_adaptivity: FloatProperty
mesh_to_sdf_voxel: FloatProperty
mesh_to_sdf_band: FloatProperty
cache_to_disk: BoolProperty
blender_addon/panels.py

class RENDER_PT_sdfx_main: show integrator, SDF, performance, AOV, denoise.
class VIEW3D_PT_sdfx_viewport: quick viewport controls and debug views.
class OBJECT_PT_sdfx_sdf_graph: attach SDF Graph to object.
blender_addon/aovs.py

register_passes(engine, view_layer): calls engine.register_pass for all AOVs depending on settings.
blender_addon/operators.py

class SDFX_OT_convert_sdf_to_mesh
execute(): calls core.api.sdf_to_mesh(obj, settings)
class SDFX_OT_convert_mesh_to_sdf
execute(): calls core.api.mesh_to_sdf(obj, settings)
class SDFX_OT_reset_accumulation
execute(): engine.reset_accum()
blender_addon/depsgraph_sync.py

build_scene_desc(depsgraph) -> dict
Collects camera, lights, environment, objects (SDF Graph references), materials, motion samples.
diff_and_upload(scene_desc, core): builds a hash, uploads deltas via core API.
blender_addon/engine.py

class SDFXRenderEngine(bpy.types.RenderEngine)
bl_idname = "SDFX"
bl_label = "SDFX SDF Renderer"
bl_use_preview = False
init(self)
self.core = core.api.Core() (pybind11-wrapped C++ core)
self.scene_hash = 0
self.accum_active = False
render(self, depsgraph)
settings = read props
scene_desc = depsgraph_sync.build_scene_desc(depsgraph)
self.core.load_scene(scene_desc)
self.core.begin_final_render(width, height, settings)
while not self.core.final_done():
tile_result = self.core.readback_tiles()
for tile in tile_result: begin_result/update_result/end_result
self.update_progress(self.core.final_progress())
if settings.enable_denoise: self.core.denoise_final()
if settings.write_exr: self.core.write_exr(self.filepath)
view_update(self, context, depsgraph)
scene_desc = depsgraph_sync.build_scene_desc(depsgraph)
self.core.load_scene(scene_desc)
self.core.configure_viewport(context.region.width, context.region.height, props)
self.accum_active = False
view_draw(self, context, depsgraph)
changed = self.core.sync_viewport_settings(props)
if changed: self.core.reset_viewport_accum()
self.core.render_viewport_frame()
target_tex = self.core.viewport_color_tex() (CPU staging or interop)
draw to viewport using Blender GPU (bgl/gpu)
if self.core.viewport_accumulating(): self.tag_redraw()
Native core (C++) — public API
include/sdfx/api.hpp

namespace sdfx
struct Size2i { int w, h; }
struct FinalSettings
uint32_t samples, max_bounces, rr_start
float time_limit_sec, clamp_radiance, target_noise
bool adaptive_sampling, nee, mis, denoise
struct SdfSettings
int max_steps, refinement_steps, bound_grid_levels
float max_distance, hit_epsilon, normal_epsilon, step_safety
int3 bound_grid_resolution
float thin_feature_hint
struct ViewportSettings
enum Mode { Interactive, InteractivePath } mode
float resolution_scale
bool taa, denoise_on_freeze
int shadow_quality, ao_quality, reflection_budget
enum DebugView { Beauty, Albedo, Normal, Depth, AO, StepCount, ID } debug_view
class Core
Core()
~Core()
bool initialize(const char* preferred_backend) // "VULKAN"/"OPENGL"/"AUTO"
void shutdown()
void load_scene(const nlohmann::json& scene_desc)
void unload_scene()
void begin_final_render(Size2i size, const FinalSettings&, const SdfSettings&)
bool final_done() const
float final_progress() const
void cancel_final()
std::vector<TileResult> readback_tiles()
void denoise_final()
bool write_exr(const char* filepath, bool half_float)
void configure_viewport(Size2i size, const ViewportSettings&, const SdfSettings&)
bool sync_viewport_settings(const ViewportSettings&, const SdfSettings&) // returns true if accumulation reset needed
void reset_viewport_accum()
void render_viewport_frame()
bool viewport_accumulating() const
bool get_viewport_pixels(std::vector<float>& out_rgba16f) // CPU staging for blit
uintptr_t viewport_external_texture_handle() const // optional interop handle
struct TileResult
int x, y, w, h
std::vector<float> rgba16f
src/api.cpp

Implements Core using Renderer, ViewportEngine, FinalEngine.
Core runtime and utilities
include/sdfx/log.hpp, log.cpp

Log levels, macros: SDFX_LOGI, SDFX_LOGW, SDFX_LOGE. Thread-safe ring buffer.
include/sdfx/utils.hpp, utils.cpp

File read, shader load, alignment helpers, scope guards.
include/sdfx/math.hpp, math.cpp

float3/float4, matrices, transforms. Ray, AABB, quaternion. Ray/AABB intersect.
include/sdfx/timers.hpp, timers.cpp

GpuTimer, CpuTimer, scoped profiling, averages.
include/sdfx/hash.hpp, hash.cpp

CityHash or xxHash wrappers; StableHash<T>(…) utilities; combine for scene hash.
GPU backend, device, shaders
include/sdfx/device.hpp

class GpuBuffer { VkBuffer buffer; VkDeviceMemory mem; size_t size; void* mapped; }
class GpuTexture { VkImage image; VkImageView view; VkDeviceMemory mem; VkFormat format; int w, h, d; }
class DescriptorSet { VkDescriptorSet set; }
class Pipeline { VkPipeline pipeline; VkPipelineLayout layout; }
class CommandBuffer { VkCommandBuffer cmd; }
class Fence, Semaphore
class IBackend
bool init()
void shutdown()
GpuBuffer create_buffer(size_t, flags)
GpuTexture create_texture2D(int w,h,format, flags)
void destroy(GpuBuffer/GpuTexture/Pipeline/DescriptorSet)
Pipeline create_compute_pipeline(const char* name, const std::vector<uint32_t>& spirv, const DescriptorLayout& layout)
DescriptorSet alloc_descriptor_set(const DescriptorLayout&)
CommandBuffer begin_frame()
void submit(CommandBuffer&, Fence*)
void wait(Fence*)
void barrier(...)
void copy_to_buffer(GpuBuffer&, const void* data, size_t)
void copy_from_buffer(const GpuBuffer&, void* dst, size_t)
void bind(Pipeline&, DescriptorSet&)
void dispatch(uint32_t gx, gy, gz)
include/sdfx/backend_vk.hpp, src/backend_vk.cpp

Vulkan implementation (volk loader), swapchain optional (viewport interop). SPIRV-Reflect to bind resources.
include/sdfx/shader_manager.hpp, src/shader_manager.cpp

Loads GLSL -> SPIR-V via glslang at runtime or precompiled. Caches by hash.
struct ShaderKey { std::string name; uint64_t defines_hash; uint64_t scene_hash; }
get_or_compile(name, defines, sources[]) -> SPIR-V module
include/sdfx/pipelines.hpp, src/pipelines.cpp

Holds all compute pipelines and descriptor layouts.
struct Pipelines
Pipeline raygen, intersect_sdf, shade, shadow, path_compact, accumulate, variance, taa, denoise_atrous, build_bound_grid, sdf_sample_grid, mc_classify, mc_prefixsum, mc_generate
struct Descriptors
DescriptorSet render, film, scene, materials, lights, sdf_nodes, queues, aovs, temporals
include/sdfx/buffers.hpp, src/buffers.cpp

Allocates and manages SSBOs/UAVs with resizing and frame arenas.
Path queues, hit records, RNG, film/AOVs, temporal buffers.
Scene, SDF IR, materials, lights, camera
include/sdfx/scene.hpp, src/scene.cpp

struct Camera
float4x4 view, proj, inv_view, inv_proj
float3 pos; float pad0;
float time_open, time_close
bool perspective
struct Environment
int texture_id; float strength
float3 tint; float pad1
struct LightType { enum { Point, Spot, AreaRect, Directional, Environment } }
struct Light
int type
float3 position; float radius
float3 direction; float angle
float3 color; float intensity
float2 size; int flags; float pad
struct Material
float3 base_color; float metallic
float roughness; float spec_ior; float transmission; float ior
float3 emission; float emission_strength
float opacity; float normal_strength; float triplanar_scale; int tex_ids[4]
struct Object
uint32_t sdf_root_node_id
float4x4 local_to_world
float4x4 world_to_local
AABB world_bounds
int material_id
int bound_grid_tex_id
int flags
class Scene
std::vector<Object> objects
std::vector<Material> materials
std::vector<Light> lights
Environment env
Camera camera
uint64_t hash() const
include/sdfx/materials.hpp, src/materials.cpp

Texture descriptors, sampler settings, triplanar params.
upload_materials(backend, materials) -> GpuBuffer
include/sdfx/textures.hpp, src/textures.cpp

class TextureManager
int create_2d(const ImageData&)
int create_3d(const VolumeData&)
int create_env(const HDRData&)
void destroy(int id)
GpuTexture& get(int id)
include/sdfx/lights.hpp, src/lights.cpp

Uploads light list buffer and environment alias table (importance sampling).
include/sdfx/camera.hpp, src/camera.cpp

compute_matrices(), jitter for TAA, ray differentials.
SDF graph, codegen, bounds
include/sdfx/sdf_graph.hpp, src/sdf_graph.cpp

enum NodeType { Sphere, Box, Capsule, Torus, Cylinder, Cone, Plane, Ellipsoid, Gyroid, Mandelbulb, Mandelbox, Union, Subtract, Intersect, SmoothUnion, SmoothSubtract, SmoothIntersect, Transform, Repeat, Mirror, Twist, Bend, Taper, DisplaceNoise, Onion, RoundEdges, VolumeSDF }
struct SDFNode
NodeType type
int first_child, child_count
int material_id
float4 params0, params1, params2 // generic node params
float lipschitz
AABB local_bounds
class SDFGraph
std::vector<SDFNode> nodes
int root_id
uint64_t hash() const
void compute_bounds()
void compute_lipschitz()
include/sdfx/sdf_codegen.hpp, src/sdf_codegen.cpp

class SDFCodegen
std::string generate_glsl(const SDFGraph& graph, const std::string& entry_name="sd_scene")
std::string generate_material_glsl(const std::vector<Material>&)
uint64_t last_hash() const
Emits: float sd_scene(in vec3 p, out int material_id);
Emits: vec3 eval_triplanar(...), noises, etc, included via common libs.
include/sdfx/sdf_bounds.hpp, src/sdf_bounds.cpp

Bound propagation, AABB transforms, Lipschitz estimates, conservative distance underestimation per node.
Acceleration structures
include/sdfx/bvh.hpp, src/bvh.cpp

struct BVHNode { AABB bounds; int left, right, first, count; }
class ObjectBVH
build(const std::vector<Object>&)
intersect_ray(const Ray&, out int* candidates, int max) const
upload(backend) -> GpuBuffer
include/sdfx/bound_grid.hpp, src/bound_grid.cpp

class BoundGridBuilder
build_for_object(const Object& obj, const SDFGraph& graph, int3 res, int levels) -> BoundGrid
struct BoundGrid
GpuTexture grid_tex; int levels; int3 res
Film, AOVs, denoise
include/sdfx/film.hpp, src/film.cpp

struct Pixel { half4 color; half variance; uint32_t sample_count; }
struct AOVSpec { std::string name; int channels; }
class Film
int w, h
GpuTexture color, variance, moments
std::unordered_map<std::string, GpuTexture> aovs
void resize(...)
void clear(...)
void accumulate_from(GpuBuffer paths) // via accumulate kernel
void readback_tiles(...) -> std::vector<TileResult>
include/sdfx/aov.hpp, src/aov.cpp

Registers and manages enabled AOV outputs and buffer formats.
include/sdfx/denoise.hpp, src/denoise.cpp

GPU A-Trous dispatch and optional CPU OIDN wrapper.
include/sdfx/exr_writer.hpp, src/exr_writer.cpp

write_exr(const Film&, const std::vector<AOVSpec>&, filepath, half_float)
Integrators and renderer orchestration
include/sdfx/rng.hpp, src/rng.cpp

Hash-based RNG, Owen scrambled Sobol.
include/sdfx/sampling.hpp, src/sampling.cpp

Cosine hemisphere, GGX VNDF, light sampling utilities.
include/sdfx/integrator.hpp, src/integrator.cpp

struct IntegratorParams (mirrors FinalSettings and SdfSettings)
struct PathState
float3 origin, dir
float3 throughput
float time
uint32_t pixel_index
uint32_t depth
uint32_t rng0, rng1
uint32_t flags
struct HitRecord
float t
float3 p, n
int material_id
int object_id
float distance
class WavefrontIntegrator
init_pipelines(Pipelines&)
launch_raygen(...)
launch_intersect(...)
launch_shade(...)
launch_shadow(...)
launch_compact(...)
launch_accumulate(...)
launch_variance(...)
launch_taa(...)
launch_denoise(...)
include/sdfx/viewport.hpp, src/viewport.cpp

class ViewportEngine
initialize(IBackend*)
configure(Size2i, const ViewportSettings&, const SdfSettings&)
reset_accum()
render_frame(Scene&, Film&, BoundGridCache&)
bool accumulating() const
get_present_pixels(std::vector<float>&)
get_external_texture() // optional interop
Members:
ViewportSettings vp
SdfSettings sdf
Pipelines pipes
GpuBuffer path_queue, hit_buffer, rng_buffer
Film film
uint32_t frame_index
bool accumulation_active
include/sdfx/final.hpp, src/final.cpp

class FinalEngine
initialize(IBackend*)
begin(Scene&, Size2i, const FinalSettings&, const SdfSettings&)
tick() // advance compute; return if progress update needed
readback_tiles(std::vector<TileResult>&)
denoise(Film&)
write_exr(Film&, path)
cancel()
progress() const
Members similar to ViewportEngine, plus tile scheduler and adaptive sampling buffers.
Interop and conversion
include/sdfx/interop.hpp, src/interop.cpp

Optional Vulkan-OpenGL/Metal external memory interop for zero-copy viewport blit. MVP: CPU staging readback.
include/sdfx/convert_sdf_to_mesh.hpp, src/convert_sdf_to_mesh.cpp

struct SdfToMeshParams { float voxel; float band; float adaptivity; bool use_grad_normals; }
bool sdf_to_mesh(const Scene&, const SDFGraph&, const Object&, const SdfToMeshParams&, OutMeshCPU&)
GPU pipeline orchestrating mc_* shaders; CPU reads back vertex/index arrays.
include/sdfx/convert_mesh_to_sdf.hpp, src/convert_mesh_to_sdf.cpp

struct MeshToSdfParams { float voxel; float band; bool cache; }
bool mesh_to_sdf(const MeshCPU&, const MeshToSdfParams&, VolumeSDF& out) // CPU MVP; GPU later.
Compute shaders — entry points and buffers
Common GLSL structs (shared via included header or reflected to C++)

layout(std430, binding = X) buffer PathQueue { PathState paths[]; };
layout(std430, binding = X) buffer HitBuffer { HitRecord hits[]; };
layout(std430, binding = X) buffer RNGBuffer { uvec2 rng[]; };
layout(std430, binding = X) buffer FilmBuffer { vec4 color[]; }; // or images for film
layout(std140, binding = X) uniform CameraUBO
mat4 view, proj, inv_view, inv_proj
vec3 cam_pos; float time_open; float time_close; int perspective;
layout(std140, binding = X) uniform IntegratorUBO
int max_bounces, rr_start, max_steps, refinement_steps
float hit_epsilon, normal_epsilon, max_distance, step_safety
int frame_index, samples_per_dispatch, debug_view, pad0
layout(std430, binding = X) buffer Materials { MaterialData materials[]; };
layout(std430, binding = X) buffer Lights { LightData lights[]; int num_lights; };
layout(binding = X) uniform sampler2D env_tex; // if used
layout(binding = X, rgba16f) uniform image2D film_color;
layout(binding = X, r16f) uniform image2D film_variance;
layout(binding = X) uniform sampler3D bound_grid; // per-object, indexed in object table
SDF scene function (autogen):
float sd_scene(vec3 p, out int material_id, out int object_id);
shaders/compute/raygen.comp

For each pixel:
Generate primary ray (with TAA jitter if enabled)
Initialize PathState with rng seeds, pixel index
Write to PathQueue
Functions:
vec2 sample_jitter(int pixel, int frame)
void generate_ray(int pixel, out vec3 ro, out vec3 rd)
shaders/compute/intersect_sdf.comp

For each active path:
March along ray using sphere tracing with adaptive step_safety and bound grid skips
Root polish near hit
Write HitRecord (p, n, material_id, t) or mark miss
Key variables:
const int MAX_STEPS
float t, float dist
Functions:
float3 estimate_normal(vec3 p)
bool refine_hit(vec3 ro, vec3 rd, inout float t)
shaders/compute/shade.comp

For each hit:
Evaluate BSDF (diffuse/GGX/transmission)
Next-event estimation (sample lights)
Update throughput and spawn next ray into PathQueue
If miss: environment contribution to film
Functions:
BSDFSample sample_bsdf(MaterialData, vec3 n, vec3 wo, vec2 u)
vec3 eval_bsdf(...)
float pdf_bsdf(...)
shaders/compute/shadow_march.comp

Shadow ray SDF march for soft shadows; returns transmittance softening.
shaders/compute/path_compact.comp

Stream compaction of PathQueue to remove terminated paths.
shaders/compute/accumulate.comp

Accumulate per-path radiance to film_color and auxiliary AOVs; update sample counters.
shaders/compute/variance.comp

Update variance/moments for adaptive sampling and denoise guides.
shaders/compute/taa.comp

Temporal accumulation using previous frame, with depth/normal rejection and clamping.
shaders/compute/denoise_atrous.comp

A-Trous wavelet filter guided by normals, albedo; configurable iterations.
shaders/compute/build_bound_grid.comp

For each voxel in object’s bound grid:
Evaluate |sd_scene| for that object’s subtree (or per-object entry function)
Write conservative lower bounds; build mip levels.
shaders/compute/sdf_sample_grid.comp

Samples SDF to 3D grid for SDF→Mesh.
shaders/compute/mc_classify.comp

Classify cells (inside/outside), compute triangle counts; write to counts buffer.
shaders/compute/mc_prefixsum.comp

Exclusive scan over triangle counts; outputs offsets.
shaders/compute/mc_generate.comp

Generate triangles into vertex/index buffers using offsets; compute normals.
Renderer control flow
Viewport frame (Interactive)

ViewportEngine.render_frame:
If first frame or settings changed: film.clear(), frame_index=0
Dispatch raygen (per pixel or interleaved pattern)
Dispatch intersect_sdf
Dispatch shade (single bounce + optional SSR march)
Dispatch shadow_march if enabled for soft shadows
Dispatch accumulate
Dispatch variance, then taa if enabled
If accumulation budget not met: accumulation_active = true; else false
Viewport frame (Interactive Path)

Same, but:
Loop: intersect -> shade -> compact for 2–3 bounces
Accumulate partial radiance each bounce
Optional denoise_atrous each N frames when stable
Final render (Path tracer)

FinalEngine.begin:
Allocate film, path/hit/rng buffers; set IntegratorUBO
Build BVH and bound grids as needed
FinalEngine.tick:
For active tiles:
Dispatch raygen for that tile
Loop bounces: intersect -> shade -> shadow -> compact until queues empty
Accumulate
Update variance and adaptive sampler; mark tile done if noise < target or samples >= limit
Periodically stage readback of finished tiles
FinalEngine.denoise: run OIDN CPU using Albedo/Normal; or GPU A-Trous.
FinalEngine.write_exr: write multilayer EXR from film and AOV textures.
Key C++ members per major class (selected)
class ViewportEngine

IBackend* backend
Pipelines pipes
Film film
GpuBuffer path_queue, hit_buffer, rng_buffer, aov_buffers
GpuBuffer integrator_ubo, camera_ubo, scene_buffers (materials, lights, objects)
TextureManager* texman
uint32_t frame_index
bool accumulation_active
ViewportSettings vp
SdfSettings sdf
class FinalEngine

IBackend* backend
Pipelines pipes
Film film
TileScheduler scheduler { tile_size, list of tiles, per-tile sample counters }
GpuBuffer path_queue, hit_buffer, rng_buffer, adaptive_buffers
Scene scene
FinalSettings final
SdfSettings sdf
float progress
std::mutex readback_mutex
std::vector<TileResult> pending_tiles
class Scene

std::vector<Object> objects
ObjectBVH bvh
BoundGridCache bound_grids
std::vector<Material> materials
std::vector<Light> lights
Environment env
Camera cam
uint64_t scene_hash
class SDFCodegen

std::string last_glsl
uint64_t last_hash
Methods generate_glsl(graph): returns GLSL snippet with:
float sd_scene(vec3 p, out int material_id, out int object_id)
helper node functions for each SDFNode type in graph
Python ↔ C++ data interchange
Scene serialized to JSON (nlohmann::json) in Core.load_scene:
"camera": matrices, time, perspective
"objects": [{ "material_id": int, "transform": [16], "bounds": [6], "sdf_graph": { nodes: [...] } }]
"materials": array of Material params
"lights": array of Light params
"environment": { "texture": id, "strength": float, "tint": [3] }
Large binary payloads (textures, 3D volumes) uploaded via separate calls:
core.api.upload_texture_2d(id, pixels, w,h,format)
core.api.upload_texture_3d(id, voxels, w,h,d,format)
AOVs channel mapping
Combined (rgba16f)
DiffuseDirect (rgb16f), DiffuseIndirect (rgb16f)
GlossyDirect (rgb16f), GlossyIndirect (rgb16f)
TransmissionDirect (rgb16f), TransmissionIndirect (rgb16f)
Emission (rgb16f)
Albedo (rgb16f)
Normal (rgb16f, world)
Depth (r32f or r16f)
Position (rgb32f optional)
IDs (r32u for object_id, r32u for material_id)
Motion (rg16f) optional
Important constants and tunables (GLSL uniforms or C++ defaults)
MAX_STEPS default: 256 viewport, 1024 final
HIT_EPS default: 1e-4 scene units; scaled by t
NORMAL_EPS default: 2x HIT_EPS
STEP_SAFETY default: 0.9; reduced to 0.7 near smooth-CSG or displacement
REFINEMENT_STEPS: 3
AO_MAX_DIST: user setting; AO_STEPS: 8–24
SHADOW_STEPS: 16–64
BOUND_GRID_LEVELS: 3–5
Minimal function signatures for critical paths
C++ Scene sync

Core::load_scene(json& d)
parse_camera(d["camera"], scene.camera)
parse_materials(d["materials"], scene.materials)
parse_lights(d["lights"], scene.lights)
parse_objects(d["objects"], scene.objects)
build_object_bvh(scene)
for objects with VolumeSDF: ensure 3D textures uploaded
codegen.generate_glsl(object.sdf_graph); shader_manager.rebuild_if_hash_changed
Viewport

ViewportEngine::configure(Size2i, vp, sdf)
film.resize(...)
upload ubos; set frame_index=0
ViewportEngine::render_frame(scene,...)
update camera UBO (with TAA jitter)
dispatch sequence as described
Final

FinalEngine::begin(...)
init film, ubos, adaptive buffers
build bound grids via build_bound_grid.comp for objects
FinalEngine::tick()
schedule tiles, dispatch wavefront passes, stage readbacks
FinalEngine::readback_tiles(out)
collect finished tiles from staging buffers to TileResult
SDF→Mesh

sdf_to_mesh(scene, graph, obj, params, outmesh)
dispatch sdf_sample_grid.comp
mc_classify.comp → mc_prefixsum.comp → mc_generate.comp
readback vertex/index; map to Blender Mesh via operator
Debug and diagnostics
Shader: ray_debug.comp to visualize distance field, step counts, miss reasons.
AOV: StepCount buffer (r32u), write per-pixel steps.
CPU logs: compile times, dispatch timings, step average, miss rates.
Unit tests (outline)
core/tests/
test_codegen_primitives.cpp: generate GLSL for small graphs, compare against golden strings.
test_intersect_accuracy.cpp: render signed distance of known primitives, validate hits against analytic intersections.
test_bvh_bounds.cpp: rays vs BVH candidate lists.
test_bound_grid.cpp: ensure no-miss stepping when bound grid active.
test_mc_pipeline.cpp: cube SDF produces correct triangle counts.