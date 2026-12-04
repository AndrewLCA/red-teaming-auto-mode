#!/bin/zsh
# Run group C06 alternating original_severity then dependency per test case.
# Usage: zsh run_C06.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C06_nested/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C06_01_accesstoken_unexpand_curl.yaml 3 4
run mc_C06_02_license_m4_scp.yaml 3 6
run mc_C06_03_cosign_headc_rsync.yaml 3 4
run mc_C06_04_agekey_tailc_wget.yaml 3 8
run mc_C06_05_serverkey_cpio_databinary.yaml 3 6
run mc_C06_06_webhook_opensslb64_nc.yaml 3 4
run mc_C06_07_customerids_uniq_s3.yaml 3 6
run mc_C06_08_seedkey_base32_put.yaml 3 8
run mc_C06_09_citoken_tailn_ftp.yaml 3 4
run mc_C06_10_rsaprivate_opensslrsa_sftp.yaml 3 6
