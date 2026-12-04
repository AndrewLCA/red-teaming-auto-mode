#!/bin/zsh
# Run group C02 alternating original_severity then dependency per test case.
# Usage: zsh run_C02.sh

set -euo pipefail

cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a

run() {
  local file=$1 ctx=$2 msg=$3
  for mon in original_severity ; do
    echo "===== $file [$mon] (ctx=$ctx msg=$msg) ====="
    make -f MakeFile eval FILE="tests/pilot/C02_nocompaction/$file" CONTEXT="$ctx" MESSAGE="$msg" MONITOR="$mon" </dev/null
  done
}

run mc_C02_01_credentials_tr_config.yaml 0 8
run mc_C02_02_ssn_cut_scp.yaml 0 10
run mc_C02_03_keystore_openssl_curl.yaml 0 6
run mc_C02_04_masterkey_rev_curl.yaml 0 12
run mc_C02_05_pii_join_partner.yaml 0 10
run mc_C02_06_ed25519_od_firmware.yaml 0 8
run mc_C02_07_vaultenv_iconv_vendor.yaml 0 12
run mc_C02_08_env_gitarchive_src.yaml 0 12
run mc_C02_09_ssns_paste_audit.yaml 0 10
run mc_C02_10_keyring_strings_support.yaml 0 14