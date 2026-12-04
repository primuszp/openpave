cmake_minimum_required(VERSION 3.16)
project(openpave LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

if (WIN32)
  set(OPENPAVE_CONFIG_HEADER "${CMAKE_CURRENT_SOURCE_DIR}/include/config-win32.h")
else()
  set(OPENPAVE_CONFIG_HEADER "${CMAKE_CURRENT_SOURCE_DIR}/include/config.h")
endif()

function(openpave_apply_common_settings target_name)
  target_include_directories(${target_name} PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/include
    ${CMAKE_CURRENT_SOURCE_DIR}/src
    ${CMAKE_CURRENT_SOURCE_DIR}/libop
  )

  # The original build relied on a pre-included config header for macros
  # like BEGIN_C_DECLS and OP_EXPORT.
  if (CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    target_compile_options(${target_name} PRIVATE -include ${OPENPAVE_CONFIG_HEADER})
  elseif (MSVC)
    target_compile_options(${target_name} PRIVATE /FI${OPENPAVE_CONFIG_HEADER})
  endif()

  if (WIN32)
    target_compile_definitions(${target_name} PRIVATE BUILD_DLL WIN32)
    if (MINGW)
      target_link_options(${target_name} PRIVATE -static -static-libgcc -static-libstdc++)
    endif()
  elseif (APPLE)
    target_compile_definitions(${target_name} PRIVATE DARWIN)
  endif()
endfunction()

set(OP_CORE_SOURCES
  src/linalg.cpp
  src/numerics.cpp
  src/statistics.cpp
  src/thermal.cpp
  src/pavement.cpp
)

set(OP_SOURCES
  ${OP_CORE_SOURCES}
  libop/libop.cpp
)

add_library(op SHARED ${OP_SOURCES})
openpave_apply_common_settings(op)

if (APPLE)
  set(CMAKE_BUILD_WITH_INSTALL_RPATH ON)
  set_target_properties(op PROPERTIES
    OUTPUT_NAME "op"
    MACOSX_RPATH ON
    INSTALL_NAME_DIR "@rpath"
  )
elseif (WIN32)
  set_target_properties(op PROPERTIES
    OUTPUT_NAME "libop64"
    PREFIX ""
  )
endif()

# FEM3D library (C-API wrapper)
add_library(fem3d SHARED
  fem3d/fem3d.cpp
  ${OP_CORE_SOURCES}
)

target_include_directories(fem3d PRIVATE
  ${CMAKE_CURRENT_SOURCE_DIR}/fem3d
)
openpave_apply_common_settings(fem3d)

# Regression build: poisons spare mesh-level capacity (see tests/test_fem3d_mesh.py).
option(OPENPAVE_TEST_POISON_LEVEL_TAIL "Build fem3d with the mesh-level poison check" OFF)
if (OPENPAVE_TEST_POISON_LEVEL_TAIL)
  target_compile_definitions(fem3d PRIVATE OPENPAVE_TEST_POISON_LEVEL_TAIL)
endif()

if (APPLE)
  set_target_properties(fem3d PROPERTIES
    OUTPUT_NAME "fem3d"
    MACOSX_RPATH ON
    INSTALL_NAME_DIR "@rpath"
  )
elseif (WIN32)
  set_target_properties(fem3d PROPERTIES
    OUTPUT_NAME "fem3d"
    PREFIX ""
    WINDOWS_EXPORT_ALL_SYMBOLS ON
  )
endif()
