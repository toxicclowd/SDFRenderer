cmake_minimum_required(VERSION 3.20)
project(SDFRenderer LANGUAGES CXX)

# Top-level CMake driving the native core. The Blender add-on lives in blender_addon/ (Python)
# and uses the native core via a Python extension in future iterations.

add_subdirectory(core)
