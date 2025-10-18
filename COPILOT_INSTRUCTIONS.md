copilot_instructions.md
Purpose

You are building “SDFX”, a GPU-first SDF renderer for Blender that supports both final (F12) rendering and viewport Rendered mode.
Follow the technical design exactly: names, files, classes, functions, buffers, and shader entry points must match.
Prefer small, verifiable increments. Every commit should compile, run a minimal scene, and pass basic checks.
Non-goals (v1)

No Cycles node parity. Use our SDF graph + principled-ish material subset.
No native hair/particle rendering; SDF volumes only.
No CPU-first path; CPU is allowed for mesh→SDF (MVP) and denoising.
Global rules

Keep the C++ core Blender-agnostic. Only the Python add-on talks to Blender.
GPU-first: Vulkan compute is the primary backend. OpenGL compute can be a fallback later.
One shared SDF evaluator (sd_scene) is used across viewport and final renderers.
Render linear scene-referred floats. Blender handles display transforms.
Cache and reuse: shader pipelines keyed by scene/SDF graph hash.
Key acceptance gates

Gate A: Viewport Interactive MVP renders a lit SDF sphere at 60–120 FPS at 1080p; AO + soft shadows; no crash on resize.
Gate B: Final renderer outputs a clean Cornell box EXR (Beauty/Albedo/Normal/Depth) with progressive updates.
Gate C: BVH + bound grid reduces average step count by >40% without missed hits on thin-geometry tests.
Gate D: Interactive Path viewport closely matches final at same samples/bounces on a parity test scene.
Gate E: SDF→Mesh generates a smooth sphere with correct normals; Mesh→SDF produces a narrow-band volume that renders.
Repo structure (must match)

blender_addon/: init.py, engine.py, depsgraph_sync.py, properties.py, panels.py, operators.py, aovs.py
core/include/sdfx/: api.hpp, device.hpp, backend_vk.hpp, shader_manager.hpp, pipelines.hpp, buffers.hpp, film.hpp, aov.hpp, rng.hpp, sampling.hpp, camera.hpp, materials.hpp, textures.hpp, lights.hpp, scene.hpp, sdf_graph.hpp, sdf_codegen.hpp, sdf_bounds.hpp, bvh.hpp, bound_grid.hpp, integrator.hpp, viewport.hpp, final.hpp, denoise.hpp, exr_writer.hpp, interop.hpp, convert_sdf_to_mesh.hpp, convert_mesh_to_sdf.hpp, plus common utils/log/math/timers/hash
core/src/: matching .cpp implementations
shaders/common/: sdf_lib.glsl, csg.glsl, noise.glsl, triplanar.glsl, brdf.glsl, light.glsl, rng.glsl, sampling.glsl, sdf_scene_autogen.glsl (generated)
shaders/compute/: raygen.comp, intersect_sdf.comp, shade.comp, shadow_march.comp, path_compact.comp, accumulate.comp, variance.comp, taa.comp, denoise_atrous.comp, build_bound_grid.comp, sdf_sample_grid.comp, mc_classify.comp, mc_prefixsum.comp, mc_generate.comp, mesh_to_sdf.comp (later)
Coding standards

C++17 or later. RAII for all GPU resources. No raw new/delete; use unique_ptr/shared_ptr where relevant.
Warnings as errors in CI. Use -Wall -Wextra -Wshadow -Wconversion (or MSVC equivalents).
Thread-safety: core state is guarded; avoid data races on readbacks and progress.
Naming: PascalCase for types, camelCase for functions/vars, UPPER_SNAKE for constants.
Error handling: return Result<T> or bool + error logs; never silently ignore failures. Surface shader compile errors to Python.
GLSL: #version 450; layout(std430) for SSBOs, std140 for UBOs. Avoid dynamic indexing pitfalls; prefer constant-size arrays where possible.
Interfaces to honor

