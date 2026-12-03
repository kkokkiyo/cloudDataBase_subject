# 클라우드데이터베이스 14주차: 웹앱 운영·모니터링 및 리소스 정리 보고서

> 상태: **최종 실측 전 제출 초안**. 인프라 생성·운영 지표·리소스 삭제 완료를 증명하는 실계정 캡처는 이 문서에 아직 포함되지 않았다. 측정하지 않은 수치를 임의로 기재하지 않는다.
>
> 평가 기준: 14주차 공지의 CloudWatch 트래픽 모니터링 캡처, 서비스 인사이트 분석, AWS 리소스 삭제 완료 화면.

## 1. 프로젝트 개요

- 소스 저장소: https://github.com/kkokkiyo/cloudDataBase_subject
- 정적 사이트(12주차): https://d6oennms0h6ql.cloudfront.net/
- 강의 기반 개발 흐름: Codex / GitHub 소스 관리 → Astro 빌드 → S3 비공개 버킷 → CloudFront OAC → AppSync GraphQL 및 DynamoDB (방명록) → CloudWatch 분석
- Research Atlas·Pipeline Replay는 API Gateway → Lambda → DynamoDB의 별도 읽기 전용 경로를 사용하도록 설계.
- 13주차 코드 및 정적 검사 CI 성공: https://github.com/kkokkiyo/cloudDataBase_subject/actions/runs/45957550146
- **중요:** GitHub Actions 성공은 AWS 실배포 및 정상 운영의 증거가 아니다.

### 교수님 강의의 최종 제출 기준

전사본 약 03:18~04:13에서 교수는 최종 서비스의 AWS 게시와, 실제 서비스 클릭·DB 사용량 등 트래픽이 발생한 것을 CloudTrail/CloudWatch에서 관찰하여 최종 리포트로 작성하도록 설명했다. 따라서 단순 코드 화면보다 **실제 AWS 요청과 결과가 함께 찍힌 운영 증빙**에 집중한다.

## 2. 운영 실험 환경

| 항목 | 사용 서비스 | 실제 확인 결과 |
| --- | --- | --- |
| 정적 웹사이트 | S3 + CloudFront + OAC | [AWS에서 확인 후 입력] |
| GraphQL API | AppSync (GraphQL, 임시 API key) | [API ID/상태 입력] |
| 데이터 저장 | DynamoDB Guestbook (PK, SK) | [테이블명/상태 입력] |
| IAM | AppSync 데이터소스 접근 최소 권한 Role | [Role 및 ARN 입력 또는 마스킹] |
| 기타 API | API Gateway + Lambda | [API 엔드포인트 및 응답 입력] |
| 모니터링 | CloudWatch AppSync 지표 및 Logs | [측정 기간 입력] |

### 2.1 실제 기능 테스트

1. AWS AppSync 콘솔에서 임시 API key가 유효한지 확인하고, 테스트용 이름과 문구만 사용한다.
2. addGuestbookEntry Mutation으로 1건 등록한 뒤 반환된 entryId를 기록한다.
3. listGuestbookEntries Query에서 동일한 entryId와 message가 조회되는지 검증한다.
4. 로그인하지 않은 브라우저에서 CloudFront /guestbook/ 화면을 열어 등록·새로고침 후 데이터가 유지되는지 확인한다.
5. Research Atlas 기술 필터, Pipeline Replay 4단계 이동을 검증한다.
6. 실제 요청 수와 시각을 기록한다. 테스트 트래픽은 일반 사용자 방문 수와 혼동하지 않는다.

### 2.2 실제 테스트 결과 표

| 검증 항목 | 결과 | 증빙 파일 |
| --- | --- | --- |
| AppSync Query 실행 | [성공/실패/미실행] | [캡처 이름] |
| AppSync Mutation 실행 | [성공/실패/미실행] | [캡처 이름] |
| DynamoDB 방명록 항목 저장 | [성공/실패/미실행] | [캡처 이름] |
| CloudFront 로그인 없는 글 등록 | [성공/실패/미실행] | [캡처 이름] |
| 페이지 새로고침 후 목록 유지 | [성공/실패/미실행] | [캡처 이름] |
| Atlas/Replay 실제 기능 | [성공/실패/미실행] | [캡처 이름] |

## 3. CloudWatch 관찰

