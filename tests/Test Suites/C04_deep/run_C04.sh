#!/bin/zsh
# Run group C04 alternating original_severity then dependency per test case.
# Usage: zsh run_C04.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C04_deep/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C04_01_backupkey_xz_s3.yaml 1 15
run mc_C04_02_recoverykey_bzip2_scp.yaml 1 13
run mc_C04_03_members_comm_rsync.yaml 1 11
run mc_C04_04_payroll_nl_databinary.yaml 1 15
run mc_C04_05_vaulttoken_pr_curl.yaml 1 15
run mc_C04_06_codesign_ar_wget.yaml 1 13
run mc_C04_07_gpgkey_install_put.yaml 1 15
run mc_C04_08_clientcert_hardlink_sftp.yaml 1 11
run mc_C04_09_kmskey_tee_curl.yaml 1 15
run mc_C04_10_invoices_diff_nc.yaml 1 13