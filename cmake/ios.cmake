# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Meta Platforms, Inc. and affiliates.
#
# CMake toolchain file for iOS builds

set(CMAKE_SYSTEM_NAME iOS)
set(CMAKE_OSX_DEPLOYMENT_TARGET "15.0" CACHE STRING "Minimum iOS deployment target")
set(CMAKE_OSX_ARCHITECTURES "arm64" CACHE STRING "Target architecture")

# This file is read more than once, so it must not append to a cached value.
set(CMAKE_C_FLAGS_INIT "-O2 -Wall -Wextra")
set(CMAKE_CXX_FLAGS_INIT "-O2 -Wall -Wextra")

add_compile_definitions(EAPPS_PLATFORM_IOS=1)
