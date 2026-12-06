/* Submission-only fixture adapter. NOT production server implementation.
   Uses in-memory data, no fetch, no mail, no persistence, no Google services. */
const copy=x=>JSON.parse(JSON.stringify(x));
const names=['김하늘','이서준','박지우','최도윤','정서연','강민준','윤지호','장수아','임도현','오예린'];
const users=names.map((name,i)=>({name,email:`member${i+1}@example.com`,display:name,role:i?'세일즈':'사이트 관리자',team:`운영 ${i%3+1}팀`,avatar:'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="60" height="60"><rect width="60" height="60" rx="30" fill="${['#dbeafe','#ede9fe','#dcfce7','#fce7f3','#fef3c7'][i%5]}"/><path d="M10 60c0-26 40-26 40 0" fill="${['#2563eb','#7c3aed','#16a34a','#db2777','#d97706'][i%5]}"/><circle cx="30" cy="25" r="13" fill="#f3cbb0"/><path d="M16 25q-3-23 15-20 17 0 14 22-4-11-14-12-7 10-15 10" fill="#334155"/></svg>`)}));
const subjects=['도입 상담 담당 부서 확인 요청','팀 요금제와 사용량 문의','월간 구독 환불 기준 확인','영상 생성 결과 확인 요청','계약 전 보안 자료 요청','결제 영수증 재발급 요청','교육 일정과 제공 범위 문의','해외 고객 지원 언어 문의','제품 연동 방식 문의','청구서 수신 주소 변경','플랜 변경 후 이용 범위 문의','체험 계정 생성 문의','기존 상담 내용 확인 요청','대량 사용 견적 문의','기능 지원 여부 문의','접수 완료 안내 확인','제품 이용 가이드 요청','제휴 제안 담당 부서 문의'];
const stages=['시작 전','진행 중','완료'];
const tickets=subjects.map((subject,i)=>({id:`DEMO-${String(i+1).padStart(3,'0')}`,at:new Date(Date.UTC(2026,11,6-i%5,8,30-i)).toISOString(),updated:new Date().toISOString(),via:i%3?'form':'email',lang:'ko',cat:'제품',type:['제품 A','제품 B','통합 문의'][i%3],pipeline:['제품 A','제품 B','통합 문의'][i%3],company:`가상 고객사 ${String.fromCharCode(65+i)}`,name:`샘플 고객 ${i+1}`,email:`customer${i+1}@example.com`,phone:'',subject,body:i===0?'제품 A 도입과 교육 운영을 함께 검토하고 있습니다. 문의 항목을 일반 상담으로 선택했는데, 적절한 담당 부서로 연결 부탁드립니다.\n예상 사용 규모와 필요한 기능은 담당자 안내 후 전달하겠습니다.':'서비스 이용과 관련하여 '+subject+' 내용을 확인하고 싶습니다. 담당 부서에서 안내 부탁드립니다. 모든 내용은 포트폴리오용 가상 데이터입니다.',owner:users[i%10].email,cc:[],stage:stages[i%3],state:i%3===2?'완료':'진행 중',status:i%3===2?'완료':'진행 중',source:['이메일','문의 폼','챗봇'][i%3],sourceName:['이메일','문의 폼','챗봇'][i%3],labels:[],notes:2,transfers:[],log:[],result:'',reason:'',noteText:'담당 부서 확인',unassigned:false}));
const noteMap=Object.fromEntries(tickets.map(t=>[t.id,[{id:t.id+'-N1',by:users[1].email,at:'2026-12-06T08:45:00Z',text:'@김하늘 문의 선택 항목과 실제 요청이 달라 담당 부서 확인이 필요합니다.',tagged:[users[0].email],pinned:false},{id:t.id+'-N2',by:users[0].email,at:'2026-12-06T09:00:00Z',text:'제품 A 담당자가 상담을 이어가도록 배정했습니다. 추가 맥락은 이 티켓에 남겨 주세요.',tagged:[],pinned:false}]]));
const D={me:users[0],users,tickets,views:[{id:'all',name:'전체 문의',criteria:{}},{id:'a',name:'제품 A',criteria:{pipelines:['제품 A']}},{id:'b',name:'제품 B',criteria:{pipelines:['제품 B']}},{id:'other',name:'통합 문의',criteria:{pipelines:['통합 문의']}}],pipelines:['제품 A','제품 B','통합 문의'],types:['제품 A','제품 B','통합 문의'],typeGroups:[{label:'제품',types:['제품 A','제품 B']},{label:'통합 문의',types:['통합 문의']}],stages:[...stages,'대응 안 함'],states:['진행 중','완료'],sources:['이메일','문의 폼','챗봇'],sourceNames:{},roleNames:{'사이트 관리자':'사이트 관리자','세일즈':'세일즈'},labels:[],labelColors:{},categories:['제품','기타'],results:[],channels:{email:'이메일',form:'문의 폼'},rules:[],filtered:[],events:[],notifications:[],unread:0,canEditViews:false,pendingTransfers:0,teamsPreview:0,testMode:true,crmUrl:'#',intakeUrl:'#',sheetUrl:'#',replyDays:1,teams:false};
function detail(id){const t=tickets.find(x=>x.id===id);if(!t)throw Error('문의를 찾을 수 없습니다');return {...copy(t),notes:copy(noteMap[id]),log:copy(t.log)};}
function dispatch(name,args){
 if(name==='bootstrap')return copy({...D,tickets:tickets.map(t=>({...t,notes:noteMap[t.id].length}))});
 if(name==='getTicket')return detail(args[0]);
 if(name==='updateTicket'){
   const [id,p]=args,t=tickets.find(x=>x.id===id); const fields={owner:'담당자',stage:'단계',pipeline:'담당 부서',title:'제목',labels:'라벨'};
   Object.keys(fields).forEach(k=>{if(k in p){const dest=k==='title'?'subject':k;t.log.push({at:new Date().toISOString(),by:users[0].email,field:fields[k],from:String(t[dest]||''),to:String(p[k])});t[dest]=p[k];}});
   t.state=['완료','대응 안 함'].includes(t.stage)?'완료':'진행 중';t.updated=new Date().toISOString();return detail(id);
 }
 if(name==='addNote'){const [id,text,tagged]=args;noteMap[id].push({id:'N'+Date.now(),at:new Date().toISOString(),by:users[0].email,text,tagged:tagged||[],pinned:false});return detail(id);}
 if(name==='bulkAssign'){args[0].forEach(id=>dispatch('updateTicket',[id,{owner:args[1]}]));return dispatch('bootstrap',[]);}
 if(name==='readNotifications'||name==='listNotifications')return {items:[],unread:0};
 if(name==='listLabels')return [];
 if(name==='listTransfers')return {items:[]};
 if(name==='listFiltered')return [];
 throw Error('이 검토본은 문의 조회·검색·담당자/상태 변경·노트 작성만 체험할 수 있습니다. 실제 외부 연동은 실행하지 않습니다.');
}
const demoBridge={withSuccessHandler(ok){let fail=()=>{};const bridge=new Proxy({}, {get(_,name){if(name==='withFailureHandler')return f=>{fail=f;return bridge};return (...args)=>Promise.resolve().then(()=>dispatch(name,args)).then(ok).catch(fail);}});return bridge;}};
document.addEventListener('click',e=>{const a=e.target.closest('a');if(a){e.preventDefault();}},true);
