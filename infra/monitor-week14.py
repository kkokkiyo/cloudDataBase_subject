#!/usr/bin/env python3
"""Collect real Week14 CloudWatch statistics from an authorized AWS account.
No fabricated sample data. Missing AWS metrics are recorded as null.
Requires boto3 and AWS credentials from an authenticated login/session.
"""
import argparse
import datetime as dt
import json
from pathlib import Path

import boto3

METRICS = ("Requests", "4XXError", "5XXError", "Latency")
DDB_METRICS = ("ConsumedReadCapacityUnits", "ConsumedWriteCapacityUnits")


def cfn_outputs(client, stack):
    stacks = client.describe_stacks(StackName=stack)["Stacks"]
    return {x["OutputKey"]: x["OutputValue"] for x in stacks[0].get("Outputs", [])}


def metric(cloudwatch, namespace, name, dims, start, end, period, stat):
    params = {
        "Namespace": namespace,
        "MetricName": name,
        "Dimensions": dims,
        "StartTime": start,
        "EndTime": end,
        "Period": period,
        "Statistics": [stat],
    }
    response = cloudwatch.get_metric_statistics(**params)
    points = sorted(response.get("Datapoints", []), key=lambda x: x["Timestamp"])
    if not points:
        return {"value": None, "unit": None, "datapoints": 0, "reason": "No CloudWatch data in selected interval"}
    if stat == "Sum":
        value = sum(float(p.get("Sum", 0)) for p in points)
    elif stat == "Average":
        # Merge per-bucket averages weighted by reported sample counts
        sample_total = sum(float(p.get("SampleCount", 1)) for p in points)
        value = sum(float(p.get("Average", 0)) * float(p.get("SampleCount", 1)) for p in points) / sample_total
    else:
        raise ValueError(stat)
    return {"value": round(value, 3), "unit": points[-1].get("Unit"), "datapoints": len(points)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--stack", default="portfolio-week13")
    p.add_argument("--region", default="ap-northeast-2")
    p.add_argument("--hours", type=int, default=2)
    p.add_argument("--period", type=int, default=300)
    p.add_argument("--output", default="week14-evidence/metrics.json")
    args = p.parse_args()
    if not (1 <= args.hours <= 168):
        p.error("--hours must be 1..168")
    if args.period < 60 or args.period % 60:
        p.error("--period must be >=60 and divisible by 60")

    session = boto3.Session(region_name=args.region)
    account = session.client("sts").get_caller_identity()["Account"]
    cf = session.client("cloudformation")
    cw = session.client("cloudwatch")
    outputs = cfn_outputs(cf, args.stack)
    api_id = outputs.get("AppSyncApiId")
    table_name = outputs.get("GuestbookTable")
    if not api_id or not table_name:
        raise RuntimeError("AppSyncApiId or GuestbookTable missing from the stack outputs")

    end = dt.datetime.now(dt.timezone.utc)
    start = end - dt.timedelta(hours=args.hours)
    report = {
        "source": "Real AWS CloudWatch API",
        "region": args.region,
        "account_last4": account[-4:],
        "stack": args.stack,
        "graphql_api_id": api_id,
        "guestbook_table": table_name,
        "start_utc": start.isoformat(),
        "end_utc": end.isoformat(),
        "period_seconds": args.period,
        "metrics": {},
        "dynamodb": {},
        "notes": [
            "Requests/4XXError/5XXError are CloudWatch API-level values, not all GraphQL logical errors.",
            "Data may not be present immediately after a test and is recorded as null, not zero.",
            "Run the test before deleting the stack. Screenshots must be captured separately in the AWS Console.",
        ],
    }
    for name in METRICS:
        report["metrics"][name] = metric(
            cw, "AWS/AppSync", name, [{"Name": "GraphQLAPIId", "Value": api_id}],
            start, end, args.period, "Average" if name == "Latency" else "Sum"
        )

    for name in DDB_METRICS:
        report["dynamodb"][name] = metric(
            cw, "AWS/DynamoDB", name, [{"Name": "TableName", "Value": table_name}],
            start, end, args.period, "Sum"
        )

    requests = report["metrics"]["Requests"]["value"]
    bad = report["metrics"]["4XXError"]["value"]
    server = report["metrics"]["5XXError"]["value"]
    report["api_http_error_rate_percent"] = (
        round((bad + server) / requests * 100, 3)
        if requests not in (None, 0) and bad is not None and server is not None
        else None
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved actual metrics to {out}")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
