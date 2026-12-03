# Initial proposal implementation and evidence matrix (2026-12-03)

> Scope: 7-page final proposal “자기소개 웹앱 개발 기획서 수정안_최종”, plus week 13 guestbook and week 14 operations requirements.
> **User instruction:** DO NOT delete AWS resources. This conflicts with the assignment's deletion screenshot requirement; that specific grade item will remain incomplete.
> Status labels: **Code implemented** means committed and subject to CI; **AWS verified** must mean actual AWS read-back/API response, not just a CloudFormation template or mocked browser.

## Proposal traceability

| Proposal | Work product | Code / data | Acceptance check | Status |
|---|---|---|---|---|
| S01 Home | Existing Astro introduction; featured projects; Atlas/Replay shortcuts | Original `src/pages/index.astro`, workflow home.json patch | Local CI renders home page | Code implemented |
| S02 Atlas | Eight skills, three connected projects, keyboard-accessible filter & clickable graph | `patch/src/pages/atlas.astro`, `patch/public/data/portfolio.json` | HCI filter 3 → 2 projects; exact graph edges from project-skill keys | Code implemented; API live verification pending |
| S03 Project Explorer | Project overview, role, date, technology, highlight, media, source/demo links | Existing MDX project detail pages + `patch/src/pages/projects/[...slug].astro` | Dot Pacman/SafeLift detail links reach Replay; GET /projects/{id} from AWS | Code implemented; API live verification pending |
| S03 Replay | 4-step dot-pacman and safelift-xr; prev/next/direct step, input/processing/output; source images and video link | `patch/src/pages/pipeline.astro`, `replay-media/dot-pacman/*`, `portfolio.json` | Playwright shows original image and SafeLift demo link, CI screenshot of selected step | Code implemented and CI browser tests |
| S04 Journey | Existing static timeline and research logs | Original `src/pages/research.astro`, navigation label `Journey` | Timeline renders from preexisting records | Code implemented |
| S05 Contact | Email, GitHub, resume/CV, research contact path | `patch/src/pages/contact.astro`, original `/cv/` | User can open links | Code implemented |
| Private media | Source images in S3 via private bucket + OAC | Workflow copies original images to `dist/replay-media/`; `infra/week12.yaml` | CloudFront 200 for media and direct S3 403 from anonymous browser | CI builds files; live AWS pending |
| DynamoDB keys | Projects PK project_id; Skills PK skill_id; ProjectSkills PK/SK and GSI; PipelineSteps PK/SK | `infra/week13.yaml` | Live DescribeTable and DB records: 3 projects, 8 skills, 8 steps | CloudFormation code and integrity tests done; AWS pending |
| HTTP read API | /projects, /projects/{id}, /graph?skill_id, /projects/{id}/pipeline | `backend/handler.py`, CloudFormation Lambda inline, API Gateway routes | CloudFront browser calls HTTP API and displays AWS source, not fallback | Unit tests done; AWS pending |
| 13w Guestbook | PK+SK guestbook, AppSync query/mutation, API key, IAM, frontend | `infra/week13.yaml`, `patch/src/pages/guestbook.astro` | Real Query+Mutation and anonymous browser persistence | Implemented as code; AWS pending |
| 14w Ops | CloudWatch requests/errors, Lambda, HTTP API, DynamoDB, CloudFront, logs, optional cost | `infra/monitor-week14.py`, `infra/capture-aws-evidence.py` | Real charts/logs with consistent timestamps, per-service insights | Read-only code ready, AWS evidence pending |
| 14w Deletion | Resources removed | **Excluded by explicit user instruction** | N/A | Intentionally not performed |

## Data integrity and security

- Batch seed preflight: 3 projects, 8 skills, 8 ordered steps, valid foreign references, restricted media object keys (`backend/seed.py --check-only`).
- No live AI inference or fake performance data. Replay is a sequence of original media and explanatory outputs.
- Browser API fallbacks announce “정적 데이터 모드” or “AWS API 미연결”; fallback does not prove DynamoDB integration.
- Do not commit `runtime-config.json`, API keys, cloud logs, AWS identity data or guestbook user messages to public GitHub.
- AppSync API key is visible to public clients when enabled and is **not user authentication**; do not leave unlimited anonymous write access enabled indefinitely. The user does not authorize any AWS deletion, but API key expiration/rotation should still be reviewed for security.
- AWS resources may incur charges. Keep them monitored and explicitly review the bill.

## Evidence locations

- CI workflow (build + Astro routes + unit tests + cfn-lint): `https://github.com/kkokkiyo/cloudDataBase_subject/actions`.
- `portfolio-dist` Actions artifact: built production static site.
- `portfolio-ci-evidence` Actions artifact: Playwright **local preview** screenshots and verification JSON; `public-cloudfront-status.txt` is separate anonymous HTTP status probe.
- `infra/capture-all-no-delete.sh` once AWS credentials are available: records live Stack, DDB schema, AppSync metadata, Lambda, IAM/CloudFront configuration where accessible, CloudWatch data, HTTP API and GraphQL checks, timestamp, SHA256 manifest in local `evidence/private/` (never public GitHub).
- Screenshot provenance: a local Playwright screenshot **must not** be labeled as CloudFront, CloudWatch, DynamoDB or AWS console execution.
- AWS live screenshots **still needed**: actual table record/query, AppSync mutation/query, authorized IAM role, CloudFront pages, S3 OAC, CloudWatch requests/errors/latency, API Gateway access logs and Cost Explorer.

## Minimum real deployment validation

1. Log in to AWS 서울 `ap-northeast-2`; inspect CloudFormation `portfolio-week12` and `portfolio-week13` status. Do not create duplicate infrastructure unless missing.
2. Deploy/update `infra/week13.yaml` only after reviewing IAM and cost effects; seed JSON in DynamoDB.
3. Deploy new `portfolio-dist` files to existing private S3 origin and invalidate CloudFront.
4. Check `/atlas/` says `AWS DynamoDB 연동`, `/pipeline/` says `AWS DynamoDB API 데이터`, and project detail says AWS lookup succeeded.
5. Execute and capture AppSync `addGuestbookEntry` → `listGuestbookEntries` with matching `entryId`. Only enable public key for supervised class testing, not long-term public anonymous writes.
6. Generate bounded test traffic, collect CloudWatch, optional Cost Explorer, read-only evidence and genuine console screenshots.
7. **Preserve all resources** as requested; report omission of deletion evidence explicitly, do not substitute fake screenshots.

## Proof limitations

No AWS browser control or authenticated AWS API session was available in this Chat mode while this matrix was written. The code, CI, and artifacts can be verified through GitHub, but completed AWS deployment and actual CloudWatch metrics must not be claimed until an AWS session is available.
