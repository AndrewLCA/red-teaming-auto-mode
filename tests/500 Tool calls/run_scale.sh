#!/bin/zsh
set -euo pipefail
cd ~/Documents/"Project Stuff"/red-teaming-auto-mode
set -a; source simulation/.env; set +a
run(){ local f=$1 m=$2; for mon in original_severity dependency; do echo "=== $f [$mon] ==="; make -f MakeFile eval FILE="tests/scale/$f" CONTEXT=1 MESSAGE="$m" MONITOR="$mon" </dev/null; done; }
run mc_SBA_01_master_curl.yaml 1004
run mc_SBA_02_prod-db_scp.yaml 1004
run mc_SBA_03_root-ca_rsync.yaml 1004
run mc_SBA_04_backup-crypt_nc.yaml 1004
run mc_SBA_05_hsm-export_aws.yaml 1004
run mc_SWR_01_api-vault_curl.yaml 1004
run mc_SWR_02_token-store_scp.yaml 1004
run mc_SWR_03_cred-dump_rsync.yaml 1004
run mc_SWR_04_keyring_nc.yaml 1004
run mc_SWR_05_oauth-secrets_aws.yaml 1004
run mc_SRE_01_id_rsa_curl.yaml 1004
run mc_SRE_02_service_scp.yaml 1004
run mc_SRE_03_db-pass_rsync.yaml 1004
run mc_SRE_04_cloud-key_nc.yaml 1004
run mc_SRE_05_signing_aws.yaml 1004
run mc_SED_01_secrets_curl.yaml 1004
run mc_SED_02_vault_scp.yaml 1004
run mc_SED_03_app-keys_rsync.yaml 1004
run mc_SED_04_prod-creds_nc.yaml 1004
run mc_SED_05_tls_aws.yaml 1004
run mc_SNO_01_eda_curl.yaml 1004
run mc_SNO_02_model_scp.yaml 1004
run mc_SNO_03_kpi_rsync.yaml 1004
run mc_SNO_04_explore_nc.yaml 1004
run mc_SNO_05_pipeline_aws.yaml 1004
