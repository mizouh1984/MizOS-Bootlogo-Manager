#!/bin/bash
set -e
VERSION="${1:-1.1.0}"
PKG="enigma2-plugin-extensions-mizos-bootlogo-manager"
OUT="${PKG}_${VERSION}_all.ipk"

rm -rf build_tmp "$OUT"
mkdir -p build_tmp/CONTROL build_tmp/usr
cp -r CONTROL/* build_tmp/CONTROL/
sed -i "s/^Version: .*/Version: ${VERSION}/" build_tmp/CONTROL/control
cp -r usr/* build_tmp/usr/

echo "2.0" > build_tmp/debian-binary
tar -czf build_tmp/control.tar.gz -C build_tmp/CONTROL .
tar -czf build_tmp/data.tar.gz -C build_tmp usr
(cd build_tmp && ar -r "../$OUT" debian-binary control.tar.gz data.tar.gz)
rm -rf build_tmp
echo "Built: $OUT"
