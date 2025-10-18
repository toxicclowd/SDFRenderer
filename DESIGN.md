SDF Renderer for Blender — GPU‑First Design (Final + Viewport)
1) Goals
GPU-first renderer for SDF scenes that works both as a full offline renderer (F12/CLI) and in the viewport (Rendered shading).
Compute-shader core for everything performance-critical: path tracing, sphere tracing, light sampling, hierarchical SDF bounds, and utilities like SDF→Mesh (and later Mesh→SDF).
Consistent look between viewport and final with shared BSDFs and a single SDF evaluator.
Out of scope (v1)

Full Cycles node parity. We’ll ship an SDF-focused node set + a principled-ish material subset.
Exotic features like hair/particles as native geometry. SDF volumes are supported.
2) GPU backends and compatibility
Primary backend: Vulkan compute (cross‑platform, SPIR‑V).
Fallbacks:
Metal compute on macOS (generated from shared kernel code; either native MSL or via a translation step).
Direct3D12 compute (Windows) if helpful for driver stability.
OpenGL compute as a compatibility fallback where Vulkan/Metal aren’t available.
Blender integration: native C++ core (addon module) owning GPU pipelines; Python add-on handles UI and RenderEngine glue. Asynchronous transfers to Blender buffers for updates.
3) Unified scene and SDF graph
SDF Graph (IR): primitives, CSG (hard/smooth), transforms, repeaters, warps, displacement, SDF volumes (3D textures), fractal/DE nodes.
Each node carries:
distance(p), optional gradient(p), conservative world bounds, Lipschitz/safety factor, material routing.
Codegen:
Fast path: per-scene specialization generates a single sd_scene(p, out material_id) function in GPU code (inlined; minimal branching).
Fallback: data-driven “bytecode” interpreter in compute for very large graphs to avoid compile-time blowups.
Materials: principled-ish subset (base color, metallic, roughness, specular IOR, transmission + IOR, emission, opacity cutout, normal strength). Triplanar by default; per-material transform scale/rotation.
4) GPU runtime architecture
Wavefront compute pipeline (queue-based), not a single mega-kernel:
Kernels: RayGen, IntersectSDF, Shade+NEE, ShadowMarch, PathCompact, Accumulate, Denoise (optional), Post/Composite.
Global resources (SSBOs/UAVs): path queues, hit records, RNG states, material tables, lights, SDF node buffers, light alias tables, blue/noise textures.
Film/AOVs in half/float textures; variance/moments buffers for adaptive sampling and denoise.
Asynchronous I/O:
Final render: tiled or full-frame accumulation on GPU; periodic async readback to CPU for Image Editor updates; multilayer EXR write at end.
Viewport: persistent GPU buffers; only the presentable color is blitted. Tag redraw while accumulating.
5) SDF intersection and acceleration (GPU)
Sphere tracing with adaptive stepping
t += k * d where k in [0.7, 1.0], reduced near smooth-CSG, displacement, and warps using per-subtree Lipschitz hints.
Hit epsilon scaled by t and scene scale; separate normal epsilon.
Root polish: secant/Newton refinement on bracketed hits; bisection fallback for robustness.
Hierarchical empty‑space acceleration
Macrocell distance grid (3D texture): GPU-precomputed lower bounds of |distance| in a coarse grid over each object. Use to:
Skip large empty regions.
Inflate safe steps (cone-stepping style) while guaranteeing no miss.
Mipmapped bound grid to guide larger steps when far.
Object-level BVH
SAH BVH over SDF object AABBs; ray culls non-overlapping objects.
Sphere tracing consults nearest potentially-hit objects only; skip-to-bound logic when outside all AABBs.
Gradient/normal
Central differences (3–6 taps); step size tied to hit epsilon and ray cones.
Stable normal sampling offsets when displacement/warps are active.
6) Integrators
Final renderer (path tracer, GPU)

