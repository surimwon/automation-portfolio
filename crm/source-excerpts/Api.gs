// 실제 Apps Script 원본의 선택 발췌. 설정/저장소 등 의존 함수는 미포함. 단독 실행 불가.
function conflicts_(t, base, fields, me) {
  if (!base || !fields.length) return null;
  var b = new Date(base).getTime();
  if (isNaN(b) || !(t['수정일시'] instanceof Date) || t['수정일시'].getTime() <= b + 999) return null;
  var hits = readAll_(CRM.tabs.log).filter(function (l) {
    return l['문의ID'] === t.ID && l['일시'] instanceof Date && l['일시'].getTime() > b + 999 && fields.indexOf(l['항목']) >= 0 &&
      String(l['작성자']).toLowerCase() !== String((me && me.email) || me || '').toLowerCase();
  });
  if (!hits.length) return null;
  return {
    conflict: true, fields: uniq_(hits.map(function (l) { return String(l['항목']); })),
    recent: hits.slice(-3).map(function (l) { return { at: iso_(l['일시']), by: String(l['작성자']).toLowerCase(), byName: userName_(l['작성자']) || String(l['작성자']), field: l['항목'], from: String(l['이전']), to: String(l['이후']) }; }),
    latest: ticketOut_(t)
  };
}



function updateTicket(id, patch) {
  var me = requireMe_();
  var t, cells = {}, changes = [], now = new Date();
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    t = findTicket_(id);
    var touched = Object.keys(PATCH_FIELDS).filter(function (k) { return patch[k] !== undefined; }).map(function (k) { return PATCH_FIELDS[k]; });
    if (patch.stage === '완료') touched.push('결과', '종료 사유');
    if (!patch.force) {
      var c = conflicts_(t, patch.base, touched, me);
      if (c) return c; 
    }
    var users = readAll_(CRM.tabs.users).map(function (u) { return String(u['이메일']).toLowerCase(); });
    function change(field, col, val) {
      if (val === undefined || val === null || String(val) === String(t[col] === undefined ? '' : t[col])) return;
      cells[col] = val; changes.push({ field: field, from: String(t[col] || ''), to: String(val) });
    }
    if (patch.owner !== undefined) {
      var o = String(patch.owner || '').trim().toLowerCase();
      if (o && users.indexOf(o) < 0 && splitEmails_(routeRow_(t['문의유형']) && routeRow_(t['문의유형'])['담당자']).indexOf(o) < 0) throw new Error('사용자 탭에 없는 담당자입니다');
      change('담당자', '담당자', o);
    }
    if (patch.title !== undefined) {
      var ti = String(patch.title || '').replace(/\s+/g, ' ').trim().slice(0, 150);
      if (!ti) throw new Error('제목을 입력해 주세요');
      change('제목', '제목', ti);
    }
    if (patch.cc !== undefined) {
      var cc = uniq_((patch.cc || []).map(function (x) { return String(x).toLowerCase(); })).filter(function (x) { return /@/.test(x); });
      change('참조', '참조', cc.join(', '));
    }
    if (patch.type !== undefined) {
      if (CRM.types.indexOf(patch.type) < 0) throw new Error('문의 유형이 올바르지 않습니다');
      change('문의 유형', '문의유형', patch.type);
      if (cells['문의유형']) {
        cells['분류'] = categoryOf_(patch.type);
        
        if (patch.pipeline === undefined && t['파이프라인'] !== '제휴·홍보') change('구분', '파이프라인', pipelineOf_(patch.type));
      }
    }
    if (patch.result === '대응 제외') { patch.stage = '대응 안 함'; delete patch.result; } 
    if (patch.stage !== undefined) {
      patch.stage = stageOf_(patch.stage); 
      if (CRM.stages.indexOf(patch.stage) < 0) throw new Error('단계 값이 올바르지 않습니다: ' + patch.stage);
      change('단계', '단계', patch.stage); 
    }
    if (patch.result !== undefined && patch.result !== '') {
      var pr = resultOf_(patch.result);
      if (CRM.results.indexOf(pr) < 0) throw new Error('결과 값이 올바르지 않습니다');
      change('결과', '결과', pr);
    }
    if (patch.reason !== undefined) change('종료 사유', '종료 사유', String(patch.reason).trim().slice(0, 300));
    if (patch.pipeline !== undefined) {
      if (pipelines_().indexOf(patch.pipeline) < 0) throw new Error('구분 값이 올바르지 않습니다');
      change('구분', '파이프라인', patch.pipeline);
    }
    if (patch.labels !== undefined) {
      var known = labelsAll_().map(function (l) { return l.label; });
      var ls = uniq_((patch.labels || []).map(function (x) { return String(x).trim(); }).filter(Boolean)).slice(-1); 
      ls.forEach(function (l) { if (known.indexOf(l) < 0) throw new Error('라벨 탭에 없는 라벨입니다: ' + l); });
      change('라벨', '라벨', ls.join(', '));
    }
    if (!changes.length) return getTicket(id);
    var newStage = cells['단계'] || t['단계'] || '시작 전';
    if (newStage !== '시작 전' && !(t['첫 응답일시'] instanceof Date)) cells['첫 응답일시'] = now;
    if (newStage === '완료' && t['단계'] !== '완료') cells['완료일시'] = now;
    if (newStage !== '완료' && t['단계'] === '완료') { cells['완료일시'] = ''; cells['결과'] = ''; }
    cells['수정일시'] = now;
    setCells_(CRM.tabs.tickets, t._row, cells);
    var logRows = changes.map(function (c) {
      return { '일시': now, '문의ID': id, '작성자': me.email, '항목': c.field, '이전': c.from, '이후': c.to };
    });
    if (patch.force) {
      var over = conflicts_(t, patch.base, touched, me);
      if (over) logRows.push({ '일시': now, '문의ID': id, '작성자': me.email, '항목': '덮어쓰기',
        '이전': over.recent.map(function (r) { return r.byName + ' ' + r.field + ' → ' + r.to; }).join(' / '), '이후': '내 값으로 저장: ' + touched.join(', ') });
    }
    writeObjs_(CRM.tabs.log, logRows);
  } finally { lock.releaseLock(); }
  var fresh = findTicket_(id);
  if (cells['담당자'] && cells['담당자'] !== me.email) {
    inboxAdd_(cells['담당자'], '배정', id, me.name + '님이 담당자로 지정했습니다 · ' + t['제목']);
    notifyPeople_([cells['담당자']], '[담당 지정] ' + t['제목'], me.name + '님이 이 문의의 담당자로 지정했습니다.', fresh, '담당 지정');
  }
  if (cells['참조']) {
    var added = splitEmails_(cells['참조']).filter(function (x) { return splitEmails_(t['참조']).indexOf(x) < 0 && x !== me.email; });
    if (added.length) notifyPeople_(added, '[참조 추가] ' + t['제목'], me.name + '님이 이 문의에 참조로 넣었습니다.', fresh, '참조 추가');
  }
  return getTicket(id);
}



