# Build Checklist — GPU‑First SDF Renderer (Final + Viewport)

How to use this checklist
- Check off items as you complete them. Each phase builds on the previous one.
- Keep file/directory names exactly as written to avoid path drift.
- Prefer small, verifiable steps. Don’t proceed to the next phase until all items in the current one are checked.


## Condensed MVP Checklist (Phase 0–5, tagged by role)
Legend: [Build/Infra], [C++ Core], [Shaders], [Python Add‑on], [QA]

- [x] [Build/Infra] Create repo skeleton per TECHDESIGN: `blender_addon/`, `core/`, `shaders/`; add top‑level `CMakeLists.txt` and `core/CMakeLists.txt`; verify C++20 toolchain builds `sdfx_core`.
- [x] [C++ Core] Implement minimal `Core` API stub (`include/sdfx/api.hpp`, `src/api.cpp`): `initialize`, `configure_viewport`, `render_viewport_frame`, `get_viewport_pixels` returning a buffer; wire dummy tile readback for final.
- [x] [C++ Core] Add basic logging (`log.hpp/.cpp`) and placeholder utils; ensure library builds cleanly (Debug/Release, x64).
- [x] [Build/Infra][C++ Core] Add glslang dependency or stub a `ShaderManager` that compiles one trivial GLSL to SPIR‑V to verify the toolchain.
- [x] [C++ Core] MVP SDF IR + codegen: `sdf_graph` with nodes {Sphere, Box, Union, Transform}; `sdf_codegen` writes `shaders/common/sdf_scene_autogen.glsl` with `float sd_scene(vec3 p, out int material_id, out int object_id)`.
- [x] [Shaders] Implement MVP compute shaders: `raygen.comp`, `intersect_sdf.comp`, `shade.comp`, `accumulate.comp` (placeholders, reference `sd_scene`).
- [x] [C++ Core] Minimal film/queues: allocate SSBOs/UBOs as needed; implement `ViewportEngine` scaffold (`configure`, `reset_accum`, `render_frame`, `accumulating`).
- [x] [Python Add‑on] `engine.py` glue: `view_update` builds JSON scene and calls `core.load_scene`; `view_draw` calls `core.render_viewport_frame`, blits `core.get_viewport_pixels()`, and `tag_redraw()` while accumulating (stubbed Core in Python).
- [ ] [QA] Gate A: Viewport shows a lit SDF sphere; toggling transforms resets accumulation; target 60–120 FPS at 1080p with simple AO/soft shadow (can stub AO/shadow if perf‑limited).


## Phase 0 — Project scaffolding
- [x] Create repo layout per TECHDESIGN: `blender_addon/`, `core/`, `shaders/`, `third_party/`, `tools/`.
- [x] Add top‑level `CMakeLists.txt` that adds `core/` subdirectory.
- [x] Add `core/CMakeLists.txt` with target `sdfx_core` (static or shared).
- [ ] (Optional) Add `sdfx_tests` test target.
- [ ] Vendor minimal dependencies into `third_party/` (headers or submodules):
  - [ ] volk (Vulkan loader)
  - [ ] glslang (GLSL → SPIR‑V)
  - [ ] SPIRV‑Reflect
  - [ ] nlohmann_json
  - [ ] OpenEXR or tinyexr (EXR write)
  - [ ] stb_image_write (fallback)
  - [ ] xxHash
- [ ] Build a “hello core” that links volk/glslang; compile a sample shader to SPIR‑V.
- [x] Create Blender add‑on package in `blender_addon/` with `register()`/`unregister()` boilerplate.


## Phase 1 — GPU backend, device, and shader toolchain
- [ ] Implement `IBackend` in `backend_vk.hpp/.cpp`:
  - [ ] Instance, physical device selection, logical device, queues, command pools
  - [ ] Buffer/image allocators (VkBuffer/VkImage), staging, fences/semaphores
  - [ ] Descriptor sets/heaps, pipeline creation wrappers, barriers, dispatch
- [ ] Implement `ShaderManager`:
  - [ ] `get_or_compile(name, defines, sources)` using glslang → SPIR‑V
  - [ ] Disk cache keyed by `ShaderKey(name, defines_hash, scene_hash)`
  - [ ] Integrate SPIRV‑Reflect for bindings/layouts (or honor explicit layouts)
- [ ] Implement `Pipelines`/`Descriptors` registries; stub compute kernels:
  - [ ] `raygen`, `intersect_sdf`, `shade`, `shadow_march`, `path_compact`
  - [ ] `accumulate`, `variance`, `taa`, `denoise_atrous`, `build_bound_grid`
  - [ ] `sdf_sample_grid`, `mc_classify`, `mc_prefixsum`, `mc_generate`


