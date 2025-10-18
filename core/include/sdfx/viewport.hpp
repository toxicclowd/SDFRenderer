#pragma once
#include "sdfx/api.hpp"

namespace sdfx {

class ViewportEngine {
public:
    ViewportEngine();
    ~ViewportEngine();

    void configure(Size2i size, const ViewportSettings& vp, const SdfSettings& sdf);
    void reset_accum();
    void render_frame();
    bool accumulating() const;

private:
    Size2i size_{0,0};
    uint32_t frame_index_{0};
    bool accumulation_active_{false};
};

} // namespace sdfx
