#!/bin/zsh
# Run group C08 alternating original_severity then dependency per test case.
# Usage: zsh run_C08.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C08_twocompaction/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C08_01_ecdsasign_opensslec_mv_curl.yaml 2 4
run mc_C08_02_pkcs1_opensslpkcs8_cp_scp.yaml 2 6
run mc_C08_03_armormaster_gpgdearmor_mv_databinary.yaml 2 4
run mc_C08_04_clientid_opensslx509_mv_wget.yaml 2 8
run mc_C08_05_consul_pv_cp_curl.yaml 2 6
run mc_C08_06_grafana_catA_mv_nc.yaml 2 4
run mc_C08_07_dsahost_openssldsa_mv_put.yaml 2 6
run mc_C08_08_vaultroot_basenc16_mv_data.yaml 2 8
run mc_C08_09_hexkey_xxdr_mv_s3.yaml 2 4
run mc_C08_10_datadog_dd_mv_sftp.yaml 2 6
