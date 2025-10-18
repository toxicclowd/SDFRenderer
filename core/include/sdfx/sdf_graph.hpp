#pragma once
#include <vector>
#include <cstdint>

namespace sdfx {

enum class NodeType : uint32_t { Sphere, Box, Union, Transform };

struct SDFNode {
    NodeType type{NodeType::Sphere};
    int first_child{-1};
    int child_count{0};
    int material_id{0};
    float params0[4]{0,0,0,0};
    float params1[4]{0,0,0,0};
    float params2[4]{0,0,0,0};
};

class SDFGraph {
public:
    std::vector<SDFNode> nodes;
    int root_id{-1};
    uint64_t hash() const; // stub for now
};

} // namespace sdfx
