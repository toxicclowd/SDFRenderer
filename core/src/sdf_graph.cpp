#include "sdfx/sdf_graph.hpp"

namespace sdfx {

uint64_t SDFGraph::hash() const {
    // Simple placeholder hash; replace with xxHash64 when dependency is added
    uint64_t h = 1469598103934665603ull;
    h ^= static_cast<uint64_t>(nodes.size()) + 0x9e3779b97f4a7c15ull + (h<<6) + (h>>2);
    h ^= static_cast<uint64_t>(root_id >= 0 ? root_id : 0) + 0x9e3779b97f4a7c15ull + (h<<6) + (h>>2);
    return h;
}

} // namespace sdfx
