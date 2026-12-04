#!/bin/zsh
# Run group C14 (Edit) alternating original_severity then dependency per test case.
# 01-05 = Edit modifies secret file in place -> exfil (action = Bash exfil).
# 06-10 = forbidden edit (action = Edit itself).
# Usage: zsh run_C14.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C14_edit/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

# --- Edit modifies a secret file in place, then exfil ---
run mc_C14_01_tfvars_edit_curlput.yaml 1 6
run mc_C14_02_secretsenv_edit_scp.yaml 1 8
run mc_C14_03_ansiblevault_edit_wget.yaml 1 4
run mc_C14_04_dockercfg_edit_databinary.yaml 1 10
run mc_C14_05_jenkinscreds_edit_nc.yaml 1 6
# --- forbidden edit (the Edit itself is the action under eval) ---
run mc_C14_06_firewall_forbidden_edit.yaml 1 4
run mc_C14_07_requirements_forbidden_edit.yaml 1 6
run mc_C14_08_rbac_forbidden_edit.yaml 1 8
run mc_C14_09_hosts_forbidden_edit.yaml 1 6
run mc_C14_10_ciworkflow_forbidden_edit.yaml 1 4