## Phase 2 — Core math, utils, film, and logging
- [ ] Implement `math.hpp/.cpp`: float3/4, matrices, rays, AABB, transforms, Ray/AABB intersect
- [x] Implement `log.hpp/.cpp`: thread‑safe logger and macros
- [ ] Implement `timers.hpp/.cpp`: `CpuTimer`/`GpuTimer`
- [x] Implement `film.hpp/.cpp`:
  - [x] `Film::resize(w,h)`, `Film::clear()`
  - [x] GPU textures for color/variance/AOVs (rgba16f, r16f)
  - [x] `readback_tiles()` with staging buffers + tile metadata
- [ ] Implement `aov.hpp/.cpp` for enabled AOV registration and image binding map


## Phase 3 — Scene, materials, lights, camera
- [ ] Implement `scene.hpp/.cpp` with `Camera`, `Environment`, `Light`, `Material`, `Object`, `Scene`
- [ ] Implement `Scene::hash()` (xxHash combine over buffers)
- [ ] Implement `materials.hpp/.cpp` (upload SSBO, default triplanar scale)
- [ ] Implement `textures.hpp/.cpp` (`TextureManager` for 2D/3D/env, GPU tracking)
- [ ] Implement `lights.hpp/.cpp` (light SSBO, env alias table)
- [ ] Implement `camera.hpp/.cpp` (matrices, TAA jitter, UBO packing)


## Phase 4 — SDF graph IR and codegen (MVP)
- [x] Implement `sdf_graph.hpp/.cpp` with MVP nodes: Sphere, Box, Union, Transform
- [ ] Implement `sdf_bounds.hpp/.cpp` (AABB + Lipschitz propagation for MVP)
- [x] Implement `sdf_codegen.hpp/.cpp`:
  - [x] Emit `float sd_scene(vec3 p, out int material_id, out int object_id)`
  - [x] Emit helpers for sphere/box/union/transform
  - [x] Write to `shaders/common/sdf_scene_autogen.glsl`
- [ ] Wire codegen into `ShaderManager` for `intersect_sdf.comp` include


## Phase 5 — Viewport Interactive MVP
- [x] Implement `buffers.hpp/.cpp` (SSBOs for PathQueue/HitBuffer/RNG, UBOs)
- [x] Implement `viewport.hpp/.cpp` with `ViewportEngine`:
  - [x] `initialize()`, `configure()`, `reset_accum()`, `render_frame()`, `accumulating()`
- [x] Implement compute shader MVPs:
  - [x] `raygen.comp`: primary rays (no TAA), RNG init, write PathQueue
  - [x] `intersect_sdf.comp`: basic sphere tracing, write HitRecord
  - [x] `shade.comp`: Lambert + env; write radiance via `accumulate.comp`
  - [x] `accumulate.comp`: add to film, increment sample count
- [x] Blender add‑on glue:
  - [x] `engine.py` `view_update`: create core, load JSON scene
  - [x] `view_draw`: call `core.render_viewport_frame()`, blit `get_viewport_pixels()`, `tag_redraw()`
- [ ] Verify: lit SDF sphere renders in viewport; transforms reset accumulation


## Phase 6 — SDF robustness and shading depth (viewport)
- [ ] `intersect_sdf.comp`:
  - [ ] Adaptive `step_safety` scaled by Lipschitz hints
  - [ ] Hit epsilon scale by `t`; separate normal epsilon
  - [ ] `refine_hit()` (secant/Newton; bisection fallback)
  - [ ] `estimate_normal()` via central differences (3–5 taps)
  - [ ] StepCount debug AOV write
- [ ] `shade.comp`:
  - [ ] Add point/spot/area lights; direct lighting with GGX
  - [ ] Soft shadows via `shadow_march.comp`
  - [ ] AO pass with short SDF probes
  - [ ] Debug views: Beauty, Albedo, Normal, Depth, AO, StepCount
- [ ] TAA + resolution scaling:
  - [ ] `taa.comp` with history validation and neighborhood clamp
  - [ ] Dynamic resolution scaling under motion


## Phase 7 — Final renderer MVP (GPU wavefront)
- [ ] Implement `final.hpp/.cpp` `FinalEngine`:
  - [ ] `begin(scene, size, final, sdf)`, `tick()`, `readback_tiles()`, `progress()`, `cancel()`
  - [ ] TileScheduler (tile list, per‑tile samples/variance)
