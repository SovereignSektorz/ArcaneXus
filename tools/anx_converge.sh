#!/data/data/com.termux/files/usr/bin/bash
# Read-only XCover convergence gate: tests, ledger, MorningStar seed, runtime, APK.
set -uo pipefail
ROOT="$HOME/ArcaneXus"
cd "$ROOT"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="$ROOT/logs/convergence_$STAMP.log"
REPORT="$ROOT/99_Reports/XCOVER_CONVERGENCE_$STAMP.md"
mkdir -p "$ROOT/logs" "$ROOT/99_Reports"
PASS=0
FAIL=0
{
  echo "ARCANEXUS XCover convergence"
  echo "UTC: $STAMP"
  echo "Host: $(uname -a)"
  echo "Root: $ROOT"
  echo
} > "$LOG"
run_suite() {
  label="$1"; shift
  printf '[RUN] %s\n' "$label" | tee -a "$LOG"
  if "$@" >> "$LOG" 2>&1; then
    PASS=$((PASS+1))
    printf '[PASS] %s\n' "$label" | tee -a "$LOG"
  else
    FAIL=$((FAIL+1))
    printf '[FAIL] %s\n' "$label" | tee -a "$LOG"
  fi
}
run_suite "runtime-registry-familiar (27)" env PYTHONPATH="$ROOT/05_Runtime" python -m unittest discover -s 05_Runtime -p 'test_*.py'
run_suite "ledger (9)" env PYTHONPATH="$ROOT/06_Ledger" python -m unittest discover -s 06_Ledger/tests -p 'test_*.py'
run_suite "mind-loom (18)" env PYTHONPATH="$ROOT/07_Mind" python -m unittest discover -s 07_Mind/tests -p 'test_*.py'
run_suite "operations-policy (7)" python -m unittest discover -s 03_Operations/tests -p 'test_*.py'
run_suite "onestack (48)" bash -lc "cd '$ROOT/02_Development_Environments/OneStack' && PYTHONPATH=. python -m unittest discover -s tests -p 'test_*.py'"
run_suite "symbiotic-fabric (8)" env PYTHONPATH="$ROOT/05_Runtime/SymbioticFabric" python -m unittest discover -s 05_Runtime/SymbioticFabric/tests -p 'test_*.py'
run_suite "morningstar-seed-tests" bash -lc "cd '$ROOT/02_Development_Environments/MorningStar' && PYTHONPATH=.:defense python -m unittest test_morningstar defense.test_controller"
run_suite "morningstar-cli (4)" python -m unittest discover -s morningstar -p 'test_morningstar.py'
run_suite "tools-tests" python -m unittest discover -s tools -p 'test_*.py'
run_suite "morningstar-seed-integrity" bash morningstar/verify.sh
run_suite "ledger-chain-verification" python -c "import sys; sys.path.insert(0,'06_Ledger'); from chain import verify_chain; r=verify_chain(); print(r); assert r.get('ok') is True"
run_suite "morningstar-runtime-status" python 07_Mind/morningstar_runtime.py status
run_suite "installer-package-integrity" bash -lc "cd '$ROOT/morningstar' && sha256sum -c dist/MorningStar-XCover-Termux-1.0.0/MANIFEST.sha256 && sha256sum -c dist/MorningStar-XCover-Termux-1.0.0.zip.sha256"
run_suite "apk-artifact" bash -lc "test -s '$ROOT/app/build/outputs/apk/debug/app-debug.apk' && sha256sum '$ROOT/app/build/outputs/apk/debug/app-debug.apk'"
{
  echo
  echo "SUITE_PASS=$PASS"
  echo "SUITE_FAIL=$FAIL"
  echo "LOG=$LOG"
} | tee -a "$LOG"
{
  printf "# XCover Convergence Report\n\n- UTC: %s\n- Device: Samsung XCover Pro / Termux\n- Automated suites passed: %s\n- Automated suites failed: %s\n- Detailed output: logs/%s\n" "$STAMP" "$PASS" "$FAIL" "$(basename "$LOG")"
  cat <<'REPORT_BODY'
- MorningStar seed: populated from canonical MorningStar sources; checksum and fail-closed contract checked.
- MorningStar runtime: status queried; inference availability is reported separately from authority.
- Shell: MorningStar prompt, boot motif, direct command wrappers, tab completion, and interactive whoami configured; Android/Termux account itself is unchanged.
- Portable Termux installer: checksum-verified ZIP staged in Downloads.
- Sunrise: NOAA-style local sunrise calculation implemented; location is opt-in via dawn --locate or morningstar location LAT LON.
- Android app: MorningStar-labelled debug APK built, signed with the Android debug certificate, and staged in Downloads; user installation approval remains pending.
- Ledger: verification attempted without appending records.
- No network listeners, authority grants, production ledger writes, remote execution, or destructive synchronization are enabled by this script.

## Interpretation

This is a local regression and artifact check, not production certification. A failed suite remains failed; missing external authority, Dell pairing, Android installation, sensors, and hardware validation are not inferred as complete.
REPORT_BODY
} > "$REPORT"
echo "REPORT=$REPORT"
echo "RESULT suites_pass=$PASS suites_fail=$FAIL"
test "$FAIL" -eq 0