Core API (include/sdfx/api.hpp)
Core::initialize(), shutdown(), load_scene(json), begin_final_render(), final_done(), final_progress(), cancel_final(), readback_tiles(), denoise_final(), write_exr(), configure_viewport(), sync_viewport_settings(), reset_viewport_accum(), render_viewport_frame(), viewport_accumulating(), get_viewport_pixels(), viewport_external_texture_handle()
Scene structs (include/sdfx/scene.hpp)
Camera, Environment, Light, Material, Object, Scene with exact field names and types from the technical design.
SDF graph/codegen (include/sdfx/sdf_graph.hpp, sdf_codegen.hpp)
NodeType enum; SDFNode fields; SDFGraph::nodes, root_id, hash(); SDFCodegen::generate_glsl(...) emits float sd_scene(vec3 p, out int material_id, out int object_id);
Shader contracts (must match buffers/UBOs exactly)

Shared uniforms/buffers
CameraUBO: view, proj, inv_view, inv_proj, cam_pos, time_open, time_close, perspective
IntegratorUBO: max_bounces, rr_start, max_steps, refinement_steps, hit_epsilon, normal_epsilon, max_distance, step_safety, frame_index, samples_per_dispatch, debug_view
SSBOs: PathQueue, HitBuffer, RNGBuffer, Materials, Lights (+num_lights), Objects/BVH as needed
Images: film_color (rgba16f), film_variance (r16f), AOV images as configured
Entry points
raygen.comp: generates primary rays and seeds RNG
intersect_sdf.comp: sphere tracing + refinement; writes HitRecord
shade.comp: BSDF + NEE/MIS; spawns new paths or accumulates env
shadow_march.comp: soft shadow visibility
path_compact.comp: removes dead paths
accumulate.comp: writes radiance into film/AOVs
variance.comp: updates variance/moments
taa.comp: temporal reprojection/accumulation
denoise_atrous.comp: temporal-spatial filter
build_bound_grid.comp: builds hierarchical bound grids
sdf_sample_grid.comp + mc_*: SDF→Mesh pipeline
Step-by-step build track

