#include "sdfx/shader_manager.hpp"
#include "sdfx/log.hpp"

namespace sdfx {

std::vector<uint32_t> ShaderManager::get_or_compile(const ShaderKey& key,
                                                    const std::string& glsl_source,
                                                    const std::string& entry_point) {
    (void)glsl_source; (void)entry_point;
    Logger::instance().log(LogLevel::Info, "ShaderManager stub compile: " + key.name);
    // Return an empty blob as a placeholder; real implementation will use glslang to produce SPIR-V
    return {};
}

} // namespace sdfx
