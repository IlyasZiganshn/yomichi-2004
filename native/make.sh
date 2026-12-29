#!/bin/sh
set -eu
cd "$(dirname "$0")"
${CXX:-c++} -std=c++17 -O3 -pthread -Wall -Wextra -Wpedantic transport.cpp -o transport