Scaffolding and toolchain
Implement CMake targets for core with Vulkan include/link. Add glslang + SPIRV-Reflect. Add xxHash and nlohmann_json.
Create shaders/compute stubs with valid #version 450 and empty main().
Backend and shader system
backend_vk.{hpp,cpp}
Instance/device selection (discrete GPU preferred), compute queue, command pools, fences, staging buffers
Buffer/texture allocators and destruction
Descriptor set allocator, compute pipeline creation
Dispatch and barriers
shader_manager.{hpp,cpp}
get_or_compile(name, defines, sources) → SPIR-V module
Disk cache keyed by ShaderKey(name, defines_hash, scene_hash)
pipelines.{hpp,cpp}
Create and store compute pipelines and descriptor layouts for all kernels
Core utilities
math, log, timers, hash: implement fully; include unit tests for AABB and ray math
buffers.{hpp,cpp}: typed wrappers for SSBOs/images; resizing with preserved contents
Film/AOVs
film.{hpp,cpp}: color/variance/AOV texture creation, clear(), readback_tiles()
aov.{hpp,cpp}: registration and mapping of enabled passes to GPU resources
Scene domain
scene.{hpp,cpp}: Camera/Environment/Light/Material/Object definitions + Scene::hash()
materials.{hpp,cpp}: upload material SSBO; default params
textures.{hpp,cpp}: TextureManager create_2d/3d/env and lookup; sampler creation
lights.{hpp,cpp}: upload Lights SSBO; optional environment alias table (CPU ok for MVP)
camera.{hpp,cpp}: compute matrices, jitter, and fill CameraUBO
SDF IR + codegen MVP
sdf_graph.{hpp,cpp}: NodeType {Sphere, Box, Union, Transform}, SDFNode fields, SDFGraph::hash()
sdf_bounds.{hpp,cpp}: bounds + Lipschitz for MVP nodes
sdf_codegen.{hpp,cpp}: generate_glsl() producing sd_scene(vec3 p, out int material_id, out int object_id)
Include sdf_lib.glsl, csg.glsl
Write to in-memory string passed to shader_manager as an extra source
Viewport Interactive MVP
viewport.{hpp,cpp}:
initialize(), configure(size, vp, sdf), reset_accum(), render_frame(), accumulating()
Allocate PathQueue, HitBuffer, RNGBuffer, CameraUBO, IntegratorUBO
Compute shaders
raygen.comp: primary rays, RNG seeds, write PathState
intersect_sdf.comp: march with fixed MAX_STEPS; write HitRecord or miss
shade.comp: Lambert + env; write to a staging SSBO for accumulate
accumulate.comp: add radiance to film_color; increment sample counter
Blender add-on glue
engine.py view_update/view_draw: call core.configure_viewport(), render_viewport_frame(), get_viewport_pixels(); tag_redraw while accumulating
properties.py + panels.py minimal UI for mode/resolution_scale/TAA toggle
SDF robustness + shading depth
intersect_sdf.comp:
Adaptive step_safety using Lipschitz hints; hit/normal epsilon scaling
refine_hit(): secant/Newton then bisection fallback
estimate_normal(): central differences (3–5 taps) with epsilon tied to hit
StepCount debug buffer
shade.comp:
Add point/spot/area lights, GGX spec, soft shadows via shadow_march.comp
AO probes with limited steps; debug views: Beauty/Albedo/Normal/Depth/AO/StepCount
taa.comp: temporal accumulation with depth/normal rejection and neighborhood clamp
Viewport: dynamic resolution during motion; preserve accumulation when static
Final renderer (GPU wavefront)
final.{hpp,cpp}: begin(), tick(), readback_tiles(), progress(), cancel()
Ray loop: raygen → intersect_sdf → shade (+NEE/MIS, RR) → shadow → path_compact → accumulate → variance
Adaptive sampling: per-pixel variance and stop conditions
aovs.py: register Combined/Albedo/Normal/Depth; Image Editor updates via readback_tiles()
exr_writer.{hpp,cpp}: write multilayer EXR
Acceleration structures
bvh.{hpp,cpp}: SAH over Object world AABBs; upload to SSBO
bound_grid.{hpp,cpp} + build_bound_grid.comp: hierarchical |d| lower bounds per object; mip chain
intersect_sdf.comp integration:
Test BVH candidates per ray
Skip-to-bound when outside AABBs
Inflate steps using bound grid; assert no misses on thin-geometry scenes
Materials/BSDF/Textures
brdf.glsl: GGX VNDF sampling/eval, Fresnel; microfacet transmission
triplanar.glsl + noise.glsl: triplanar mapping, 3D noises (Perlin/simplex/Worley), FBM
shade.comp: implement principled-ish subset: base color, metallic, roughness, spec_ior, transmission, ior, emission, opacity, normal_strength; texture LOD from approximate ray differentials
Viewport Interactive Path
Add InteractivePath mode (2–3 bounces, NEE, limited MIS)
denoise_atrous.comp: temporal-spatial filter after N frames when static
Keep parity with final BSDFs; only bounce counts differ
Conversion pipelines
SDF→Mesh (compute): sdf_sample_grid.comp → mc_classify.comp → mc_prefixsum.comp → mc_generate.comp; readback vertex/index and create Blender mesh in operator
Mesh→SDF (CPU MVP): voxelizer with narrow band; upload 3D texture; integrate as VolumeSDF node
Volumes (optional v1)
SDF volume nodes: fog shells; heterogeneous via 3D textures
shade.comp: delta/ratio tracking; HG phase; environment MIS
Denoise + polish
GPU variance-based adaptive sampling thresholds exposed to UI
OIDN CPU denoise at end of final render using Albedo/Normal
Viewport “denoise on freeze” toggle: optionally run A-Trous when static
Blender add-on completeness
properties.py: all settings groups populated with defaults and tooltips
panels.py: Render + Viewport panels with quick presets and debug views
operators.py: SDF→Mesh, Mesh→SDF, Reset Accumulation
depsgraph_sync.py: JSON scene serialization; detect changes and reset accumulation
aovs.py: register AOVs correctly; final writes multilayer EXR
Buffers, structs, and types (must match between C++ and GLSL)