NEE + MIS to all light types (point, spot, rect/ellipse area, directional/sun, HDRI env with alias-table importance; portals optional).
Russian roulette after depth 3–5. Transmission/glossy sampling with Fresnel-based lobe selection.
Volumes: SDF volumes with delta tracking (heterogeneous) and HG phase; transmittance evaluated with ratio tracking.
Adaptive sampling driven by per-pixel variance; deterministic Sobol/Owen sampling per frame.
Optional radiance/sample clamping to tame fireflies; denoising via OIDN (CPU) or a lightweight GPU A‑Trous when requested.
Viewport integrators (compute)

Interactive (default): single-bounce shading with:
Soft shadows via shadow-march, AO, environment lighting, SSR-like single reflection via SDF march, TAA + upscaling.
Interactive Path: 2–3 bounces path tracing on GPU with NEE and limited MIS; progressive accumulation; temporal-spatial denoise for stability.
Performance features:
Dynamic resolution scaling under motion; lock to native res when stable.
History validation with depth/normal thresholds + neighborhood clamping.
Checkerboard/interleaved sampling with blue-noise sequences.
Consistency

Same sd_scene and BSDF code across modes. Viewport modes use the same lobes; differ only in bounce/step budgets and post-processing.
7) Lights and environment (GPU)
Light buffers: packed structs (type, transform, color, size, flags).
Environment:
Precompute 2D alias table (compute) for importance; hierarchical mip for filtered lookups.
Optional portals for interiors; simple viewport fallback.
8) SDF→Mesh (compute) and Mesh→SDF
SDF→Mesh (GPU-first)

Use Marching Cubes for v1; Dual Contouring (with Hermite data from SDF gradients) later for sharper features.
Pipeline:
Bounds selection: world AABB from SDF object or user-defined.
Sample SDF on a uniform grid (compute). Optionally sample gradients for smoother normals.
Classify cells, write triangle counts; parallel prefix sum (scan) to allocate output.
Emit triangles into a GPU vertex/index buffer; compute normals (from gradients or geometric).
Read back or stage-through to Blender Mesh. Optional GPU decimation/smoothing step.
Controls: grid resolution/voxel size, narrow band width, adaptivity threshold (skip low-curvature areas at high res), clamp thin features.
Mesh→SDF (GPU optional, CPU fallback)

v1 fallback: CPU voxelizer to narrow-band SDF (OpenVDB or custom) for reliability and memory efficiency.
GPU path (later):
Build a BVH for the mesh (GPU or CPU-built then uploaded).
For each grid sample, compute signed distance via closest‑point query to triangles; sign via winding or ray parity.
Write to 3D texture; optionally build distance bound mip chain.
Both paths integrate as a “Volume SDF” node in the graph and can be cached to disk.
9) AOVs and color
Beauty + components: Diffuse/Glossy/Transmission (Direct/Indirect), Emission.
Utility: Albedo, Normal (world), Depth, Position, Roughness/Metallic, Object/Material ID, Motion vectors. Cryptomatte later.
Denoising guides: Albedo, Normal, Variance.
Color management: render in linear scene‑referred; Blender handles the view transform (Filmic, etc.). Final outputs as multilayer EXR (16f/32f).
10) Blender integration
RenderEngine:
render(depsgraph): GPU path tracer; progressive updates via begin_result/update_result/end_result; async readback; denoise at end if requested.
view_update/view_draw: create/refresh GPU pipelines and buffers; run compute passes; present to viewport; self.tag_redraw() while accumulating.
Scene sync:
Walk depsgraph.object_instances; capture transforms, graph references, visibility, motion samples.
Build SDF IR; hash for shader specialization cache; upload to SSBOs or trigger shader recompile.
Lights/env/camera parameters and motion.
Pass registration: register_pass for AOVs; final writes multilayer EXR; viewport exposes a subset of debug views.
11) Memory layout and budgets
Film/AOV buffers: half-float for beauty, float for utility/variance; tiled to reduce peak memory if needed.
Path queues: sized to active tile or viewport resolution; compaction every bounce.
SDF data: node tables, bound grids (mipmapped), 3D noise/volume textures.
Asynchronous staging buffers for readback to avoid stalls.
12) Settings (UI)
Render (Final)

