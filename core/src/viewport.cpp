#include "sdfx/viewport.hpp"
#include "sdfx/api.hpp"

namespace sdfx {

ViewportEngine::ViewportEngine() = default;
ViewportEngine::~ViewportEngine() = default;

void ViewportEngine::configure(Size2i size, const ViewportSettings& /*vp*/, const SdfSettings& /*sdf*/) {
    size_ = size;
    frame_index_ = 0;
    accumulation_active_ = false;
}

void ViewportEngine::reset_accum() {
    frame_index_ = 0;
    accumulation_active_ = false;
}

void ViewportEngine::render_frame() {
    // Stub: mark accumulation active for one frame
    accumulation_active_ = true;
    ++frame_index_;
}

bool ViewportEngine::accumulating() const {
    return accumulation_active_;
}

} // namespace sdfx
