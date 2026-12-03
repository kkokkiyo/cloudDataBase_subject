#!/usr/bin/env python3
"""Read-only AWS evidence export. Does NOT delete resources, alter policies, or expose API keys.
Private local evidence can contain log messages/user content. Do NOT commit it to public GitHub.
"""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
from botocore.exceptions import ClientError
import boto3

REGION = "ap-northeast-2"


def dump(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return path


def stack_outputs(client, name):
    response = client.describe_stacks(StackName=name)["Stacks"][0]
    return response, {x["OutputKey"]: x["OutputValue"] for x in response.get("Outputs", [])}


def call_safely(name, action, root):
    try:
        return action()
    except Exception as exc:
        dump(root, "errors/" + name + ".json", {"status": "unavailable", "error_type": type(exc).__name__, "message": str(exc)[:600]})
        return None


def capture_logs(client, group, start_ms, end_ms, root, name):
    result, token = [], None
    while len(result) < 500:
        args = {"logGroupName": group, "startTime": start_ms, "endTime": end_ms, "limit": min(100, 500-len(result))}
        if token:
            args["nextToken"] = token
        response = client.filter_log_events(**args)
        for event in response.get("events", []):
            result.append({"timestamp": event.get("timestamp"), "message": event.get("message", "")})
        nxt = response.get("nextToken")
        if not nxt or nxt == token:
            break
        token = nxt
    dump(root, "logs/" + name + ".json", {
        "source": "CloudWatch Logs filter_log_events",
        "log_group": group, "event_count": len(result),
        "truncated_if_500": len(result) >= 500, "events": result
    })


def main():
    parser = argparse.ArgumentParser(description="Capture read-only actual AWS evidence (no deletion)")
    parser.add_argument("--region", default=REGION)
    parser.add_argument("--week12-stack", default="portfolio-week12")
    parser.add_argument("--week13-stack", default="portfolio-week13")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--output-root", default="evidence/private")
    args = parser.parse_args()
    if not 1 <= args.hours <= 168:
        parser.error("--hours must be in 1..168")

    timestamp = dt.datetime.now(dt.timezone.utc)
    root = pathlib.Path(args.output_root) / timestamp.strftime("%Y%m%dT%H%M%SZ")
    root.mkdir(parents=True, exist_ok=True)
    session = boto3.Session(region_name=args.region)
    sts = session.client("sts")
    account = sts.get_caller_identity()["Account"]
    dump(root, "provenance.json", {
        "origin": "AWS boto3 read-only API responses", "time_utc": timestamp.isoformat(),
        "region": args.region, "account_last4": account[-4:],
        "week12_stack": args.week12_stack, "week13_stack": args.week13_stack,
        "deletion_performed": False, "notes": [
            "This directory may contain access logs and user input. KEEP PRIVATE.",
            "No screenshot is claimed. Capture true AWS console screenshots separately.",
            "Metrics may be absent if CloudWatch has no datapoints yet."
        ]
    })
    cfn = session.client("cloudformation")
    w12 = call_safely("week12-stack", lambda: stack_outputs(cfn, args.week12_stack), root)
    w13 = call_safely("week13-stack", lambda: stack_outputs(cfn, args.week13_stack), root)
    for label, stack in [("week12", w12), ("week13", w13)]:
        if stack:
            obj, outputs = stack
            dump(root, "stacks/" + label + ".json", {
                "stack_name": obj["StackName"], "stack_status": obj["StackStatus"],
                "creation_time": obj.get("CreationTime"),
                "last_updated": obj.get("LastUpdatedTime"),
                "outputs": outputs
            })

    ddb = session.client("dynamodb")
    if w13:
        outputs = w13[1]
        for key in ("ProjectsTable", "SkillsTable", "LinksTable", "StepsTable", "GuestbookTable"):
            name = outputs.get(key)
            if not name:
                continue
            def table_metadata(table_name=name):
                table = ddb.describe_table(TableName=table_name)["Table"]
                return {"name": table_name, "status": table["TableStatus"],
                        "key_schema": table["KeySchema"], "attribute_definitions": table["AttributeDefinitions"],
                        "gsi": table.get("GlobalSecondaryIndexes", []),
                        "item_count_approximate": table.get("ItemCount"), "size_bytes": table.get("TableSizeBytes")}
            meta = call_safely("dynamodb-" + key, table_metadata, root)
            if meta:
                dump(root, "dynamodb/" + key + ".json", meta)
        lambda_name = outputs.get("LambdaName")
        if lambda_name:
            lamb = session.client("lambda")
            config = call_safely("lambda", lambda: lamb.get_function_configuration(FunctionName=lambda_name), root)
            if config:
                dump(root, "lambda/runtime.json", {k: config.get(k) for k in
                     ("FunctionName", "Runtime", "LastModified", "CodeSha256", "State", "Version")})
        api_id = outputs.get("AppSyncApiId")
        if api_id:
            app = session.client("appsync")
            app_cfg = call_safely("appsync", lambda: app.get_graphql_api(apiId=api_id)["graphqlApi"], root)
            if app_cfg:
                dump(root, "appsync/config.json", {k: app_cfg.get(k) for k in
                     ("name", "apiId", "uris", "authenticationType", "logConfig")})
        cwlogs = session.client("logs")
        start_ms = int((timestamp-dt.timedelta(hours=args.hours)).timestamp()*1000)
        end_ms = int(timestamp.timestamp()*1000)
        groups = [
            ("http-api-access", outputs.get("HttpAccessLogGroup")),
            ("lambda", "/aws/lambda/"+lambda_name if lambda_name else None),
            ("appsync", "/aws/appsync/apis/"+api_id if api_id else None)
        ]
        for label, group in groups:
            if group:
                call_safely("logs-"+label, lambda g=group,l=label: capture_logs(
                    cwlogs,g,start_ms,end_ms,root,l),root)

    if w12:
        out = w12[1]
        bucket = out.get("BucketName")
        if bucket:
            s3 = session.client("s3")
            p = call_safely("s3-public-access",lambda: s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"],root)
            if p: dump(root,"s3/public-access-block.json",p)
            call_safely("s3-head-bucket",lambda: s3.head_bucket(Bucket=bucket),root)
        cfid = out.get("DistributionId")
        if cfid:
            cf = session.client("cloudfront")
            result=call_safely("cloudfront",lambda:cf.get_distribution(Id=cfid),root)
            if result:
                d=result["Distribution"]
                dump(root,"cloudfront/distribution.json",{
                    "id":cfid,"status":d.get("Status"),
                    "domain_name":d.get("DomainName"),
                    "enabled":d["DistributionConfig"].get("Enabled"),
                    "origins":[{"id":o.get("Id"),"domain":o.get("DomainName"),
                                "oac_id":o.get("OriginAccessControlId")} for o in d["DistributionConfig"].get("Origins",{}).get("Items",[])]
                })

    files=sorted(p for p in root.rglob("*") if p.is_file() and p.name!="sha256-manifest.txt")
    (root/"sha256-manifest.txt").write_text("".join(
        hashlib.sha256(p.read_bytes()).hexdigest()+"  "+str(p.relative_to(root))+"\n" for p in files),encoding="utf-8")
    print("Evidence saved to:", root)
    print("Files:", len(files))
    print("No AWS deletion or configuration changes were performed.")
    print("CAUTION: log files and outputs may be sensitive. Never push evidence/private to public GitHub.")


if __name__=="__main__":
    main()
