// 실제 Apps Script 원본의 선택 발췌. 설정/저장소 등 의존 함수는 미포함. 단독 실행 불가.
function processQueue_() {
  sourceNamesCache_ = null; deptCache_ = null;
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) return;
  try {
    settingsCache_ = null; holidayCache_ = null;
    
    if (!CRM.slaEnabled) {
      var tsh = sheet_(CRM.tabs.tickets), last = tsh.getLastRow();
      if (last < 2) return;
      var thead = tsh.getRange(1, 1, 1, tsh.getLastColumn()).getValues()[0], ci = thead.indexOf('알림');
      if (ci >= 0 && !tsh.getRange(2, ci + 1, last - 1, 1).getValues().some(function (r) { return r[0] === '대기'; })) return;
    }
    var all = readAll_(CRM.tabs.tickets), now = new Date();
    all.filter(function (t) { return t['알림'] === '대기'; }).forEach(function (t) {
      try {
        var r = route_(t['문의유형'], true), cells = {};
        if (!t['파이프라인'] && ['form', 'webhook'].indexOf(t['경로']) >= 0) { 
          var cls = classifyText_(t['제목'], t['내용'], t['이메일']);
          if (cls.action !== 'ticket') { cells['파이프라인'] = '제휴·홍보'; t['파이프라인'] = '제휴·홍보'; cells['추가 답변'] = String(t['추가 답변'] || '') + (t['추가 답변'] ? '\n' : '') + '분류: ' + cls.reason; }
        }
        if (!t['파이프라인']) { cells['파이프라인'] = r.pipeline; t['파이프라인'] = r.pipeline; }
        if (!t['담당자'] && r.owner) { cells['담당자'] = r.owner; t['담당자'] = r.owner; inboxAdd_(r.owner, '배정', t.ID, '새 문의가 배정됐습니다 · ' + t['제목'], true); }
        if (!t['단계']) cells['단계'] = '시작 전';
        if (!t['분류']) cells['분류'] = categoryOf_(t['문의유형']);
        if (!(t['응답 기한'] instanceof Date)) { cells['응답 기한'] = dueAt_(t['접수일시'] instanceof Date ? t['접수일시'] : now, Number(setting_('응답 기한(영업일)', 1))); t['응답 기한'] = cells['응답 기한']; }
        var sug = suggestTransfer_(t);
        if (sug && !t['이관 제안']) { cells['이관 제안'] = sug; t['이관 제안'] = sug; }
        if (Object.keys(cells).length) setCells_(CRM.tabs.tickets, t._row, cells);
        if (t['파이프라인'] === '제휴·홍보') { 
          setCells_(CRM.tabs.tickets, t._row, { '알림': '조용히 보관(대응 안 함)', '접수 확인 메일': '해당 없음', '단계': '대응 안 함' });
          return;
        }
        var res = notifyNew_(t, false);
        var rc = sendReceipt_(t);
        setCells_(CRM.tabs.tickets, t._row, { '알림': '완료 ' + fmt_(new Date(), 'MM-dd HH:mm') + ' · ' + res, '접수 확인 메일': rc });
      } catch (e) {
        setCells_(CRM.tabs.tickets, t._row, { '알림': '실패: ' + String(e.message || e).slice(0, 80) });
      }
    });
    remindLate_(all, now);
  } finally { lock.releaseLock(); }
}

