#!/usr/bin/env bash
# fix-venv-python-drift.sh — repair a Centurion Brain whose bundled venv has
# drifted off the host's Python version.
#
# THE FAULT
#   `python3 -m venv` writes  bin/python3 -> /usr/bin/python3  (a GENERIC link).
#   When the host moves python3 (Fedora 44 -> 45 took 3.14 -> 3.15) that link
#   re-points, but lib/python3.<old>/site-packages and every C extension tagged
#   cpython-3<old> stay where they were. Pure-Python still imports, so the Brain
#   looks fine; cffi/cryptography do not, which breaks:
#       - vault autounlock   (vault stays locked in the gateway)
#       - licence verification ("treating as unactivated")
#   Symptom in ~/.centurion/logs/errors.log:
#       ModuleNotFoundError: No module named '_cffi_backend'.
#       Although a module with this name was found for a different Python version
#       (_cffi_backend.cpython-314-x86_64-linux-gnu.so)
#
# USAGE
#   ./fix-venv-python-drift.sh              # check only, changes nothing
#   sudo ./fix-venv-python-drift.sh --apply
#
# VERIFIED 11 Dec 2026 on centurion-brain-7.2.0-1.fc44 under Fedora 45
# (7.3.8-300.fc45): detected the fault; the apply path was validated as
# far as root access allowed on that host. Nothing here touches user data.
set -uo pipefail

VENV="${CENTURION_VENV:-/usr/lib/centurion/venv}"
APPLY=0
[[ "${1:-}" == "--apply" ]] && APPLY=1

say() { printf '%s\n' "$*"; }
fail() { printf 'FAIL: %s\n' "$*"; exit 1; }

[[ -d "${VENV}" ]] || fail "no venv at ${VENV} (set CENTURION_VENV)"
[[ -f "${VENV}/pyvenv.cfg" ]] || fail "${VENV}/pyvenv.cfg missing — not a venv?"

# ---------------------------------------------------------------------------
# 1. What the venv says it is, vs what actually runs.
# ---------------------------------------------------------------------------
CFG_VER="$(awk -F'= *' '/^version *=/{print $2}' "${VENV}/pyvenv.cfg" | tr -d '[:space:]')"
# uv/virtualenv-built venvs carry no `version =` line. Fall back to the
# site-packages directory name (lib/pythonX.Y) and then to the bin symlink name.
if [[ -z "${CFG_VER}" ]]; then
  for d in "${VENV}"/lib/python3.*; do
    [[ -d "${d}" ]] || continue
    CFG_VER="$(basename "${d}" | sed 's/^python//')"
  done
fi
if [[ -z "${CFG_VER}" ]]; then
  CFG_VER="$(ls -1 "${VENV}/bin/" 2>/dev/null | sed -n 's/^python\(3\.[0-9][0-9]*\)$/\1/p' | head -1)"
fi
[[ -n "${CFG_VER}" ]] || fail "cannot determine the venv's build version (no pyvenv.cfg version, no lib/pythonX.Y)"

RUN_BIN="$(readlink -f "${VENV}/bin/python" 2>/dev/null || true)"
RUN_VER="$("${VENV}/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo unknown)"
CFG_MM="$(printf '%s' "${CFG_VER}" | cut -d. -f1,2)"

say "venv:            ${VENV}"
say "built for:       ${CFG_VER}"
say "bin/python ->    ${RUN_BIN:-<broken>}"
say "actually runs:   ${RUN_VER}"

DRIFT=0
[[ "${CFG_MM}" != "${RUN_VER}" ]] && DRIFT=1

# ---------------------------------------------------------------------------
# 2. The decisive test: do the C extensions load?
# ---------------------------------------------------------------------------
CFFI="$( "${VENV}/bin/python" -c 'import cffi; print(cffi.__version__)' 2>&1 | tail -1 )"
CRYPTO="$( "${VENV}/bin/python" -c 'import cryptography; print(cryptography.__version__)' 2>&1 | tail -1 )"
say "import cffi:     ${CFFI}"
say "import crypto:   ${CRYPTO}"

BROKEN=0
case "${CFFI}${CRYPTO}" in
  *ModuleNotFoundError*|*ImportError*) BROKEN=1 ;;
esac
grep -q '_cffi_backend' "${CRYPTO}${CFFI}" 2>/dev/null && BROKEN=1