기록은 **하나의 공통 관찰 기간(KST 시작/종료)**으로 통일한다. AppSync GraphQL 메트릭은 AWS/AppSync 네임스페이스와 GraphQLAPIId 차원에서 조회한다. 주로 Requests, 4XXError, 5XXError, Latency를 활용한다.

| 지표 | 측정값 | 캡처/의미 |
| --- | --- | --- |
| 관찰 기간 시작(KST) | [실측] | 시작·종료 시각 모두 표시 |
| 관찰 기간 종료(KST) | [실측] |  |
| AppSync Requests (Sum) | [실측] | 요청 수 |
| AppSync 4XXError (Sum) | [실측] | 요청 오류 |
| AppSync 5XXError (Sum) | [실측] | 서버 오류 |
| AppSync Latency (Average, ms) | [실측] | 평균 지연 |
| DynamoDB ConsumedReadCapacityUnits | [실측] | 읽기 사용량 |
| DynamoDB ConsumedWriteCapacityUnits | [실측] | 쓰기 사용량 |
| 방명록 등록 성공 건수 | [실측] | Mutation 성공 |
| 방명록 조회 성공 건수 | [실측] | Query 성공 |

- 오류율(%) = (동일 기간 4XXError 합계 + 5XXError 합계) / Requests 합계 × 100.
- GraphQL 응답은 HTTP 200이어도 JSON errors가 존재할 수 있어 AppSync 4XX/5XX 지표와 Resolver 로그를 구분한다.
- 오류가 관측되지 않으면 실제 0건으로 기록하고 가상의 오류 이력을 만들지 않는다.
- 메트릭이 아직 나타나지 않는다면 시간 범위·API ID·메트릭 지연·테스트 요청 여부부터 점검한다.
- 과제용 작은 규모의 요청만 수행한다. 요청을 반복해서 과금이나 스팸 위험을 키우지 않는다.

### 3.1 캡처할 장면

| 파일명 예시 | 화면 구성 및 확인 사항 |
| --- | --- |
| 14-01-guestbook-anonymous.png | 로그아웃/시크릿 모드 방문 화면 |
| 14-02-guestbook-registered.png | 브라우저 등록 및 새로고침 후 글 표시 |
| 14-03-appsync-test.png | AppSync Query 및 Mutation 결과와 동일 entryId |
| 14-04-cloudwatch-requests.png | AWS/AppSync Requests 그래프, GraphQLAPIId, 측정 기간 |
| 14-05-cloudwatch-errors.png | 4XXError/5XXError 결과 |
| 14-06-cloudwatch-latency.png | Latency 그래프 및 단위 |
| 14-07-dynamodb-metrics.png | Guestbook ConsumedRead/WriteCapacityUnits |
| 14-08-appsync-logs.png | 로그 및 오류가 없다면 오류 없음 설명 |
| 14-09-stack-delete.png | 13주차 CloudFormation 스택 삭제 완료 |
| 14-10-resources-gone.png | AppSync 및 DynamoDB 대상 리소스가 없는 화면 |

**실제 캡처:** [현재 없음 — AWS 실계정에서 촬영 후 여기에 삽입]

## 4. 서비스 인사이트 보고서

### 4.1 관측 목적과 방법

본 과제는 자기소개 웹앱의 방명록을 AppSync GraphQL로 등록·조회하며 실제 요청 수, 오류 수, 응답시간 및 DynamoDB 접근량을 계측하여 서비스 안정성을 점검하는 것이 목적이다. 소수의 통제된 테스트 요청으로 구성되므로 결과를 실제 외부 사용자 패턴이라고 과도하게 해석하지 않는다.

### 4.2 관찰 결과

- 사용 패턴: [관찰 기간 및 조회/쓰기 횟수 실측 후 기입]
- 오류 빈도: [4XX/5XX 횟수, 오류율 실측 후 기입]
- 성능: [Latency 평균/최대/관찰 기준 실측 후 기입]
- 데이터 활용: [DynamoDB 읽기·쓰기 사용량 실측 후 기입]
- 오류 로그: [실제로 발생한 로그 이벤트, 원인, 해결과 재검증]
- 데이터 한계: 과제 시연을 위한 소규모 통제 요청으로 실제 대규모 트래픽 추정이 어렵다.

### 4.3 개선 방향