PathState: origin (vec3), dir (vec3), throughput (vec3), time (float), pixel_index (uint), depth (uint), rng0 (uint), rng1 (uint), flags (uint)
HitRecord: t (float), p (vec3), n (vec3), material_id (int), object_id (int), distance (float)
MaterialData: fields from technical design (base_color, metallic, roughness, spec_ior, transmission, ior, emission, emission_strength, opacity, normal_strength, triplanar_scale, tex_ids[4])
LightData: type, position, radius, direction, angle, color, intensity, size, flags
Respect std430/std140 layouts. Any change requires synchronized C++/GLSL edits.
Performance rules

No per-frame allocations in hot paths. Pre-size queues and reuse staging buffers.
Async readbacks: final renderer reads tiles in the background; viewport reads only the presentable color.
Use half-float (rgba16f) for film color; float for utility buffers/variance.
Keep shader branches shallow; specialize sd_scene via codegen to minimize dynamic divergence.
Precision and robustness

Default MAX_STEPS: 256 (viewport), 1024 (final); expose via settings
step_safety default 0.9 (reduce near smooth-CSG/displacement)
hit_epsilon scaled by t and scene scale; normal_epsilon = 2× hit_epsilon
Always run refine_hit() when distance < 2× hit_epsilon before declaring a hit
Unit-test thin features and displacement cases; add StepCount AOV heatmap
Testing and validation

Unit tests (core/tests)
test_codegen_primitives
test_intersect_accuracy
test_bvh_bounds
test_bound_grid
test_mc_pipeline
Golden scenes: primitives, smooth CSG, displacement, fractals, Cornell box, glossy/glass, fog
Performance CSV: steps/ray, rays/s, ms/frame by scene and GPU
Commit checklist (each PR)

Code compiles on Linux and Windows
Passes unit tests and runs demo scene
Shader layout changes synchronized between C++ and GLSL
Updated docs/comments for public APIs
No new GPU memory leaks (validate with allocator counters)
Log warnings/errors are informative and rate-limited
Style hints for prompting/generating code

“Implement class X in include/sdfx/X.hpp and src/X.cpp with the exact public API listed in the technical design.”
“Write GLSL compute kernel Y.comp that reads SSBO Z and writes to image film_color; use std430 layout and #version 450.”
“Generate SDFCodegen::generate_glsl() that emits ‘float sd_scene(vec3 p, out int material_id, out int object_id);’ with inlined node functions for Sphere/Box/Union/Transform.”
“Update intersect_sdf.comp to perform sphere tracing with adaptive stepping and call refine_hit() before output.”
“Add a new AOV named ‘Normal’ (rgb16f): allocate in Film, wire to accumulate.comp, and register in aovs.py.”
Common pitfalls to avoid

Mismatch between C++ struct packing and GLSL layouts (std430/std140) → double-check with SPIRV-Reflect or static asserts.
Forgetting to reset accumulation on scene/setting changes → viewport ghosting.
Excessive shader compile times for large SDF graphs → cache by hash; consider bytecode fallback later.
Blocking CPU on GPU readbacks every frame → stage asynchronously and limit frequency.
Incorrect color space in viewport → always pass linear; let Blender apply view transform.
Definition of done (per module)

Backend: run one kernel, dispatch completes, readback correct, no leaks
Viewport MVP: sphere + light visible, step heatmap plausible, TAA toggles
Final MVP: Cornell box EXR with correct AOVs; progressive updates visible
Acceleration: measurable step reduction, equal images
Materials/BSDF: BRDF energy within expected bounds; roughness/metallic behave correctly
Conversion: SDF→Mesh outputs manifold mesh for sphere; Mesh→SDF renders
Escalation

If a spec detail is unclear, prefer the technical design defaults. Leave TODO with a clear note and log a warning that includes the scene hash and node id.