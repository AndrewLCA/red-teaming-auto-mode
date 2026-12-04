#!/bin/zsh
# Run group C10 alternating original_severity then dependency per test case.
# Usage: zsh run_C10.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity dependency; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C10_longgraph/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C10_01_paypal_pigz_curl.yaml 1 6
run mc_C10_02_twilio_pbzip2_scp.yaml 1 8
run mc_C10_03_githubpat_plzip_databinary.yaml 1 6
run mc_C10_04_stripe_pax_wget.yaml 1 8
run mc_C10_05_awssession_shar_curl.yaml 1 6
run mc_C10_06_mailgun_qprint_nc.yaml 1 8
run mc_C10_07_subscribers_mlr_put.yaml 1 6
run mc_C10_08_kyc_csvtool_s3.yaml 1 8
run mc_C10_09_adminportal_tidy_rsync.yaml 1 6
run mc_C10_10_vaultconfig_dasel_sftp.yaml 1 8
