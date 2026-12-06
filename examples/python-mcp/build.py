"""Build reproducible, offline portfolio and verification artifacts."""
from pathlib import Path
import html
import json
import re
import subprocess
import sys
import unittest
import io
from ops import connect, seed, report, transfer, deliver_mock

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'artifacts'

def inline(text):
    text=html.escape(text)
    text=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',text)
    return re.sub(r'`([^`]+)`',r'<code>\1</code>',text)

def article(markdown):
    chunks=[]; in_list=False; section=False
    for line in markdown.splitlines():
        if not line.startswith('- ') and in_list:
            chunks.append('</ul>'); in_list=False
        if line.startswith('# '): continue
        if line.startswith('## '):
            if section: chunks.append('</section>')
            title=line[3:]; slug='section-'+str(sum(c.startswith('<section') for c in chunks))
            chunks.append(f'<section id="{slug}"><h2>{inline(title)}</h2>'); section=True
        elif line.startswith('### '): chunks.append('<h3>'+inline(line[4:])+'</h3>')
        elif line.startswith('- '):
            if not in_list: chunks.append('<ul>'); in_list=True
            chunks.append('<li>'+inline(line[2:])+'</li>')
        elif line.startswith('> '): chunks.append('<aside>'+inline(line[2:])+'</aside>')
        elif line.strip(): chunks.append('<p>'+inline(line)+'</p>')
    if in_list: chunks.append('</ul>')
    if section: chunks.append('</section>')
    return '\n'.join(chunks)

def table(rows,cols):
    return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+html.escape(label)+'</th>' for key,label in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(row.get(key) if row.get(key) is not None else '미할당'))+'</td>' for key,label in cols)+'</tr>' for row in rows)+'</tbody></table></div>'