- [ ] Wavefront passes:
  - [ ] `raygen.comp` (tiling + subpixel jitter + RNG seeds)
  - [ ] `intersect_sdf.comp` (reuse viewport)
  - [ ] `shade.comp` (diffuse + GGX VNDF, Fresnel lobe select)
  - [ ] NEE to lights and env (MIS balance)
  - [ ] Russian roulette after `rr_start`
  - [ ] `path_compact.comp` (remove terminated paths)
  - [ ] `accumulate.comp` (Combined, Albedo, Normal, Depth)
  - [ ] `variance.comp` (per‑pixel variance)
- [ ] Blender integration: progressive updates with `begin_result`/`update_result`/`end_result`
- [ ] Output: `exr_writer.cpp` multilayer EXR; verify channel names


## Phase 8 — Acceleration: BVH and bound grids
- [ ] CPU Object BVH (`bvh.hpp/.cpp`): SAH build over `Object.world_bounds`
- [ ] Upload BVH to GPU; candidate list SSBO or in‑kernel filter
- [ ] `intersect_sdf.comp`: skip‑to‑bound when outside AABBs; test only candidates
- [ ] Bound grids:
  - [ ] `build_bound_grid.comp`: lower bounds |d| per object; mip chain
  - [ ] Integrate to inflate steps and skip empty space
  - [ ] Debug AOV: step reduction heatmap; verify no misses


## Phase 9 — Materials, BSDFs, textures
- [ ] Expand `Material` to principled‑ish subset (base_color, metallic, roughness, spec_ior, transmission, ior, emission, opacity, normal_strength, triplanar_scale)
- [ ] `brdf.glsl`: GGX VNDF, Fresnel, microfacet transmission
- [ ] `triplanar.glsl` + `noise.glsl`: triplanar, Perlin/simplex/Worley, FBM, mixes, ramps
- [ ] `shade.comp`: energy‑conserving layered BSDF; texture sampling (2D/3D) with triplanar; normal mapping
- [ ] Texture LODs via ray differentials; triplanar anisotropy tweak


## Phase 10 — Viewport Interactive Path
- [ ] `ViewportEngine` mode switch (Interactive / InteractivePath)
- [ ] InteractivePath: 2–3 bounces with NEE; limited MIS
- [ ] Temporal‑spatial denoise (`denoise_atrous.comp`) after N frames when static
- [ ] Preserve AOVs (Normal/Albedo) as denoise guides
- [ ] Wire quality presets to step counts, shadow/AO steps, bounce limits


## Phase 11 — SDF → Mesh (GPU) and Mesh → SDF (CPU)
- [ ] SDF → Mesh (compute):
  - [ ] `sdf_sample_grid.comp` samples in AABB
  - [ ] `mc_classify.comp` → `mc_prefixsum.comp` → `mc_generate.comp`
  - [ ] `convert_sdf_to_mesh.cpp` to orchestrate and readback CPU mesh
- [ ] Mesh → SDF (CPU MVP):
  - [ ] `convert_mesh_to_sdf.cpp` (voxelizer + closest triangle; sign by winding/parity)
  - [ ] Upload as 3D texture; integrate as `VolumeSDF` node


## Phase 12 — Volumetrics (planned)
- [ ] Add SDF volume nodes to IR + codegen (shell fog, heterogeneous 3D texture)
- [ ] Implement delta/ratio tracking (medium scattering, transmittance)
- [ ] Env + volume MIS; HG phase; single scattering (viewport), multi (final)


## Phase 13 — Denoising and adaptive sampling polish
- [ ] `variance.comp` + on‑GPU adaptive sampler (stop when noise < target or max samples)
- [ ] `denoise.cpp`: CPU OIDN for final (Albedo/Normal guides); LDR preview on freeze
- [ ] `denoise_atrous.comp`: iterations/sigma params; guard by variance and motion masks


## Phase 14 — Blender add‑on: properties, panels, operators, passes
- [ ] `properties.py`: `SDFXRenderSettings`, `SDFXSDFSettings`, `SDFXViewportSettings`, `SDFXConversionSettings`
- [ ] `panels.py`: Render Properties (Integrator/SDF/Performance/AOV/Denoise), viewport popover, object panel
- [ ] `aovs.py`: register passes (Combined, Diffuse/Glossy/Transmission dir/ind, Emission, Albedo, Normal, Depth, IDs)
- [ ] `operators.py`: `SDFX_OT_convert_sdf_to_mesh`, `SDFX_OT_convert_mesh_to_sdf`, `SDFX_OT_reset_accumulation`
- [ ] `depsgraph_sync.py`: JSON serialization; SDFGraph embedding; diff + upload; shader rebuild on graph hash change


