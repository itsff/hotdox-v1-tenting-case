#!/bin/sh
# SPDX-License-Identifier: MIT
# Rebuild every CAD and STL file from the generator scripts, then compare with the files in cad/, print/ and test-prints/.
# Needs FreeCAD 1.0 (freecadcmd on PATH). Output goes to build/ and the shipped files are not touched.
set -e
cd "$(dirname "$0")"
freecadcmd src/make_joint.py 2>&1 | grep -q "PASS JOINT" || { echo "make_joint.py failed"; exit 1; }
freecadcmd src/make_shell.py 2>&1 | grep -q "SHELLS BUILT" || { echo "make_shell.py failed"; exit 1; }
freecadcmd src/make_tests.py 2>&1 | grep -q "TESTS BUILT" || { echo "make_tests.py failed"; exit 1; }
echo "Built into build/. Comparing STL files with print/ and test-prints/ ..."
python3 tools/compare_stl.py build/print print && echo "print/ matches the generator output." || { echo "print/ differs from the generator output."; exit 1; }
python3 tools/compare_stl.py build/test-prints test-prints && echo "test-prints/ matches the generator output." || { echo "test-prints/ differs from the generator output."; exit 1; }
echo "Checking the shipped CAD files (clashes, screw holes, all 24 leg positions) ..."
freecadcmd src/verify.py 2>&1 | grep -q "PASS ALL" && echo "verify: PASS ALL" || { echo "verify failed"; exit 1; }