function addNote(id, text, tagged, base) {
  var me = requireMe_();
  text = String(text || '').trim();
  if (!text) throw new Error('노트 내용을 입력해 주세요');
  if (text.length > 5000) throw new Error('노트는 5,000자까지 쓸 수 있습니다');
  var t, now = new Date(), stageSkipped = false;
  tagged = uniq_((tagged || []).map(function (x) { return String(x).toLowerCase(); }).concat(mentionsIn_(text)))
    .filter(function (x) { return x !== me.email; });
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    t = findTicket_(id);
    addNoteRow_({ 'ID': 'N-' + now.getTime(), '문의ID': id, '작성일시': now, '작성자': me.email, '내용': text, '알린 사람': tagged.join(', ') });
    var cells = { '수정일시': now };
    var isOwner = String(t['담당자']).toLowerCase() === me.email;
    if (!(t['첫 응답일시'] instanceof Date) && isOwner) {
      cells['첫 응답일시'] = now;
      if (t['단계'] === '시작 전' && conflicts_(t, base, ['단계'], me)) stageSkipped = true;
      else if (t['단계'] === '시작 전') {
        cells['단계'] = '진행 중';
        appendObj_(CRM.tabs.log, { '일시': now, '문의ID': id, '작성자': me.email, '항목': '단계', '이전': '시작 전', '이후': '진행 중' });
      }
    }
    
    setCells_(CRM.tabs.tickets, t._row, cells);
  } finally { lock.releaseLock(); }
  var fresh = findTicket_(id);
  tagged.forEach(function (x) { inboxAdd_(x, '태그', id, me.name + ': ' + text.slice(0, 120)); });
  if (tagged.length) notifyPeople_(tagged, '[노트 언급] ' + t['제목'], me.name + '님이 노트에서 언급했습니다:\n' + text, fresh, '노트 언급');
  var watchers = [String(t['담당자']).toLowerCase()]
    .filter(function (x) { return x && x !== me.email && tagged.indexOf(x) < 0; });
  if (watchers.length) notifyPeople_(watchers, '[새 노트] ' + t['제목'], me.name + ': ' + text, fresh, '내 문의 새 노트');
  var out = getTicket(id); out.stageSkipped = stageSkipped; return out;
}

