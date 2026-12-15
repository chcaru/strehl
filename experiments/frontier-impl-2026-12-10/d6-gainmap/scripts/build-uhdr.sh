#!/bin/sh
# Build libultrahdr v2.0.2 (Apache-2.0 / MIT) and its sample app in scratch, with libjpeg-turbo built from
# source. libheif (LGPL) and SMPTE 2094-50 are switched off. Both gain-map metadata forms are written
# (ISO 21496-1 and the Ultra HDR XMP), so that older readers find one.
CMAKE="/c/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe"
T=/c/strehl-scratch/impl/d6-gainmap/tools
"$CMAKE" -S "$T/libultrahdr-src" -B "$T/uhdr-build" -G "Visual Studio 17 2022" -A x64 \
  -DUHDR_BUILD_DEPS=ON -DUHDR_ENABLE_HEIF=OFF -DUHDR_ENABLE_SMPTE2094_50=OFF \
  -DUHDR_WRITE_XMP=ON -DUHDR_WRITE_ISO=ON -DUHDR_BUILD_EXAMPLES=ON -DUHDR_ENABLE_INSTALL=OFF \
  -DBUILD_SHARED_LIBS=OFF
echo "configure exit $?"
"$CMAKE" --build "$T/uhdr-build" --config Release -j 8
echo "build exit $?"
