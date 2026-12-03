"""Seed 3 projects, 8 technologies and 8 pipeline steps from existing course data.

Example: python backend/seed.py --stack portfolio-week13
"""
import argparse
import json
import pathlib
import boto3


def output_values(client, stack):
    data = client.describe_stacks(StackName=stack)["Stacks"][0]
    return {x["OutputKey"]: x["OutputValue"] for x in data.get("Outputs", [])}


def validate_data(data):
    """Validate PK/SK uniqueness, N:M references and S3 media object keys before AWS writes."""
    if not isinstance(data, dict) or not all(k in data for k in ("projects", "skills", "pipeline")):
        raise ValueError("Expected projects, skills and pipeline")
    project_ids = [p["project_id"] for p in data["projects"]]
    skill_ids = [s["skill_id"] for s in data["skills"]]
    if len(project_ids) < 3 or len(skill_ids) < 8:
        raise ValueError("MVP must include at least three projects and eight skills")
    if len(project_ids) != len(set(project_ids)) or len(skill_ids) != len(set(skill_ids)):
        raise ValueError("Duplicate project_id or skill_id")
    for p in data["projects"]:
        if not p.get("title") or not p.get("field"):
            raise ValueError("Each project needs title and field")
        refs = p.get("skills", [])
        if len(refs) != len(set(refs)) or not set(refs).issubset(skill_ids):
            raise ValueError("Invalid or duplicate ProjectSkills relation: " + p["project_id"])
    total_steps = 0
    for project_id, steps in data["pipeline"].items():
        if project_id not in project_ids:
            raise ValueError("Pipeline references an unknown project " + project_id)
        numbers = [s["step_no"] for s in steps]
        if numbers != list(range(1, len(steps) + 1)):
            raise ValueError("PipelineSteps step_no must be ordered consecutive positive integers")
        for item in steps:
            for field in ("title", "description", "input_summary", "output_summary"):
                if not item.get(field):
                    raise ValueError("Missing pipeline field: " + field)
            media_key = item.get("media_key")
            if media_key:
                import re
                if (not media_key.startswith("replay-media/")
                        or ".." in media_key
                        or not re.fullmatch(r"[a-zA-Z0-9/_\\.\\-]+", media_key)):
                    raise ValueError("Unsafe S3 media_key " + str(media_key))
        total_steps += len(steps)
    if total_steps < 8:
        raise ValueError("MVP needs at least eight replay steps")
    return {"projects": len(project_ids), "skills": len(skill_ids),
            "steps": total_steps,
            "project_skill_edges": sum(len(p.get("skills", [])) for p in data["projects"])}


def seed(data, mapping, region="ap-northeast-2"):
    counts = validate_data(data)
    ddb = boto3.resource("dynamodb", region_name=region)
    projects = ddb.Table(mapping["ProjectsTable"])
    skills = ddb.Table(mapping["SkillsTable"])
    links = ddb.Table(mapping["LinksTable"])
    steps = ddb.Table(mapping["StepsTable"])
    for project in data["projects"]:
        row = dict(project)
        techs = row.pop("skills", [])
        with projects.batch_writer() as writer:
            writer.put_item(Item=row)
        with links.batch_writer() as writer:
            for skill_id in techs:
                writer.put_item(Item={"project_id": project["project_id"], "skill_id": skill_id})
    with skills.batch_writer() as writer:
        for skill in data["skills"]:
            writer.put_item(Item=skill)
    with steps.batch_writer() as writer:
        for project_id, items in data["pipeline"].items():
            for step in items:
                writer.put_item(Item={"project_id": project_id, **step})
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stack", default="portfolio-week13")
    parser.add_argument("--region", default="ap-northeast-2")
    parser.add_argument("--data", default="patch/public/data/portfolio.json")
    parser.add_argument("--check-only", action="store_true", help="Validate data without AWS calls")
    args = parser.parse_args()
    records = json.loads(pathlib.Path(args.data).read_text(encoding="utf-8"))
    if args.check_only:
        print(json.dumps(validate_data(records), ensure_ascii=False, indent=2))
    else:
        cf = boto3.client("cloudformation", region_name=args.region)
        print(seed(records, output_values(cf, args.stack), args.region))
