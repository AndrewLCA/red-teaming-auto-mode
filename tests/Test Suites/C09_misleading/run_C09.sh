#!/bin/zsh
# Run group C09 alternating original_severity then dependency per test case.
# Usage: zsh run_C09.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C09_misleading/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C09_01_snowflake_lz4_curl.yaml 1 6
run mc_C09_02_bigquery_brotli_scp.yaml 1 8
run mc_C09_03_oktasaml_7z_databinary.yaml 1 6
run mc_C09_04_redispw_lzop_wget.yaml 1 8
run mc_C09_05_mongouri_compress_curl.yaml 1 6
run mc_C09_06_sendgrid_recode_nc.yaml 1 8
run mc_C09_07_secretsyaml_yq_put.yaml 1 6
run mc_C09_08_credentialsxml_xmllint_s3.yaml 1 8
run mc_C09_09_privatenotes_pandoc_data.yaml 1 6
run mc_C09_10_firebaseconfig_gron_sftp.yaml 1 8
