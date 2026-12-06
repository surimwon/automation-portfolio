# 운영 자동화 · 원수림

## 무엇을 검토할 수 있나요?
- **실무 판단:** 접수 누락 발견 → 티켓·배정·이관·상태 관리 → 운영 정책 → 팀 교육 → 자체 CRM 시범 운영.
- **Python·SQL 재현:** 접수 원장/티켓 대조, 미할당·지연 조회, 이관 권한·변경 이력, 알림 실패·재시도.
- **MCP 재현:** 합성 운영 데이터를 조회하는 로컬 stdio 도구. 외부 접속·실제 발송 없음.
- **고객 재활성화 SQL:** 과거 유료 결제 + 현재 무료 플랜 + 마케팅 동의 조건. 가상 스키마에서 재현.

## 실제 경력과 제출용 구현 구분
실무 자체 CRM은 Apps Script·Sheets 기반으로 단독 기획·AI 활용 구현하고 소규모 시범 운영했습니다. 대화 데이터 수집·대시보드 연계는 백엔드 개발자가 구현했고, 저는 요구사항 정의·검수·Claude 분석 지침·주간 보고 구성을 맡았습니다.

이 저장소의 Python·SQLite·MCP는 **실무 설계를 바탕으로 AI의 도움을 받아 새로 만든 제출용 데모**이며 회사 운영 코드가 아닙니다. 실제 회사에 Python/MCP 시스템을 배포했다는 의미가 아닙니다. SQL도 당시 Sigma 원본이 아닌 재현 쿼리입니다. 회사 데이터·인증정보는 포함하지 않습니다.

## 실행 (Python 3.10+, 추가 패키지 불필요)
```sh
python -m unittest -v
python build.py
python reactivation-sql/verify.py
```
`artifacts/test-results.txt`, `artifacts/report.json`, `artifacts/mcp-transcript.json`에서 검증 결과를 볼 수 있습니다. MCP 왕복은 Python 테스트 클라이언트로 확인하며 실제 Claude 호스트 연결 검증과는 구분합니다.

## 읽는 순서
1. [설계와 판단](PORTFOLIO.md)
2. [구현의 선택과 한계](DECISIONS.md)
3. [운영 Python](ops.py), [SQL](sql/), [MCP](mcp_server.py)
4. [재활성화 대상 추출 SQL](reactivation-sql/query.sql)

## SEO 이상 감지 사례
사람이 페이지를 순회하던 점검을 Apps Script의 주기 점검과 이메일·Teams 알림으로 전환한 경험입니다. 이후 일시적 오류가 반복 알림을 유발해 재확인·중복 억제·심각도별 알림을 조정했습니다. 이 저장소에는 해당 회사 Apps Script 원본을 넣지 않았으며 화면·판단은 별도 포트폴리오 PDF에 있습니다.

## 공개 범위
채용 검토를 위한 공개 포트폴리오입니다. 회사 운영 코드·고객 데이터·인증정보를 포함하지 않는 독립 재현물입니다. 이력서·전화번호·사진은 포함하지 않습니다.
