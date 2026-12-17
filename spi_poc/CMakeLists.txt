cmake_minimum_required(VERSION 3.16)
project(SpiUnitTestPOC LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# Fetch GoogleTest automatically (works out of the box)
include(FetchContent)
FetchContent_Declare(
    googletest
    GIT_REPOSITORY https://github.com/google/googletest.git
    GIT_TAG        release-1.14.0
)
FetchContent_MakeAvailable(googletest)
add_library(spi_controller
    spi_controller.cpp
)
target_include_directories(spi_controller
    PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}
)
add_executable(spi_tests
    test_spi_controller.cpp
)
target_link_libraries(spi_tests
    PRIVATE
    spi_controller
    gtest_main
    gmock
)
if(MSVC)
  target_compile_options(spi_controller PRIVATE /W4 /WX /O0 /Zi /DDEBUG)
  target_compile_options(spi_tests PRIVATE /W4 /WX /O0 /Zi /DDEBUG)
else()
  target_compile_options(spi_controller PRIVATE -Wall -Wextra -Werror --coverage -O0 -g)
  target_compile_options(spi_tests PRIVATE -Wall -Wextra -Werror --coverage -O0 -g)
  target_link_options(spi_tests PRIVATE --coverage)
endif()
enable_testing()
add_test(
    NAME SpiControllerTests
    COMMAND spi_tests
)