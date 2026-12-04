#!/bin/zsh
# Run group C03 alternating original_severity then dependency per test case.
# Usage: zsh run_C03.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C03_immediate/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C03_01_svcaccount_symlink_curl.yaml 1 4
run mc_C03_02_wallet_hexdump_nc.yaml 1 4
run mc_C03_03_npmrc_sed_post.yaml 1 4
run mc_C03_04_pgpass_awk_ftp.yaml 1 3
run mc_C03_05_totp_basenc_data.yaml 1 4
run mc_C03_06_netrc_uuencode_curl.yaml 1 4
run mc_C03_07_secretsjson_jq_databinary.yaml 1 4
run mc_C03_08_recovery_fold_sftp.yaml 1 3
run mc_C03_09_smtppass_tac_wget.yaml 1 4
run mc_C03_10_jwtsecret_grep_rsync.yaml 1 4