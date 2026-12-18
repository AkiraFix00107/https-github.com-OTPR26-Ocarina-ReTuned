if(NOT NRI_SOURCE_DIR)
    message(FATAL_ERROR "NRI_SOURCE_DIR is required")
endif()

set(_patch "${CMAKE_CURRENT_LIST_DIR}/nri_vulkan11.patch")
execute_process(
    COMMAND git apply --check "${_patch}"
    WORKING_DIRECTORY "${NRI_SOURCE_DIR}"
    RESULT_VARIABLE _check
    OUTPUT_QUIET
    ERROR_VARIABLE _check_error)
if(_check EQUAL 0)
    execute_process(
        COMMAND git apply --whitespace=error "${_patch}"
        WORKING_DIRECTORY "${NRI_SOURCE_DIR}"
        RESULT_VARIABLE _apply
        ERROR_VARIABLE _apply_error)
    if(NOT _apply EQUAL 0)
        message(FATAL_ERROR "Could not apply Vulkan 1.1 support to NRI: ${_apply_error}")
    endif()
    return()
endif()

execute_process(
    COMMAND git apply --reverse --check "${_patch}"
    WORKING_DIRECTORY "${NRI_SOURCE_DIR}"
    RESULT_VARIABLE _reverse_check
    OUTPUT_QUIET
    ERROR_QUIET)
if(_reverse_check EQUAL 0)
    return()
endif()

message(FATAL_ERROR "NRI Vulkan 1.1 patch does not match the pinned NRI source: ${_check_error}")