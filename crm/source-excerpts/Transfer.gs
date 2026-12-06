// 실제 Apps Script 원본의 선택 발췌. 설정/저장소 등 의존 함수는 미포함. 단독 실행 불가.
function requestTransferApproval(id) {
  transfersOn_();
  var me = requireMe_();
  var x = findTransfer_(id);
  if (['초안', '반려'].indexOf(x['상태']) < 0) throw new Error('초안 상태에서만 승인 요청할 수 있습니다');
  if (!splitEmails_(x['받는 주소']).length && !testMode_()) throw new Error('받는 주소를 넣어 주세요');
  setCells_(CRM.tabs.transfers, x._row, { '상태': '승인 대기', '요청자': me.email, '요청일시': new Date() });
  var t = findTicket_(x['문의ID']);
  appendObj_(CRM.tabs.log, { '일시': new Date(), '문의ID': t.ID, '작성자': me.email, '항목': '외부 이관', '이전': '초안', '이후': '승인 대기 · ' + x['이관처'] });
  notifyPeople_([ownerEmail_()], '[이관 승인 요청] ' + x['이관처'] + ' · ' + t['제목'],
    me.name + '님이 이 문의를 ' + x['이관처'] + '(으)로 넘기는 메일 승인을 요청했습니다.\n받는 사람: ' + (x['받는 주소'] || '(비어 있음)') +
    '\n\nCRM에서 초안을 확인하고 승인하면 그때 발송됩니다.', t, '이관 승인 요청');
  return transferOut_(findTransfer_(id));
}

