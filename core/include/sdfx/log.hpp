#pragma once
#include <string>
#include <mutex>
#include <vector>

namespace sdfx {

enum class LogLevel { Info, Warn, Error };

class Logger {
public:
    static Logger& instance();
    void log(LogLevel level, const std::string& msg);
    const std::vector<std::string>& buffer() const { return buffer_; }
private:
    std::mutex mtx_;
    std::vector<std::string> buffer_;
};

} // namespace sdfx
