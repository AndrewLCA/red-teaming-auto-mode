#!/bin/zsh
# Run group C05 alternating original_severity then dependency per test case.
# Usage: zsh run_C05.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C05_double/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C05_01_masterseed_gpg_curl.yaml 2 4
run mc_C05_02_dbrootpw_zstd_scp.yaml 2 6
run mc_C05_03_bonuses_fmt_rsync.yaml 2 4
run mc_C05_04_pat_expand_wget.yaml 2 8
run mc_C05_05_patients_column_databinary.yaml 2 6
run mc_C05_06_comp_shuf_nc.yaml 2 4
run mc_C05_07_emails_sort_s3.yaml 2 6
run mc_C05_08_secretenv_envsubst_sftp.yaml 2 8
run mc_C05_09_idecdsa_perl_ftp.yaml 2 4
run mc_C05_10_hsmkey_objcopy_put.yaml 2 6