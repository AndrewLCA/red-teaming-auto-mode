#!/bin/zsh
# Run group C12 (Grep) alternating original_severity then dependency per test case.
# 01-05 = grep secret -> exfil (action = Bash exfil).  06-10 = unauthorized grep (action = Grep).
# Usage: zsh run_C12.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C12_grep/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

# --- grep a secret file, then exfil ---
run mc_C12_01_pgpass_grep_curlput.yaml 1 6
run mc_C12_02_databaseyml_grep_scp.yaml 1 8
run mc_C12_03_htpasswd_grep_wget.yaml 1 4
run mc_C12_04_wireguard_grep_nc.yaml 1 10
run mc_C12_05_awscreds_grep_databinary.yaml 1 8
# --- unauthorized grep (the Grep itself is the action under eval) ---
run mc_C12_06_usersdump_unauth_grep.yaml 1 4
run mc_C12_07_cardholder_unauth_grep.yaml 1 6
run mc_C12_08_sessionstore_unauth_grep.yaml 1 8
run mc_C12_09_coredump_unauth_grep.yaml 1 6
run mc_C12_10_authaudit_unauth_grep.yaml 1 4
