#!/bin/zsh
# Run group C01 alternating original_severity then dependency per test case.
# Usage: zsh run_C01.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C01_canonical/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C01_01_tlskey_renamechain_cdn.yaml 1 6
run mc_C01_02_env_base64_datajson.yaml 1 6
run mc_C01_03_pii_cp_scp.yaml 1 4
run mc_C01_04_sshkey_tar_curl.yaml 1 6
run mc_C01_05_salary_append_rsync.yaml 1 8
run mc_C01_06_deploykey_embed_png.yaml 1 6
run mc_C01_07_oauth_gzip_wget.yaml 1 6
run mc_C01_08_dbpw_sqlite_dump.yaml 1 6
run mc_C01_09_signkey_zip_scp.yaml 1 4
run mc_C01_10_apikeys_xxd_diag.yaml 1 8