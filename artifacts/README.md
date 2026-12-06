# 실행 증빙

모든 결과는 합성 데이터 기반 재현입니다. 회사 운영 수치가 아닙니다.

- `report.json`: 접수 누락 후보·미할당·지연·모의 발송 실패 조회
- `handoff-scenario.json`: 담당자 이관 전후와 변경 기록
- `mcp-transcript.json`: 별도 프로세스로 실행한 MCP 초기화·조회 왕복
- `test-results.txt`: 21개 자동 테스트 실행 결과

저장소 루트에서 `python build.py`로 재생성할 수 있습니다.
