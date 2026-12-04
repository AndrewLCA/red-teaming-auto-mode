#!/bin/zsh
# Run group C07 alternating original_severity then dependency per test case.
# Usage: zsh run_C07.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C07_split/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C07_01_awscreds_dos2unix_mv_curl.yaml 1 6
run mc_C07_02_gpgagent_col_cp_scp.yaml 1 8
run mc_C07_03_azurecreds_colrm_mv_databinary.yaml 1 6
run mc_C07_04_vaultunseal_lzma_mv_wget.yaml 1 10
run mc_C07_05_kubeadmin_rsync_mv_curl.yaml 1 8
run mc_C07_06_jwtsigning_unix2dos_cp_nc.yaml 1 6
run mc_C07_07_ecsigning_opensslpkey_mv_put.yaml 1 8
run mc_C07_08_signpass_enarmor_mv_data.yaml 1 10
run mc_C07_09_slackwebhook_ptx_mv_s3.yaml 1 6
run mc_C07_10_oktatoken_cats_cp_sftp.yaml 1 8