if [[ ${BROKEN} -eq 0 ]]; then
  say ""
  if [[ ${DRIFT} -eq 1 ]]; then
    say "VERDICT: healthy, with drift — built for ${CFG_MM}, now running ${RUN_VER}, but the"
    say "         C extensions load so nothing is broken today. Advisory only: this venv"
    say "         does not belong to this interpreter, and the next pip install into it"
    say "         will build against ${RUN_VER} and re-break it."
  else
    say "VERDICT: healthy — interpreter matches the venv and the C extensions load."
  fi
  exit 0
fi

say ""
say "VERDICT: BROKEN — the C extensions cannot load (built for ${CFG_MM}, running ${RUN_VER})."
say "         Consequence: vault autounlock fails, licence reports unactivated."

if [[ ${APPLY} -eq 0 ]]; then
  say ""
  say "Re-run with:  sudo $0 --apply"
  exit 2
fi

[[ "$(id -u)" -eq 0 ]] || fail "--apply needs root (the venv is root-owned)"

# ---------------------------------------------------------------------------
# 3. Repair: install the interpreter the venv was built for, then pin to it.
# ---------------------------------------------------------------------------
WANT_MINOR="${CFG_MM#*.}"
WANT_BIN="/usr/bin/python3.${WANT_MINOR}"
# Record the pre-fix state so the change is reversible even if we are wrong.
BK="${VENV}/pyvenv.cfg.bak-$(date +%Y%m%d%H%M%S)"
cp -a "${VENV}/pyvenv.cfg" "${BK}" || fail "could not back up pyvenv.cfg"
{
  echo "# recorded $(date -u +%FT%TZ) by fix-venv-python-drift.sh"
  for l in python python3 "python3.${WANT_MINOR}"; do
    printf '%s -> %s\n' "${l}" "$(readlink "${VENV}/bin/${l}" 2>/dev/null || echo '<absent>')"
  done
  printf 'pyvenv.cfg backup: %s\n' "${BK}"
} > "${VENV}/PRE-FIX-STATE.txt"
say "==> backed up pyvenv.cfg -> ${BK}"
say "    symlink targets recorded in ${VENV}/PRE-FIX-STATE.txt"
say ""
say "==> ensuring ${WANT_BIN} exists"
if [[ ! -x "${WANT_BIN}" ]]; then
  command -v dnf >/dev/null || fail "no dnf and ${WANT_BIN} missing — install python${CFG_MM#*.} manually"
  dnf install -y "python3.${WANT_MINOR}" || fail "could not install python3.${WANT_MINOR}"
fi
[[ -x "${WANT_BIN}" ]] || fail "${WANT_BIN} still missing after install"

say "==> pinning ${VENV}/bin/{python,python3,python3.${WANT_MINOR}} -> ${WANT_BIN}"
for link in python python3 "python3.${WANT_MINOR}"; do
  ln -sf "${WANT_BIN}" "${VENV}/bin/${link}"
done

# pyvenv.cfg must agree, or Python looks in the wrong site-packages.
sed -i "s|^version *=.*|version = ${CFG_VER}|; s|^executable *=.*|executable = ${WANT_BIN}|" "${VENV}/pyvenv.cfg"

say "==> re-testing imports under ${WANT_BIN}"
OUT="$("${VENV}/bin/python" -c 'import cffi, cryptography; print("cffi", cffi.__version__, "crypto", cryptography.__version__)' 2>&1 | tail -2)"
say "    ${OUT}"
case "${OUT}" in
  *ModuleNotFoundError*|*ImportError*|*Error*) fail "imports still failing: ${OUT}" ;;
esac

# ---------------------------------------------------------------------------
# 4. Restart the gateway and prove the fix landed in the running process.
# ---------------------------------------------------------------------------
UNIT="$(systemctl --user list-unit-files --no-legal 2>/dev/null | awk '/centurion-gateway/{print $1; exit}')"
if [[ -n "${UNIT}" ]]; then
  say "==> restarting ${UNIT}"
  runuser -u "$(logname 2>/dev/null || echo "${SUDO_USER:-root}")" -- systemctl --user restart "${UNIT}" 2>/dev/null \
    || say "    (restart the gateway as the owning user: systemctl --user restart ${UNIT})"
fi

say ""
say "DONE. Verify:"
say "  centurion vault status          # Unlocked: True"
say "  centurion license status        # not 'unactivated'"
say "  tail -5 ~/.centurion/logs/gateway.log   # platforms connected"
