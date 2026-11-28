#!/usr/bin/env bash
set -euo pipefail

# Build a source tarball and RPM for centurion-desktop from the repo root.
# Usage: brain/linux/packaging/fedora/build-rpm.sh

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
VERSION="$(grep '^version' "${ROOT}/brain/Cargo.toml" | head -1 | sed 's/.*"\(.*\)".*/\1/')"
NAME="centurion-desktop"
TARBALL="${NAME}-${VERSION}.tar.gz"
BUILD_DIR="${ROOT}/brain/linux/packaging/fedora/rpmbuild"

rm -rf "${BUILD_DIR}"
mkdir -p "${BUILD_DIR}/SOURCES" "${BUILD_DIR}/SPECS" "${BUILD_DIR}/BUILD" "${BUILD_DIR}/RPMS" "${BUILD_DIR}/SRPMS"

# Ship only what the spec builds and installs: the workspace, the icons and
# desktop resources (all under brain/) plus the root LICENSE. Tarballing the
# whole checkout pulled in venv/, node_modules/, previous release artifacts in
# brain/linux/dist and the rpmbuild tree itself — and tar would have been
# writing into a directory it was reading from. Patterns are anchored with a
# leading ./ because the members are added as ./LICENSE ./brain.
# %autosetup unpacks into a single top-level directory named
# <name>-<version>, so the members are rewritten from ./ to that prefix.
tar -C "${ROOT}" \
  --exclude='./brain/target' \
  --exclude='./brain/linux/dist' \
  --exclude='./brain/linux/packaging/fedora' \
  --exclude='__pycache__' \
  --transform="s,^\./,${NAME}-${VERSION}/," \
  -czf "${BUILD_DIR}/SOURCES/${TARBALL}" ./LICENSE ./brain

cp "${ROOT}/brain/linux/packaging/fedora/centurion-desktop.spec" "${BUILD_DIR}/SPECS/"

rpmbuild -ba "${BUILD_DIR}/SPECS/centurion-desktop.spec" \
  --define "_topdir ${BUILD_DIR}" \
  --define "version ${VERSION}"

echo
echo "RPM build complete."
find "${BUILD_DIR}/RPMS" -name '*.rpm' -print
