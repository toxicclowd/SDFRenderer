#pragma once

#include <cstdint>
#include <vector>
#include <string>

// Forward declare nlohmann::json to avoid external dependency in scaffold
namespace nlohmann { class json; }

namespace sdfx {

struct Size2i { int w{0}, h{0}; };

struct FinalSettings {
    uint32_t samples{0}, max_bounces{0}, rr_start{0};
    float time_limit_sec{0.0f}, clamp_radiance{0.0f}, target_noise{0.0f};
    bool adaptive_sampling{false}, nee{false}, mis{false}, denoise{false};
};

struct SdfSettings {
    int max_steps{256}, refinement_steps{3}, bound_grid_levels{0};
    float max_distance{1000.0f}, hit_epsilon{1e-4f}, normal_epsilon{2e-4f}, step_safety{0.9f};
    int bound_grid_resolution[3]{32,32,32};
    float thin_feature_hint{0.0f};
};

struct ViewportSettings {
    enum class Mode { Interactive, InteractivePath } mode{Mode::Interactive};
    float resolution_scale{1.0f};
    bool taa{false}, denoise_on_freeze{false};
    int shadow_quality{0}, ao_quality{0}, reflection_budget{0};
    enum class DebugView { Beauty, Albedo, Normal, Depth, AO, StepCount, ID } debug_view{DebugView::Beauty};
};

class Core {
public:
    Core();
    ~Core();

    bool initialize(const char* preferred_backend); // "VULKAN"/"OPENGL"/"AUTO"
    void shutdown();

    void load_scene(const nlohmann::json& scene_desc);
    void unload_scene();

    void begin_final_render(Size2i size, const FinalSettings&, const SdfSettings&);
    bool final_done() const;
    float final_progress() const;
    void cancel_final();

    struct TileResult { int x{0}, y{0}, w{0}, h{0}; std::vector<float> rgba16f; };
    std::vector<TileResult> readback_tiles();
    void denoise_final();
    bool write_exr(const char* filepath, bool half_float);

    void configure_viewport(Size2i size, const ViewportSettings&, const SdfSettings&);
    bool sync_viewport_settings(const ViewportSettings&, const SdfSettings&);
    void reset_viewport_accum();
    void render_viewport_frame();
    bool viewport_accumulating() const;
    bool get_viewport_pixels(std::vector<float>& out_rgba16f);
    uintptr_t viewport_external_texture_handle() const;

private:
    // Minimal stub state to satisfy scaffolding
    bool initialized_{false};
    bool final_active_{false};
    float final_progress_{0.0f};
    bool viewport_accum_{false};
    Size2i viewport_size_;
};

} // namespace sdfx
