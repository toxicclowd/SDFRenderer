#pragma once
#include <string>
#include <vector>
#include <cstdint>

namespace sdfx {

struct ShaderKey {
    std::string name;
    uint64_t defines_hash{0};
    uint64_t scene_hash{0};
};

class ShaderManager {
public:
    // Scaffold stub: returns a fake SPIR-V blob (empty) and records the intent.
    std::vector<uint32_t> get_or_compile(const ShaderKey& key,
                                         const std::string& glsl_source,
                                         const std::string& entry_point = "main");
};

} // namespace sdfx
