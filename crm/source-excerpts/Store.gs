// 실제 Apps Script 원본의 선택 발췌. 설정/저장소 등 의존 함수는 미포함. 단독 실행 불가.
function route_(type, assign) {
  var r = routeRow_(type), me = ownerEmail_();
  if (!r) return { owner: me, cc: [], teams: false, pipeline: pipelineOf_(type) };
  var owners = splitEmails_(r['담당자']);
  var owner = owners[0] || '';
  if (String(r['배정 방식']).trim() === '순환' && owners.length > 1) {
    var props = PropertiesService.getScriptProperties(), key = 'RR_' + r['문의유형'];
    var n = Number(props.getProperty(key) || 0);
    owner = owners[n % owners.length];
    if (assign) props.setProperty(key, String(n + 1));
  }
  
  return { owner: owner, cc: [], teams: String(r['Teams 알림']).toUpperCase() === 'Y',
    pipeline: String(r['파이프라인'] || '') || pipelineOf_(type) };
}

function addTicket_(t) {
  var lock = LockService.getScriptLock(); lock.waitLock(30000);
  try {
    if (t['원본ID']) {
      var dup = readAll_(CRM.tabs.tickets).filter(function (x) { return String(x['원본ID']) === String(t['원본ID']); })[0];
      if (dup) return dup.ID;
    }
    var at = t['접수일시'] instanceof Date ? t['접수일시'] : new Date();
    var row = Object.assign({
      'ID': nextId_(at), '접수일시': at, '언어': 'ko', '분류': categoryOf_(t['문의유형']), '단계': '시작 전', '알림': '대기', '수정일시': new Date()
    }, t);
    appendObj_(CRM.tabs.tickets, row);
    return row.ID;
  } finally { lock.releaseLock(); }
}

