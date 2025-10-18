#pragma once
#include <string>
#include <cstdint>

namespace sdfx {

class SDFGraph; // fwd decl

class SDFCodegen {
public:
    // Generate minimal GLSL for sd_scene() and optionally write it to a file.
    // Returns the generated source as a string.
    std::string generate_glsl(const SDFGraph& graph,
                              const std::string& entry_name = "sd_scene");

    // Convenience helper to write the generated code to a file path.
    bool write_to_file(const std::string& path, const std::string& glsl_source);

    uint64_t last_hash() const { return last_hash_; }
private:
    uint64_t last_hash_{0};
};

} // namespace sdfx
