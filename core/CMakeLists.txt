cmake_minimum_required(VERSION 3.20)
project(sdfx_core LANGUAGES CXX)

# Core native library (stub implementation for scaffolding)

add_library(sdfx_core STATIC
    src/api.cpp
    src/log.cpp
    src/utils.cpp
    src/shader_manager.cpp
    src/sdf_graph.cpp
    src/sdf_codegen.cpp
    src/viewport.cpp
)

# Public headers
target_include_directories(sdfx_core
    PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/include
)

# Require C++20
set_target_properties(sdfx_core PROPERTIES
    CXX_STANDARD 20
    CXX_STANDARD_REQUIRED YES
    CXX_EXTENSIONS NO
)

# Optional warnings
if (MSVC)
    target_compile_options(sdfx_core PRIVATE /W4 /permissive-)
else()
    target_compile_options(sdfx_core PRIVATE -Wall -Wextra -Wpedantic)
endif()

# Define stub to conditionally compile placeholder code later
target_compile_definitions(sdfx_core PUBLIC SDFX_STUB_CORE=1)