def build():
    OUT.mkdir(exist_ok=True)
    stream=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(ROOT),pattern='test_ops.py')
    tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    log=stream.getvalue()
    (OUT/'test-results.txt').write_text(log,encoding='utf-8')
    if not tests.wasSuccessful():
        print(log); raise SystemExit('Tests failed; no portfolio built')
    db=connect();seed(db);snapshot=report(db)
    (OUT/'report.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    before=dict(db.execute("SELECT * FROM tickets WHERE id='REQ-0001'").fetchone())
    transfer(db,'REQ-0001','agent-a','agent-b',1)
    deliver_mock(db)
    scenario={'data_type':'synthetic','before':before,'after':dict(db.execute("SELECT * FROM tickets WHERE id='REQ-0001'").fetchone()),'audit':[dict(r) for r in db.execute("SELECT * FROM audit WHERE ticket_id='REQ-0001'")],'notification_recovery':report(db)['failures']}
    (OUT/'handoff-scenario.json').write_text(json.dumps(scenario,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'portfolio-replay','version':'1.0'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'get_operations_health','arguments':{}}}]
    p=subprocess.run([sys.executable,str(ROOT/'mcp_server.py')],input='\n'.join(json.dumps(m) for m in messages)+'\n',text=True,capture_output=True,encoding='utf-8',check=True,timeout=15)
    transcript={'transport':'stdio','protocol':'2025-11-25','client':'automated Python subprocess, not a live LLM session','requests':messages,'responses':[json.loads(l) for l in p.stdout.splitlines()]}
    (OUT/'mcp-transcript.json').write_text(json.dumps(transcript,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    narrative=article((ROOT/'PORTFOLIO.md').read_text(encoding='utf-8'))
    dashboard=table(snapshot['tickets'],[('id','요청'),('category','유형'),('owner','담당자'),('state','처리 상태')])
    missing=html.escape((ROOT/'sql/missing.sql').read_text(encoding='utf-8'))
    page='''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>원수림 — 운영 자동화 포트폴리오</title><style>
    :root{--ink:#172b35;--muted:#51646c;--teal:#096f65;--paper:#f5f4ef;--line:#dbe2df}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font-family:'Malgun Gothic','Apple SD Gothic Neo',sans-serif;line-height:1.85}a{color:var(--teal)}nav{max-width:1120px;margin:auto;padding:22px 28px;display:flex;justify-content:space-between;font-size:13px;gap:15px}nav strong{letter-spacing:2px}main{max-width:1120px;margin:auto;padding:0 28px 60px}.hero{background:#123c40;color:white;padding:58px;border-radius:24px;margin-bottom:24px}.eyebrow{font-size:12px;letter-spacing:2px;color:#9edbd0}h1{font-size:clamp(32px,4vw,52px);line-height:1.35;letter-spacing:-2px;max-width:850px;margin:20px 0 25px}.hero p{max-width:700px;color:#d1e6e2}.tags{display:flex;gap:8px;flex-wrap:wrap;margin-top:28px}.tags span{border:1px solid #578381;border-radius:40px;padding:5px 15px;font-size:12px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:24px 0}.card{background:white;border:1px solid var(--line);padding:24px;border-radius:16px}.card b{display:block;font-size:30px;color:var(--teal)}.card small{color:var(--muted)}section{background:white;border:1px solid var(--line);border-radius:18px;padding:32px 42px;margin:20px 0;scroll-margin-top:20px}h2{font-size:25px;letter-spacing:-.8px;line-height:1.5;margin:0 0 24px;padding-bottom:16px;border-bottom:1px solid var(--line)}h3{font-size:18px;margin:26px 0 10px}p,li{font-size:15px}p{margin:14px 0}aside{background:#e8f2ef;border-left:3px solid var(--teal);padding:16px 20px;font-size:13px;border-radius:0 8px 8px 0;margin:24px 0}.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:24px 0}.flow div{background:#edf4f1;border-top:3px solid var(--teal);padding:18px 12px;font-size:14px}.flow small{display:block;color:var(--muted);font-size:11px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.kpis div{padding:16px;background:#f1f5f3;border-radius:10px}.kpis b{font-size:30px;display:block}.kpis small{font-size:12px;color:var(--muted)}table{width:100%;border-collapse:collapse;font-size:13px;margin-top:20px}th,td{text-align:left;border-bottom:1px solid var(--line);padding:13px 10px}th{color:var(--muted);background:#f7f9f8}.table-wrap{overflow:auto}pre{overflow:auto;background:#102c32;color:#dcece8;padding:22px;border-radius:10px;font-size:12px;line-height:1.8}code{font-family:Consolas,monospace;font-size:.94em}details{margin:18px 0}summary{cursor:pointer;color:var(--teal);font-weight:bold}footer{font-size:12px;color:var(--muted);padding:20px 0}.caption{font-size:12px;color:var(--muted)}.proof{display:grid;grid-template-columns:1fr 1fr;gap:22px}.proof>div{min-width:0}.ok{color:var(--teal);font-weight:bold}@media(max-width:720px){main{padding:0 14px 30px}.hero{padding:30px 24px}section{padding:25px 22px}.grid,.proof{grid-template-columns:1fr}.kpis{grid-template-columns:1fr 1fr}.flow{grid-template-columns:1fr}.flow div{padding:10px}h2{font-size:22px}nav{padding:16px}.hero h1{letter-spacing:-1px}}@media print{body{background:white}.hero{print-color-adjust:exact;-webkit-print-color-adjust:exact}section{break-inside:avoid;margin:12px 0;padding:20px;border:0;border-top:1px solid var(--line)}nav{display:none}details{display:block}.grid{break-inside:avoid}h1{font-size:36px}main{padding:0}.hero{padding:30px}a{color:inherit}pre{white-space:pre-wrap}}
    </style></head><body><nav><strong>SURIM WON</strong><span>AX PORTFOLIO · 2026.12</span></nav><main>
    <header class="hero"><div class="eyebrow">OPERATIONS AUTOMATION · CASE STUDY</div><h1>문의에 답하는 것을 넘어,<br>문의가 처리되는 구조를<br>개선했습니다.</h1><p>누가 맡고, 어디까지 처리했고, 무엇이 멈췄는지.<br>현업에서 발견한 문제를 운영 규칙과 검증 가능한 도구로 바꾸는 과정.</p><div class="tags"><span>원수림</span><span>제품 PM → AX</span><span>합성 데이터 재현</span></div></header>
    <div class="grid"><div class="card"><small>01 · 업무 문제</small><b>배정과 이관</b><p>답변 자동화 전에 책임과 처리 흐름을 정리합니다.</p></div><div class="card"><small>02 · 시스템 관점</small><b>실패의 가시화</b><p>자동화가 실패해도 요청과 확인할 근거를 남깁니다.</p></div><div class="card"><small>03 · 검증 방식</small><b>실행 가능한 증거</b><p>SQL · Python · MCP를 하나의 운영 문제에 연결합니다.</p></div></div>
    <section><h2>한눈에 보는 재현 구조</h2><div class="flow"><div>01 접수 원장<small>요청 ID · 중복 방지</small></div><div>02 분류·배정<small>불확실하면 검토 대기</small></div><div>03 이관·상태<small>권한 · 버전 · 변경 기록</small></div><div>04 알림 처리<small>모의 발송 · 제한된 재시도</small></div><div>05 운영 점검<small>SQL 집계 → MCP 조회</small></div></div><aside>회사 시스템 복제본이 아닙니다. 실제 업무에서 다룬 문제를 Python·SQLite의 독립 예제로 재구성했습니다. 회사 정보와 외부 통신이 없습니다.</aside></section>
    <section id="demo"><h2>실행 화면 · 가상 운영 현황</h2><p class="caption">고정 기준: 2026-12-02 00:00 UTC · 합성 요청 6건 · 아래는 실행 결과의 정적 스냅샷입니다.</p>
    <div class="kpis"><div><small>접수 원장 / 티켓</small><b>6 / 5</b></div><div><small>생성 누락 후보</small><b>1</b></div><div><small>미할당 요청</small><b>2</b></div><div><small>24시간 경과 미완료</small><b>2</b></div></div>__TABLE__<p class="caption">REQ-0004는 원장에만 있어 티켓 목록에 표시되지 않습니다. 아래 대조 쿼리가 해당 ID를 찾습니다. 미할당과 지연은 중복될 수 있습니다.</p>
    <div class="proof"><div><h3>SQL · 접수와 처리 대조</h3><pre>__SQL__</pre><p class="ok">결과: REQ-0004 · 접수 후 10,800초</p></div><div><h3>이관 시나리오 · 실행 결과</h3><p>REQ-0001 · agent-a → agent-b</p><ul><li>수정 버전 1 → 2</li><li>변경 전후 담당자와 실행 주체 기록</li><li>새 담당자의 Teams 모의 알림 생성</li><li>재시도 후 발송 실패 목록 0건</li></ul><p class="caption">외부로 발송하지 않는 모의 시나리오입니다. 기존 회사의 발송 성공률을 의미하지 않습니다.</p></div></div></section>
    <section><h2>검증 결과 · __TESTS__개 테스트 통과</h2><p>중복·이관 권한·동시 수정 충돌·알림 실패와 복구·누락 대조를 확인했습니다. MCP는 별도 프로세스를 실제로 실행해 초기화와 도구 호출의 왕복을 검사했습니다.</p><details><summary>전체 테스트 결과 보기</summary><pre>__LOG__</pre></details><p class="caption">단위·통합 테스트 결과입니다. 실환경 부하·실제 인증·메일 수신·Claude 앱 연결은 검증 범위 밖입니다.</p></section>
    __NARRATIVE__
    <footer>PUBLIC PORTFOLIO · 원수림 · 합성 데이터 및 독립 재현물<br>AI 협업으로 제작한 지원 준비 산출물입니다. 실제 업무 경험과 이번 구현 범위를 본문에서 구분했습니다. 외부 폰트·분석 스크립트·네트워크 호출이 없습니다.</footer></main></body></html>'''
    for key,value in {'__TABLE__':dashboard,'__SQL__':missing,'__TESTS__':str(tests.testsRun),'__LOG__':html.escape(log),'__NARRATIVE__':narrative}.items(): page=page.replace(key,value)
    (ROOT/'portfolio.html').write_text(page,encoding='utf-8')
    print(f'Built portfolio.html; {tests.testsRun} tests passed; MCP subprocess verified.')

if __name__=='__main__': build()
