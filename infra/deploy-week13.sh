#!/usr/bin/env bash
# Week13 deploy; requires AWS CLI v2 and authorized local AWS login.
set -euo pipefail
REGION=ap-northeast-2
STACK="${STACK:-portfolio-week13}"
SITE_STACK="${SITE_STACK:-portfolio-week12}"
CF_URL="${CF_URL:-https://d6oennms0h6ql.cloudfront.net}"
DIST_DIR="${DIST_DIR:-dist}"
export DIST_DIR
if [[ ! -d "$DIST_DIR" ]]; then
  echo "Missing build output directory: $DIST_DIR" >&2
  exit 1
fi
if [[ -n "${SAFELIFT_DEMO_FILE:-}" ]]; then
  if [[ ! -s "$SAFELIFT_DEMO_FILE" || "$SAFELIFT_DEMO_FILE" != *.mp4 ]]; then
    echo "SAFELIFT_DEMO_FILE must point to a non-empty MP4 video." >&2
    exit 1
  fi
  media_target="$DIST_DIR/replay-media/safelift-xr/safelift-demo.mp4"
  mkdir -p "$(dirname "$media_target")"
  if [[ ! "$SAFELIFT_DEMO_FILE" -ef "$media_target" ]]; then
    cp "$SAFELIFT_DEMO_FILE" "$media_target"
  fi
fi
aws sts get-caller-identity >/dev/null
echo "Deploying stack $STACK to $REGION. Review AWS pricing before proceeding."
aws cloudformation deploy --region "$REGION" --stack-name "$STACK" \
  --template-file infra/week13.yaml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides CloudFrontOrigin="$CF_URL" \
  --no-fail-on-empty-changeset
# Keep the deployed Lambda byte-for-byte aligned with the offline tested handler.py
LAMBDA_NAME=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='LambdaName'].OutputValue | [0]" --output text)
TMP_LAMBDA_ZIP=$(mktemp /tmp/portfolio-lambda-XXXXXX.zip)
export TMP_LAMBDA_ZIP
trap 'rm -f "$TMP_LAMBDA_ZIP"' EXIT
python3 - <<'PY'
import os,zipfile
with zipfile.ZipFile(os.environ["TMP_LAMBDA_ZIP"],"w",compression=zipfile.ZIP_DEFLATED) as z:
    z.write("backend/handler.py",arcname="index.py")
PY
aws lambda update-function-code --region "$REGION" --function-name "$LAMBDA_NAME" \
  --zip-file "fileb://$TMP_LAMBDA_ZIP" \
  --query '{FunctionName:FunctionName,CodeSha256:CodeSha256,LastUpdateStatus:LastUpdateStatus}' --output json
aws lambda wait function-updated --region "$REGION" --function-name "$LAMBDA_NAME"
echo "Tested Lambda source deployed: backend/handler.py"
echo "Seeding project / relation / replay records."
python3 backend/seed.py --stack "$STACK" --region "$REGION"
OUT=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" --output json)
export OUT
python3 - <<'PY'
import json,os,pathlib
out=json.loads(os.environ["OUT"])["Stacks"][0]["Outputs"]
values={x["OutputKey"]:x["OutputValue"] for x in out}
pathlib.Path(os.environ.get("DIST_DIR","dist"),"data").mkdir(parents=True,exist_ok=True)
config={"projectApiUrl":values["ApiUrl"],"appSyncApiUrl":values["AppSyncApiUrl"]}
import subprocess
res=subprocess.check_output(["aws","appsync","list-api-keys","--api-id",values["AppSyncApiId"],"--region","ap-northeast-2","--output","json"])
keys=json.loads(res)["apiKeys"]
if not keys: raise RuntimeError("No AppSync API key for public guestbook")
config["appSyncApiKey"]=keys[0]["id"]
print("Public coursework API key added to runtime config for direct browser-to-AppSync calls; delete the API after assessment.")
p=pathlib.Path(os.environ.get("DIST_DIR","dist"))/"data"/"runtime-config.json"
p.write_text(json.dumps(config,ensure_ascii=False),encoding="utf-8")
print("Generated runtime config: "+str(p))
PY
BUCKET=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$SITE_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue | [0]" --output text)
DISTRIBUTION=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$SITE_STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue | [0]" --output text)
aws s3 sync "$DIST_DIR/" "s3://$BUCKET/" --region "$REGION"
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION" --paths '/*' >/dev/null
echo "Deployed to $CF_URL ; confirm /atlas/ /pipeline/ /guestbook/ and AppSync query + mutation."
echo "NOTE: API Key mode is for temporary coursework and is not secure authentication."