Samples or time limit; adaptive sampling target noise; max bounces (diffuse/glossy/transmission/volume); NEE/MIS toggles; clamping.
SDF
Max steps, max distance, hit/normal epsilon, refinement steps, displacement quality, smooth-CSG quality, per-object “thin feature” hint.
Acceleration
Bound grid resolution/levels, BVH build quality, rebuild thresholds.
Viewport
Mode: Interactive / Interactive Path; resolution scale; TAA; shadow/AO quality; reflection budget; denoise on freeze.
Conversion
SDF→Mesh: voxel size or target faces; narrow band width; gradient normals; adaptivity.
Mesh→SDF: voxel size; band width; cache options.
AOV/Denoise
Enable passes; denoiser choice; export albedo/normal.
13) Implementation plan (GPU-first)
Phase 0 — Foundations (weeks 1–3)

Native C++ core with GPU backend abstraction (Vulkan first) and Python RenderEngine glue.
GPU resource manager, async staging/readback, basic shader compilation + caching.
Minimal SDF evaluator codegen to a single compute header; analytic primitives + CSG + transforms.
Phase 1 — Viewport MVP (weeks 4–8)

Compute-based fullscreen sphere tracer: Interactive mode (single-bounce lighting, AO, soft shadows, env).
TAA, resolution scaling, accumulation/reset logic, a couple of debug views (Depth/Normal/Step Count).
Color management integration with Blender.
Phase 2 — Final Renderer MVP (weeks 9–14)

GPU wavefront path tracer: RayGen → IntersectSDF → Shade+NEE → Shadow → Accumulate.
Materials: diffuse + GGX + emission; environment and area lights; variance/adaptive sampling; AOVs (Beauty, Albedo, Normal, Depth).
Async updates to Image Editor; EXR write; optional CPU OIDN at end.
Phase 3 — Acceleration and fidelity (weeks 15–20)

Object BVH and skip‑to‑bound logic; hierarchical bound grid build (compute).
Root polishing; robust normals; displacement and smooth-CSG quality.
Viewport Interactive Path mode (2–3 bounces); temporal-spatial denoise.
Phase 4 — Conversion and volumes (weeks 21–26)

SDF→Mesh (compute): MC pipeline with scan; import to Blender Mesh.
Mesh→SDF CPU voxelizer; 3D texture upload; cache and invalidation.
Volumetric SDFs with delta tracking; emission volumes.
Phase 5 — Polish and portability (weeks 27+)

Environment importance (alias table), portals; light sampling polish.
Cryptomatte; better AOV set; performance tuning; Metal/DX12 backends.
Docs, examples, CI.
14) Risks and mitigations
Cross‑backend shader complexity: keep a small, well-tested kernel library; generate per-scene code in a confined header; compile cache keyed by IR hash.
Large SDF graphs compiling slowly: offer interpreter fallback; split code into callable chunks; reuse precompiled libraries for common nodes.
Missed thin features: conservative step scaling + mandatory root polish near low distances; per-material minimum thickness hint; debug heatmaps (step count, miss).
Viewport vs final mismatch: single shared SDF evaluator and BSDFs; lock viewport presets to a subset of final features; parity tests.
GPU memory pressure: tile-based final rendering; half-float film; streaming bound grids and conversion jobs; free transient buffers promptly.
15) Nice-to-haves (after 1.0)
ReSTIR DI for viewport stability; path guiding for final.
Dual Contouring with Hermite data for higher-quality SDF→Mesh.
GPU denoiser option (NRD) alongside OIDN.
Multi-GPU split-frame or sample-parallel final rendering.