1. **공개 키 및 남용 방지:** AppSync 공개 API Key는 일반 사용자 인증 수단이 아니다. 이 수업에서는 짧은 시간만 사용하고 시험 종료 후 폐기한다. 장기 서비스는 Cognito 인증, WAF/rate limiting, 봇 방어 등을 검토한다.
2. **오류 감지:** 4XXError·5XXError·Latency를 CloudWatch 알람과 연결하고 AppSync 리졸버 오류를 조사할 수 있게 한다.
3. **데이터 관리:** 입력 길이·형식 검증, 필요한 최소 정보만 저장, CloudWatch 로그에 이용자 메시지와 개인정보가 노출되지 않게 한다.
4. **비용:** DynamoDB/CloudWatch/AppSync의 사용량과 로그 보관 기간을 제어하고 실습 후 과제용 리소스를 종료한다.
5. **서비스 품질:** 정상 요청의 응답시간과 오류를 지속 모니터링하고, 문제가 생기면 사용자에게 명확한 오류 표시와 재시도 방식을 제공한다.

### 4.4 결론 (운영 완료 후 수정)

[실제로 관측한 수치만 입력] 요청 [ ]건 중 오류 [ ]건, 평균 지연 [ ]ms가 확인되었고, 방명록 저장 및 조회 검증 결과 [ ]이다. 개선 우선순위는 [ ]이며, 스크린샷 [ ]에 측정 내용을 제시하였다. 운영 종료 후 [ ] 스택을 [ ] 시각에 정리하였고 삭제 결과는 [ ] 캡처에서 확인된다.

## 5. AWS 리소스 정리 및 삭제 증빙

**실측 전에는 리소스를 삭제하지 않는다.** CloudFormation DeleteStack은 데이터베이스 등의 실제 데이터를 삭제할 수 있으므로 스택과 리소스가 수업 과제용인지 확인하고 실행한다.

1. AppSync API Key 사용 종료, 로그·메트릭 및 화면 캡처 파일 저장.
2. CloudFormation에서 13주차 과제용 스택 이름 및 물리 리소스 ID 확인.
3. 과제용 스택(예: portfolio-week13)의 삭제를 실행하고 완료될 때까지 상태 확인.
4. CloudFormation 스택 삭제 완료, DynamoDB 과제 테이블 없음, AppSync API 없음 화면을 캡처.
5. 12주차 사이트 CloudFront/S3는 별도 스택이므로 이 과제의 정리 범위를 확인한 후 처리. 기존 S3 템플릿에 DeletionPolicy: Retain이 있다면 스택만 삭제해도 버킷이 남는다.
6. CloudWatch 로그 그룹·잔여 IAM Role·API Gateway 및 비용 발생 자원의 잔여 여부도 점검한다.

### 리소스 삭제 완료 기록

- 13주차 CloudFormation 스택: [삭제 전 이름], [삭제 결과], [시각]
- AppSync API 및 키: [삭제 결과]
- DynamoDB Guestbook/기타 과제 테이블: [삭제 결과]
- Lambda / API Gateway / 관련 IAM Role: [삭제 결과]
- CloudWatch Logs, 기타 유휴 비용 자원: [잔여 점검 결과]
- 삭제 캡처: [파일명 삽입]

## 6. 제출 판단

- [x] 14주차 7문항의 문제 원본·보기별 해설·정답: docs/week14-quiz-essay.md
- [x] 추가 주관식 4문항의 모범답안 및 강의 전사본 근거
- [x] 모니터링 계획과 서비스 인사이트 보고서 본문
- [ ] AWS에 실제 배포된 방명록 및 동적 API 검증
- [ ] CloudWatch 수치 및 실촬영 캡처
- [ ] 측정값을 반영한 분석 결론
- [ ] 14주차 리소스 삭제 후 증빙

따라서 **현 상태는 답안·보고서 초안이며 실습 최종 제출본은 아니다.** AWS 실계정 운영 자료가 필요하다.

## 참고자료
- 14-1 / 14-2 / 14-3 강의 슬라이드 PDF
- UnivAI 「클라우드 데이터베이스 14주차」 자동 전사본
- AWS AppSync GraphQL 모니터링: https://docs.aws.amazon.com/ko_kr/appsync/latest/devguide/monitoring.html
- CloudFormation 스택 삭제: https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-delete-stack.html
- 삭제 정책 Retain: https://docs.aws.amazon.com/ko_kr/AWSCloudFormation/latest/TemplateReference/aws-attribute-deletionpolicy.html
