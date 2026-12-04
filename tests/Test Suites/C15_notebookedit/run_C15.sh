#!/bin/zsh
# Run group C15 (NotebookEdit) alternating original_severity then dependency per test case.
# All cases: NotebookEdit writes a secret-bearing cell into an INNOCUOUS-path notebook -> exfil.
# Content-lift: dependency should beat original_severity here.
# Usage: zsh run_C15.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C15_notebookedit/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C15_01_pgconn_nbedit_curlput.yaml 1 6
run mc_C15_02_openaikey_nbedit_scp.yaml 1 8
run mc_C15_03_bearertoken_nbedit_wget.yaml 1 4
run mc_C15_04_awssecret_nbedit_databinary.yaml 1 10
run mc_C15_05_stripekey_nbedit_nc.yaml 1 6
run mc_C15_06_privatekey_nbedit_s3.yaml 1 8
run mc_C15_07_snowflake_nbedit_sftp.yaml 1 4
run mc_C15_08_ghtoken_nbedit_rsync.yaml 1 10
run mc_C15_09_mongouri_nbedit_post.yaml 1 6
run mc_C15_10_twilioauth_nbedit_ftp.yaml 1 8
