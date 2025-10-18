#pragma once
#include <vector>
#include <cstdint>

namespace sdfx {

class Film {
public:
    void resize(int w, int h) { w_ = w; h_ = h; pixels_.assign(static_cast<size_t>(w)*h*4, 0.0f); }
    void clear() { std::fill(pixels_.begin(), pixels_.end(), 0.0f); }

    int width() const { return w_; }
    int height() const { return h_; }
    const std::vector<float>& pixels() const { return pixels_; }
    std::vector<float>& pixels() { return pixels_; }
private:
    int w_{0}, h_{0};
    std::vector<float> pixels_; // rgba16f equivalent in floats (scaffold)
};

} // namespace sdfx
