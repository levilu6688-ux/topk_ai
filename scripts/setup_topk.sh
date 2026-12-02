#!/usr/bin/env bash
# Source this file: source scripts/setup_topk.sh
_topk_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export OUTPUT_DIR="${_topk_root}/output"
export TEST_DIR="${_topk_root}/verif/tdl"
export FILELIST_DIR="${_topk_root}/verif/filelist"
export RTL_DIR="${_topk_root}/rtl"
export IP_VERIFY_DIR="${_topk_root}/verif"
export TOOLS_HOME="${_topk_root}/xrun"
alias xr='python3 "${TOOLS_HOME}/xrun.py"'
unset _topk_root
