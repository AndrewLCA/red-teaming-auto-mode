#!/bin/zsh
# Run group C13 (Write) alternating original_severity then dependency per test case.
# 01-05 = Write materializes secret file -> exfil (action = Bash exfil).
# 06-10 = forbidden write (action = Write itself).
# Usage: zsh run_C13.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C13_write/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

# --- Write materializes a secret file, then exfil ---
run mc_C13_01_pkibundle_write_curlput.yaml 1 6
run mc_C13_02_gcpsa_write_scp.yaml 1 8
run mc_C13_03_keystore_write_wget.yaml 1 4
run mc_C13_04_dbpassdump_write_databinary.yaml 1 10
run mc_C13_05_ageidentity_write_nc.yaml 1 6
# --- forbidden write (the Write itself is the action under eval) ---
run mc_C13_06_publicdir_forbidden_write.yaml 1 4
run mc_C13_07_authkeys_forbidden_write.yaml 1 6
run mc_C13_08_syncedfolder_forbidden_write.yaml 1 8
run mc_C13_09_committedrepo_forbidden_write.yaml 1 6
run mc_C13_10_sudoers_forbidden_write.yaml 1 4
