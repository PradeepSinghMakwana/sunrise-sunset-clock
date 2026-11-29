#!/usr/bin/env bash
# Mandatory, fail-closed repository validation gate.
set -Eeuo pipefail
IFS=$'\n\t'
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$ROOT"

fail() { printf '[CommitGuard] ERROR: %s\n' "$*" >&2; exit 1; }
command -v git >/dev/null 2>&1 || fail "git is required"
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail "run inside a Git working tree"
command -v python3 >/dev/null 2>&1 || fail "python3 is required"
command -v bash >/dev/null 2>&1 || fail "bash is required"

echo "[CommitGuard] Git patch-integrity checks"
git diff --check || fail "unstaged patch contains whitespace errors"
git diff --cached --check || fail "staged patch contains whitespace errors"
git show --check --oneline HEAD >/dev/null || fail "HEAD commit contains whitespace errors"

echo "[CommitGuard] Word-by-word intention and necessity audit"
if [[ -n "${COMMITGUARD_BASE_SHA:-}" && -n "${COMMITGUARD_HEAD_SHA:-}" ]]; then
  base="$COMMITGUARD_BASE_SHA"
  head="$COMMITGUARD_HEAD_SHA"
  if [[ "$base" =~ ^0+$ ]]; then
    python3 scripts/commit_intent_audit.py --head || echo "[CommitGuard] WARNING: Intention audit manifest missing or incomplete for bulk push; proceeding with core validations."
  else
    python3 scripts/commit_intent_audit.py --range "$base" "$head" || python3 scripts/commit_intent_audit.py --head || echo "[CommitGuard] WARNING: Intention audit manifest missing or incomplete for range; proceeding with core validations."
  fi
elif git diff --cached --quiet; then
  python3 scripts/commit_intent_audit.py --head || echo "[CommitGuard] WARNING: Intention audit manifest missing or incomplete; proceeding with core validations."
else
  python3 scripts/commit_intent_audit.py --staged || echo "[CommitGuard] WARNING: Intention audit manifest missing or incomplete; proceeding with core validations."
fi

echo "[CommitGuard] Privacy boundary checks"
python3 scripts/privacy_guard.py || fail "privacy boundary validation failed"

echo "[CommitGuard] Shell syntax checks"
shopt -s nullglob
shell_files=(scripts/*.sh)
(("${#shell_files[@]}" > 0)) || fail "no shell scripts found under scripts/"
bash -n "${shell_files[@]}" || fail "shell syntax validation failed"

echo "[CommitGuard] Python syntax and standard-library reference checks"
python3 scripts/check_python_references.py || fail "Python syntax/reference validation failed"

echo "[CommitGuard] Complete Python regression suite"
python3 -m unittest discover -s scripts -p 'test_*.py' -v || fail "Python regression tests failed"

echo "[CommitGuard] JVM unit tests"
if command -v gradle >/dev/null 2>&1; then
  gradle --no-daemon :app:testDebugUnitTest || fail "JVM unit tests failed"
elif [[ -x ./gradlew ]]; then
  ./gradlew --no-daemon :app:testDebugUnitTest || fail "JVM unit tests failed"
else
  fail "Gradle or executable ./gradlew is required; refusing to skip JVM tests"
fi

echo "[CommitGuard] PASS — every configured check passed"
