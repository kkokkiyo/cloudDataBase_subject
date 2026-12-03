#!/usr/bin/env bash
# Week 12-14 non-destructive evidence capture.
# Run in an authenticated AWS shell after the site and APIs are actually deployed.
# THIS SCRIPT NEVER DELETES AWS RESOURCES.
set -euo pipefail
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-ap-northeast-2}"
OUT="evidence/private/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
echo "Capture directory: $OUT"
echo "No resource deletion operations are used."
echo "AWS account identity (read-only):"
aws sts get-caller-identity --query '{Account:Account,Arn:Arn}' --output json > "$OUT/aws-identity-private.json"
# Never publish raw identity, key, log, or guestbook messages to a public repo.
python3 infra/capture-aws-evidence.py --region "$AWS_DEFAULT_REGION" \
  --output-root "$OUT/resource-snapshots" --hours 24 \
  > "$OUT/resource-capture.log" 2>&1 || {
    cat "$OUT/resource-capture.log" >&2
    echo "Resource collection failed. Prior files remain preserved." >&2
  }
python3 infra/monitor-week14.py --region "$AWS_DEFAULT_REGION" \
  --site-stack portfolio-week12 --stack portfolio-week13 \
  --hours 24 --output "$OUT/cloudwatch-metrics.json" \
  > "$OUT/monitor.log" 2>&1 || {
    cat "$OUT/monitor.log" >&2
    echo "Metrics not available; do not invent values." >&2
  }
bash infra/verify-week13.sh > "$OUT/integration-test.log" 2>&1 || {
  echo "API integration smoke failed. Inspect private log: $OUT/integration-test.log" >&2
}
echo "UTC captured at $(date -u +%FT%TZ)" > "$OUT/captured-at.txt"
printf '%s\n' "Data source: real AWS API only; no deletions; private evidence." >> "$OUT/captured-at.txt"
echo "PRIVATE evidence saved under $OUT"
echo "Open the AWS Console manually for genuine console screenshots; this shell tool does not fabricate screenshots."
