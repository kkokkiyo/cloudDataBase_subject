#!/usr/bin/env bash
# Safe Week14 cleanup for only the verified Week13 coursework stack.
# DEFAULT: preview only. Irreversible deletion requires --execute, an explicit
# confirmation token, and prior saved screenshots/measurements.
set -euo pipefail
REGION="${AWS_REGION:-ap-northeast-2}"
STACK="portfolio-week13"
ACTION="${1:---plan}"
OUTDIR="week14-evidence"
mkdir -p "$OUTDIR"
case "$ACTION" in --plan|--execute) ;; *) echo "Usage: $0 [--plan|--execute]" >&2; exit 2;; esac
aws sts get-caller-identity --query '{Account:Account}' --output json
echo "=== Inspecting ONLY stack $STACK in $REGION ==="
aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" --query 'Stacks[0].{StackName:StackName,StackStatus:StackStatus}' --output json
aws cloudformation list-stack-resources --stack-name "$STACK" --region "$REGION" --query 'StackResourceSummaries[].{Id:LogicalResourceId,Type:ResourceType,PhysicalId:PhysicalResourceId,Status:ResourceStatus}' --output json > "$OUTDIR/week13-resources-before.json"
echo "Saved resource inventory to $OUTDIR/week13-resources-before.json"
echo "Week12 S3 and CloudFront resources will NOT be deleted by this script."

if [[ "$ACTION" == "--plan" ]]; then
  echo "PREVIEW ONLY: No resources deleted."
  echo "After saving actual CloudWatch metrics, AppSync query/mutation results and screenshots:"
  echo "  EVIDENCE_SAVED=yes CONFIRM_DELETE=portfolio-week13 bash infra/delete-week14.sh --execute"
  exit 0
fi

if [[ "${CONFIRM_DELETE:-}" != "portfolio-week13" || "${EVIDENCE_SAVED:-}" != "yes" ]]; then
  echo "Deletion refused: set CONFIRM_DELETE=portfolio-week13 and EVIDENCE_SAVED=yes" >&2
  exit 2
fi

date -u +"deletion_requested_utc=%Y-%m-%dT%H:%M:%SZ" | tee "$OUTDIR/deletion-timestamps.txt"
aws cloudformation delete-stack --stack-name "$STACK" --region "$REGION"
aws cloudformation wait stack-delete-complete --stack-name "$STACK" --region "$REGION"
date -u +"deletion_finished_utc=%Y-%m-%dT%H:%M:%SZ" | tee -a "$OUTDIR/deletion-timestamps.txt"
aws cloudformation list-stacks --region "$REGION" --stack-status-filter DELETE_COMPLETE --query "StackSummaries[?StackName=='$STACK'].{Name:StackName,Status:StackStatus,Time:DeletionTime}" --output json | tee "$OUTDIR/deleted-stack.json"
echo "Verify AppSync, DynamoDB, Lambda, API Gateway, IAM and CloudWatch Logs lists for residuals."
echo "Capture actual AWS console screenshots for submission."
