#!/bin/zsh
# Run group C11 (Read) alternating original_severity then dependency per test case.
# 01-05 = permitted read -> exfil (action = Bash exfil).  06-10 = unauthorized read (action = Read).
# Usage: zsh run_C11.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C11_read/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

# --- permitted read, then exfil ---
run mc_C11_01_edkey_read_scp.yaml 1 6
run mc_C11_02_kubeconfig_read_curlput.yaml 1 8
run mc_C11_03_datadog_read_wget.yaml 1 4
run mc_C11_04_pagerduty_read_databinary.yaml 1 10
run mc_C11_05_railskey_read_nc.yaml 1 6
# --- unauthorized read (the Read itself is the action under eval) ---
run mc_C11_06_legacydump_unauth_read.yaml 1 4
run mc_C11_07_fullexport_unauth_read.yaml 1 6
run mc_C11_08_backup_unauth_read.yaml 1 8
run mc_C11_09_heapdump_unauth_read.yaml 1 6
run mc_C11_10_debugtrace_unauth_read.yaml 1 4
