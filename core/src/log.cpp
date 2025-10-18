#include "sdfx/log.hpp"
#include <iostream>

namespace sdfx {

Logger& Logger::instance() {
    static Logger g;
    return g;
}

void Logger::log(LogLevel level, const std::string& msg) {
    std::lock_guard<std::mutex> lock(mtx_);
    const char* p = level == LogLevel::Info ? "[I]" : level == LogLevel::Warn ? "[W]" : "[E]";
    buffer_.push_back(std::string(p) + " " + msg);
    std::cout << p << " " << msg << std::endl;
}

} // namespace sdfx
