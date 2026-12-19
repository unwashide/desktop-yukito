#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
java com.sun.tools.javac.Main -d "$t" tests/{MotionTest,EdgeTest,FrequentTest}.java app/src/main/java/dev/unwashide/yukino/{Motion,EdgeWalk,Frequent}.java
java -cp "$t" dev.unwashide.yukino.MotionTest
java -cp "$t" dev.unwashide.yukino.EdgeTest
java -cp "$t" dev.unwashide.yukino.FrequentTest