## Phase 15 — Parity, validation, and debug tooling
- [ ] Debug AOVs/views: StepCount, Distance, MissReason
- [ ] `ray_debug.comp` to visualize rays and hit/miss
- [ ] Golden test scenes: primitives, CSG smooth, displacement, thin features, fractal DE; Cornell box, glossy spheres, glass, fog
- [ ] `sdfx_tests`:
  - [ ] `test_codegen_primitives`
  - [ ] `test_intersect_accuracy`
  - [ ] `test_bvh_bounds`
  - [ ] `test_bound_grid`
  - [ ] `test_mc_pipeline`
- [ ] Performance baselines: log steps/ray, rays/s, ms/frame; perf runner + CSV


## Phase 16 — EXR/AOV polish and color management
- [ ] `exr_writer.cpp`: multilayer EXR with correct channel names + view transform metadata
- [ ] Verify Blender view transform in viewport (linear floats from core; Filmic display)
- [ ] Validate AOVs in Blender Compositor; ensure integer ID buffers (r32u) or safe conversion


## Phase 17 — Stability, memory, and UX polish
- [ ] Graceful cancel for `FinalEngine::cancel_final()`; handle Blender stop render
- [ ] Memory budgets: tile‑based final; free transient buffers promptly
- [ ] Half‑float film for beauty; float for utility buffers
- [ ] Error handling: surface shader compile errors to Blender; device lost recovery
- [ ] Save/load caches: shader pipeline cache (IR hash); Mesh↔SDF caches with invalidation


## Phase 18 — Optional portability backends
- [ ] OpenGL compute fallback (shared GLSL kernels)
- [ ] Metal backend (native or translation) with `IBackend` abstraction


## Phase 19 — Documentation and examples
- [ ] Quick‑start: install add‑on, select `SDFX` engine, render first SDF scene
- [ ] Example `.blend` files (SDF nodes, materials, lights, SDF→Mesh)
- [ ] Dev docs: adding SDF nodes to IR/codegen; adding new AOV or BSDF lobe


## Quick per‑file implementation checklist (selected)
- [x] `include/sdfx/api.hpp`, `src/api.cpp`: `Core` API (load_scene, begin_final_render, configure_viewport, render_viewport_frame, readback_tiles, write_exr)
- [x] `include/sdfx/viewport.hpp`, `src/viewport.cpp`: `ViewportEngine` state and dispatch order
- [ ] `include/sdfx/final.hpp`, `src/final.cpp`: `FinalEngine` tile scheduler + adaptive sampling buffers
- [x] `include/sdfx/sdf_graph.hpp`, `src/sdf_graph.cpp`: nodes, hash, bounds
- [x] `include/sdfx/sdf_codegen.hpp`, `src/sdf_codegen.cpp`: generate `sd_scene()` GLSL; cache by hash
- [ ] `shaders/common/sdf_lib.glsl`, `csg.glsl`, `noise.glsl`, `triplanar.glsl`, `brdf.glsl`, `light.glsl`, `rng.glsl`, `sampling.glsl`: helper libs implemented
- [x] `shaders/compute/*`: all kernels filled; buffer layouts and UBOs match C++ (MVP placeholders)
- [x] `blender_addon/engine.py`: `render`, `view_update`, `view_draw` with progressive updates and viewport blit (stub bridge)
- [x] `blender_addon/depsgraph_sync.py`: JSON scene serialization; SDFGraph embedding (MVP)
- [x] `blender_addon/properties.py`, `panels.py`, `aovs.py`, `operators.py`: UI + operators wired to `Core` (MVP)


## Verification gates (must pass before proceeding)
- [ ] Gate A: Viewport Interactive MVP renders a lit sphere at 60–120 FPS at 1080p with simple AO and soft shadow
- [ ] Gate B: Final renderer produces a clean Cornell box (diffuse); EXR loads with correct AOVs
- [ ] Gate C: BVH + bound grid cuts step counts by >40% on sparse scene; no misses for thin features
- [ ] Gate D: Interactive Path viewport visually matches final within small tolerance at same samples/bounces
- [ ] Gate E: SDF→Mesh outputs smooth sphere with correct normals; Mesh→SDF voxelizer yields narrow‑band volume that renders in viewport and final