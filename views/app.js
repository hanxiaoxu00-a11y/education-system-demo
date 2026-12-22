'use strict';
const $ = id => document.getElementById(id);
const node = (tag, text, cls) => { const el = document.createElement(tag); if(text !== undefined) el.textContent = text; if(cls) el.className = cls; return el; };
// 局域网 HTTP 可能没有 randomUUID，使用随机字节生成同格式的 UUID v4。
function newId() {
  if (typeof crypto.randomUUID === 'function') return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, n => n.toString(16).padStart(2, '0')).join('');
  return [hex.slice(0,8), hex.slice(8,12), hex.slice(12,16), hex.slice(16,20), hex.slice(20)].join('-');
}
let user = null, token = '', role = 'STUDENT', chatBusy = false, session = newId(), dialogue = null, panelGeneration = 0;
let toastTimer;
function toast(message) { $('toast').textContent = message; $('toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').hidden = true, 4500); }
async function api(path, body, method = 'POST', authenticated = true) {
  const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 90000);
  try {
    const response = await fetch(path, {method, signal:controller.signal, headers:{...(body !== undefined ? {'Content-Type':'application/json'} : {}), ...(authenticated && token ? {Authorization:'Bearer '+token} : {})}, ...(body !== undefined ? {body:JSON.stringify(body)} : {})});
    const data = await response.json().catch(() => ({}));
    if (response.status === 401 && authenticated) { logout(); throw Error('登录已过期，请重新登录。'); }
    if (!response.ok) throw Error(typeof data.detail === 'string' ? data.detail : response.status === 422 ? '填写内容不符合要求，请检查后重试。' : '服务暂时不可用，请稍后重试。');
    if (data.data === null && /失败|错误/.test(data.message || '')) throw Error(data.message);
    return data;
  } catch(e) { if(e.name === 'AbortError') throw Error('请求超时，业务可能仍在处理。请先查询进度，避免重复提交。'); if(e instanceof TypeError) throw Error('连接失败，请确认平台服务已启动。'); throw e; }
  finally { clearTimeout(timer); }
}
// 只在当前标签页保留未提交投诉的会话编号，正文由服务端按用户校验后返回。
function complaintKey() { return 'complaint-draft:' + user.id; }
function complaintSession() { return sessionStorage.getItem(complaintKey()) || newId(); }
function logout() { if (user) sessionStorage.removeItem(complaintKey()); user = null; token = ''; sessionStorage.removeItem('zhiyuan-auth'); session = newId(); dialogue = null; panelGeneration++; $('messages').replaceChildren(); $('messages').hidden = true; $('moduleBody').replaceChildren(); $('moduleResult').replaceChildren(); $('modulePanel').hidden = true; $('chatInput').value = ''; updateAccount(); navigate('home'); }
function updateAccount() { $('accountButton').textContent = user ? (user.real_name || user.username || '我的空间') : '登录'; $('logoutButton').hidden = !user; }
function setRole(value) { role = value; $('loginTitle').textContent = role === 'STUDENT' ? '欢迎回到学生空间' : '欢迎回到老师工作台'; document.querySelectorAll('[data-role]').forEach(b => b.classList.toggle('selected', b.dataset.role === role)); $('loginError').textContent = ''; }
function login(value = 'STUDENT') { setRole(value); if(!$('loginDialog').open) $('loginDialog').showModal(); }
function enter(value) { if(value === 'guest') { navigate('desk', true); return; } if(!user || user.user_type !== value) return login(value); navigate('desk'); }
function navigate(page, guest = false) { if(page === 'desk' && !user && !guest) return login(); $('home').hidden = page !== 'home'; $('desk').hidden = page !== 'desk'; document.querySelectorAll('[data-nav]').forEach(b => b.classList.toggle('active', b.dataset.nav === page)); if(page === 'desk') renderDesk(guest); }
const modules = {
  guest:[['guide','◎','申请指南','从选校到行前，了解申请的每一步。'],['consult','✦','留学咨询','在首页统一入口发起留学问题。']],
  STUDENT:[['academic','▱','学业考务','查看成绩与学业节点。'],['progress','◷','进度追踪','查询事务办理与申请进展。'],['leave','↗','请假与证明','通过表单提交行政服务申请。'],['complaint','☷','意见与建议','先沟通整理，再确认提交。'],['care','♡','心理关怀','了解隐私说明，自主选择是否开启。']],
  EMPLOYEE:[['pending','☷','待审批事项','查看分配给你的学生行政申请。'],['approve','✓','申请审批','按申请编号处理审批并填写意见。'],['ticket','▣','工单处理','更新工单进度与处理结果。'],['daily','▤','我的日报','记录今日进展，查看历史日报。'],['crm','◎','客户跟进','查看和筛选意向客户。'],['courses','▱','课程与项目','查看平台课程与项目资料。'],['events','◷','活动与讲座','查看活动安排与讲座信息。'],['reports','▥','报告中心','查询历史经营、日报与投诉报告。'],['assistant','✦','老师智能助手','统一对话入口，协助处理工作事务。']]
};
function renderDesk(guest) { const type = guest ? 'guest' : user.user_type; $('deskTitle').textContent = type === 'guest' ? '从这里，认识留学。' : type === 'STUDENT' ? '你的学生空间' : '你的老师工作台'; $('deskDescription').textContent = type === 'guest' ? '先了解方向，再迈出第一步。' : '选择一项服务，开始办理今天的事务。'; $('roleBadge').textContent = type === 'guest' ? '无需登录' : (user.real_name || user.username || '') + ' · ' + (type === 'STUDENT' ? '学生' : '老师'); $('modulePanel').hidden = true; panelGeneration++; $('moduleGrid').replaceChildren(); for(const [id, icon, title, description] of modules[type] || []) { const b = node('button', undefined, 'module-card'); b.append(node('i', icon),node('h3',title),node('p',description)); b.onclick = () => openModule(id,title); $('moduleGrid').append(b); } }
const names = {id:'编号',student_id:'学生编号',employee_id:'员工编号',real_name:'姓名',username:'账号',content:'内容',message:'提示',reply:'回复',report_date:'日期',create_time:'创建时间',status:'状态',reason:'事由',start_time:'开始时间',end_time:'结束时间',service_type:'申请类型',service_id:'申请编号',ticket_id:'工单编号',comment:'审批意见',customer_name:'客户姓名',contact_info:'联系方式',background_info:'背景资料',follow_up_history:'跟进记录',source_channel:'来源渠道',project_name:'项目名称',category:'类别',description:'介绍',target_audience:'适合人群',tuition_range:'学费区间',event_name:'活动名称',event_type:'活动类型',location:'地点',max_participants:'人数上限',current_participants:'报名人数',count:'数量',total:'总计',score:'成绩',course_name:'课程',data:'详情'};
function renderData(value, target = $('moduleResult'), depth = 0) { if(value === null || value === undefined || (Array.isArray(value) && !value.length)) { target.append(node('p','暂无记录')); return; } if(typeof value !== 'object') { target.append(node('p',String(value))); return; } if(depth > 7) { target.append(node('p',JSON.stringify(value))); return; } if(Array.isArray(value)) { value.forEach(v => {const card = node('div',undefined,'data-record'); renderData(v,card,depth+1); target.append(card);}); return; } for(const [key,v] of Object.entries(value)) { if(/token|password/i.test(key)) continue; const row = node('div',undefined,'data-row'); row.append(node('span', names[key] || key)); const detail = node('div'); renderData(v,detail,depth+1); row.append(detail); target.append(row); } }
function field(name,label,type='text',required=true,options) { return {name,label,type,required,options}; }
function serviceForm(fields, label, run) { const form = node('form'), grid = node('div',undefined,'form-grid'); for(const f of fields) { const l = node('label',f.label), input = node(f.type === 'textarea' ? 'textarea' : f.options ? 'select' : 'input'); if(!f.options && f.type !== 'textarea') input.type = f.type; if(f.options) f.options.forEach(v=> {const option=node('option',v);option.value=v;input.append(option);}); input.name=f.name; input.required=f.required; if(f.type==='number') {input.min='1';input.step='1';} if(f.type==='textarea') l.className='wide'; l.append(input);grid.append(l); } const submit=node('button',label,'button primary'); form.append(grid,submit); form.onsubmit=async e=> {e.preventDefault(); const generation=panelGeneration; submit.disabled=true; $('moduleResult').replaceChildren(); try {const body=Object.fromEntries(new FormData(form)); fields.forEach(f=>{if(f.type==='number' && body[f.name]) body[f.name]=Number(body[f.name]); if(!f.required && !body[f.name]) delete body[f.name];}); const result=await run(body); if(generation===panelGeneration) renderData(result); } catch(error) {if(generation===panelGeneration) $('moduleResult').append(node('p',error.message,'error'));} finally {submit.disabled=false;} }; $('moduleBody').append(form); return form; }
async function query(path, body, method='POST') { const generation=panelGeneration; $('moduleResult').textContent='正在查询…'; try {const data=await api(path,body,method); if(generation!==panelGeneration)return; $('moduleResult').replaceChildren(); renderData(data.data ?? data); } catch(e){ if(generation===panelGeneration) $('moduleResult').replaceChildren(node('p',e.message,'error'));} }
function openModule(id,title) {
  if(chatBusy) return toast('当前请求仍在处理，请稍候。');
  panelGeneration++; $('moduleTitle').textContent=title; $('modulePanel').hidden=false; $('moduleBody').replaceChildren(); $('moduleResult').replaceChildren(); $('modulePanel').scrollIntoView({behavior:'smooth',block:'start'});
  const student=()=>({student_id:String(user.id)});
  if(id==='academic' || id==='progress') return query('/student_agent/'+(id==='academic'?'学业考务':'进度追踪'),student());
  if(id==='pending') return query('/student_agent/待审批列表',{approver_id:user.id});
  if(id==='leave') { $('moduleBody').append(node('p','提交后将进入审批流程，请确认申请内容与时间。','quiet')); return serviceForm([field('service_type','申请类型','text',true,['请假','证明开具']),field('start_time','开始时间','datetime-local',false),field('end_time','结束时间','datetime-local',false),field('reason','申请事由','textarea')],'确认提交申请', b=>{if(b.start_time && b.end_time && b.end_time<=b.start_time)throw Error('结束时间必须晚于开始时间。');return api('/student_agent/请假',{...student(),...b});}); }
  if(id==='approve') return serviceForm([field('service_id','申请编号','number'),field('action','审批结果','text',true,['已通过','已驳回']),field('comment','审批意见','textarea',false)],'确认提交审批',b=>api('/student_agent/审批',{...b,approver_id:user.id}));
  if(id==='ticket') return serviceForm([field('ticket_id','工单编号','number'),field('status','处理状态','text',true,['待处理','处理中','已解决']),field('solution','解决方案','textarea',false),field('note','处理备注','text',false)],'保存处理结果',b=>{if(b.status==='已解决'&&!b.solution)throw Error('请填写解决方案。');return api('/student_agent/工单处理',{...b,operator:user.real_name||user.username});});
  if(id==='reports') return serviceForm([field('report_type','报告类型','text',true,['全域经营','日报汇总_日','日报汇总_周','投诉周报','心理周报']),field('report_id','报告编号（可选）','number',false)],'查询历史报告',b=>api('/report/查询',b));
  if(id==='daily') { const history=node('button','查看我的历史日报','button'); history.onclick=()=>query('/employee_daily_report/?employee_id='+encodeURIComponent(user.id),undefined,'GET'); $('moduleBody').append(history); return serviceForm([field('report_date','日报日期','date'),field('content','今日进展','textarea')],'提交日报',b=>api('/employee_daily_report/',b)); }
  if(id==='crm') { serviceForm([field('customer_name','客户姓名关键词','text',false)],'查询客户',b=>api('/crm_lead/?'+new URLSearchParams(b),undefined,'GET')); return query('/crm_lead/',undefined,'GET'); }
  if(id==='courses'||id==='events') return query('/customer_service/'+(id==='courses'?'课程与项目':'活动与讲座')+'/列表',undefined,'GET');
  if(id==='guide') {const steps=[['01 · 确定目标','结合专业兴趣、语言基础与预算，明确目的地和申请方向。'],['02 · 规划申请','核对院校官方要求，准备成绩单、语言证明及申请材料。'],['03 · 跟进录取','按院校要求提交申请、关注通知并补充材料。'],['04 · 准备出发','确认录取后办理签证、住宿及行前准备。具体要求以官方信息为准。']]; for(const [t,p]of steps){const card=node('article',undefined,'data-record');card.append(node('h3',t),node('p',p));$('moduleBody').append(card);} return; }
  if(id==='care'||id==='complaint') { navigate('home'); $('agentSelect').value='student'; dialogue={topic:id==='care'?'心理关怀':'投诉或建议',sid:id==='care'?newId():complaintSession(),state:'new'}; return studentTurn('history'); }
  navigate('home'); $('agentSelect').value=id==='consult'?'guest':'employee'; $('chatInput').focus();
}
// 使用原生折叠控件，模型未返回用量时不把未知消耗显示为零。
function employeeReply(data) {
  const reply = bubble(data.reply);
  const usage = data.usage || {}, calls = data.call_details || [];
  const panel = node('details', undefined, 'usage-panel');
  const fmt = n => n == null ? '未知' : n.toLocaleString('zh-CN');
  const incomplete = usage.reported < usage.calls;
  const total = incomplete && !usage.reported ? '未知' : fmt(usage.total_tokens);
  const title = node('summary');
  title.append(node('strong', total + ' Token' + (incomplete && usage.reported ? '（已知）' : '')),
               node('span', (usage.calls ?? 0) + ' 次调用'),
               node('span', '明细', 'usage-toggle'));
  panel.append(title);
  const known = usage.calls && !usage.reported ? null : usage;
  const prefix = incomplete && known ? '已知' : '';
  panel.append(node('div', prefix + '输入 ' + fmt(known?.prompt_tokens) + ' · ' + prefix + '输出 ' + fmt(known?.completion_tokens), 'usage-meta'));
  const meta = ['第 ' + (data.turn || '—') + ' 轮', (data.request_ms ?? data.elapsed_ms) + ' ms',
    '短期 ' + data.memory_turns + ' 轮', '已归档 ' + data.summarized_turns + ' 轮',
    data.memory_saved ? '记忆已保存' : '记忆未写入'];
  panel.append(node('div', meta.join(' · '), 'usage-meta'));
  const states = {ok:'成功', failed:'失败', timeout:'超时', invalid_json:'JSON 解析失败', invalid_result:'结果校验失败'};
  for (const c of calls) {
    const row = node('div', undefined, 'usage-row');
    const head = node('div', undefined, 'usage-head');
    head.append(node('b', c.seq + '. ' + c.purpose),
                node('span', states[c.status] || '未知', c.status === 'ok' ? 'usage-ok' : 'usage-error'),
                node('strong', fmt(c.total_tokens) + ' Token'));
    row.append(head, node('div', '输入 ' + fmt(c.prompt_tokens) + ' · 输出 ' + fmt(c.completion_tokens)
      + ' · ' + c.elapsed_ms + ' ms · ' + c.model, 'usage-meta'));
    panel.append(row);
  }
  if (!calls.length) panel.append(node('div', usage.calls ? '历史请求未记录明细' : '本轮未调用模型'));
  if (incomplete) panel.append(node('div', '部分调用未返回用量，合计仅含已知消耗。', 'usage-error'));
  if (data.trace_id && data.audit_saved == null) panel.append(node('div', '历史请求回放，未重复调用模型。', 'usage-meta'));
  if (data.audit_saved === false) panel.append(node('div', '审计写入失败，本轮消耗可能未入库。', 'usage-error'));
  if (data.trace_id) panel.append(node('div', '审计编号 ' + data.trace_id, 'usage-meta'));
  reply.append(panel);
  panel.addEventListener('toggle', () => {
    if (panel.open) panel.scrollIntoView({block: 'nearest'});
  });
  $('messages').scrollTop = $('messages').scrollHeight;
}

function bubble(text,mine=false) { $('messages').hidden=false;const b=node('div',text,'bubble'+(mine?' mine':''));$('messages').append(b);$('messages').scrollTop=$('messages').scrollHeight;return b; }
function actionButton(parent,title,action) { const b=node('button',title);b.onclick=action;parent.append(b); }
async function studentTurn(action,content='',requestId=newId()) { if(chatBusy||!dialogue)return; const current=dialogue; chatBusy=true; $('chatForm').querySelector('button').disabled=true; document.querySelectorAll('.chat-actions button').forEach(b=>b.disabled=true); try {const response=await api('/student_agent/'+current.topic,{session_id:current.sid,request_id:requestId,action,content}); if(dialogue!==current)return;const data=response.data; current.state=data.state;
  if (current.topic === '投诉或建议' && user) {
    if (['collect', 'preview'].includes(data.state)) sessionStorage.setItem(complaintKey(), current.sid);
    else if (sessionStorage.getItem(complaintKey()) === current.sid) sessionStorage.removeItem(complaintKey());
  }
   if(action==='history'){for(const m of data.messages||[]){if(m.user)bubble(m.user,true);if(m.reply)bubble(m.reply);}if(data.state==='new'){if(current.topic==='心理关怀'){ chatBusy=false;return await studentTurn('notice'); }bubble('请描述遇到的问题。确认提交前仅保存为草稿。');}} else if(data.reply)bubble(data.reply); const box=node('div',undefined,'chat-actions'); const call=(a)=>studentTurn(a); if(data.state==='notice')actionButton(box,'已阅读并同意',()=>call('consent'));if(data.state==='active')actionButton(box,'撤回同意',()=>call('withdraw'));if(data.state==='preview')actionButton(box,'确认提交',()=>call('confirm'));if(['collect','preview'].includes(data.state))actionButton(box,'取消投诉',()=>call('cancel'));if(data.state==='submitted')actionButton(box,'查询进度',()=>call('status'));actionButton(box,'结束专项会话',()=>{dialogue=null;box.remove();toast('已返回统一对话入口');});$('messages').append(box); }catch(e){const b=bubble(e.message);const actions=node('div',undefined,'chat-actions');actionButton(actions,'重试',()=>studentTurn(action,content,requestId));b.append(actions);}finally{chatBusy=false;$('chatForm').querySelector('button').disabled=false;$('messages').scrollTop=$('messages').scrollHeight;} }
async function sendMessage(e) { e.preventDefault(); if(chatBusy)return; const input=$('chatInput'), message=input.value.trim();if(!message)return;input.value='';bubble(message,true);const selected=$('agentSelect').value;
  if(dialogue && selected==='student'){ if(dialogue.topic==='心理关怀'&&dialogue.state!=='active')return bubble('请先完成隐私告知并同意开启关怀服务。');return studentTurn('message',message); }
  const target=selected==='auto'?(user?.user_type==='EMPLOYEE'?'employee':user?.user_type==='STUDENT'?'student':'guest'):selected;
  if(target==='guest')return bubble('留学咨询 Agent 尚未接入当前服务。你可以进入「游客咨询 → 申请指南」了解基本流程；个性化咨询需要管理员配置公开咨询接口。');
  if(!user || (target==='employee'&&user.user_type!=='EMPLOYEE') || (target==='student'&&user.user_type!=='STUDENT')){bubble('请先使用对应身份登录，再继续使用该服务。');input.value=message;return login(target==='employee'?'EMPLOYEE':'STUDENT');}
  if(target==='student'){const studentSession=session;if(/成绩|学业|考务/.test(message)||/进度|申请/.test(message)){chatBusy=true;try{const response=await api('/student_agent/'+(/成绩|学业|考务/.test(message)?'学业考务':'进度追踪'),{student_id:String(user.id),content:message});if(session!==studentSession)return;const b=bubble('查询结果');renderData(response.data,b);}catch(error){bubble(error.message);}finally{chatBusy=false;}return;}if(/投诉|建议|心理|情绪|关怀/.test(message)){dialogue={topic:/投诉|建议/.test(message)?'投诉或建议':'心理关怀',sid:/投诉|建议/.test(message)?complaintSession():newId(),state:'new'};$('agentSelect').value='student';input.value=message;return studentTurn('history');}return bubble('当前学生服务支持学业考务、进度追踪、请假与证明、意见建议及心理关怀。请在学生空间选择模块办理；你也可以直接问我「查询成绩」或「查询进度」。');}
  const activeSession=session; chatBusy=true;const submit=$('chatForm').querySelector('button');submit.disabled=true;try{const response=await api('/employee_agent/chat',{session_id:activeSession,message});if(session!==activeSession)return;employeeReply(response.data);if(response.data.need_confirmation)bubble('请核对以上业务内容，确认无误后再回复确认。');}catch(error){if(session===activeSession){bubble(error.message);input.value=message;}}finally{chatBusy=false;submit.disabled=false;}
}
$('chatForm').onsubmit=sendMessage;
$('chatInput').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('chatForm').requestSubmit();}};
$('agentSelect').onchange=()=>{dialogue=null;document.querySelectorAll('.chat-actions').forEach(b=>b.remove());};
document.querySelectorAll('[data-prompt]').forEach(b=>b.onclick=()=>{$('chatInput').value=b.dataset.prompt;$('chatInput').focus();});
document.querySelectorAll('[data-entry]').forEach(b=>b.onclick=()=>enter(b.dataset.entry));
document.querySelectorAll('[data-nav]').forEach(b=>b.onclick=()=>navigate(b.dataset.nav));
document.querySelectorAll('[data-role]').forEach(b=>b.onclick=()=>setRole(b.dataset.role));
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$(b.dataset.close).close());
$('closePanel').onclick=()=>{panelGeneration++;$('modulePanel').hidden=true;};
$('settingsButton').onclick=()=>$('settingsDialog').showModal();
$('logoutButton').onclick=()=>{logout();$('settingsDialog').close();toast('已退出登录');};
$('accountButton').onclick=()=>user?navigate('desk'):login();
$('loginDialog').addEventListener('close',()=>$('loginForm').elements.password.value='');
$('loginForm').onsubmit=async e=>{e.preventDefault();if(chatBusy){$('loginError').textContent='当前请求仍在处理，请稍候。';return;}const button=e.submitter;button.disabled=true;$('loginError').textContent='';const requestedRole=role;try{const data=await api('/sys/user/login',Object.fromEntries(new FormData(e.target)),'POST',false);if(data.data.user_type!==requestedRole)throw Error('该账号身份与所选入口不一致，请切换身份后登录。');user=data.data;token=data.access_token;session=newId();dialogue=null;$('messages').replaceChildren();$('messages').hidden=true;sessionStorage.setItem('zhiyuan-auth',JSON.stringify({id:user.id,token}));updateAccount();$('loginDialog').close();navigate('desk');}catch(error){$('loginError').textContent=error.message;}finally{button.disabled=false;}};
for(const [id,cls]of [['reduceMotion','reduced-motion'],['largeText','large-text']]){const input=$(id);input.checked=localStorage.getItem('zhiyuan-'+id)==='true';document.body.classList.toggle(cls,input.checked);input.onchange=()=>{document.body.classList.toggle(cls,input.checked);localStorage.setItem('zhiyuan-'+id,input.checked);};}
window.addEventListener('hashchange',()=>{if(location.hash==='#teacher')enter('EMPLOYEE');else navigate('home');});
(async()=>{try{const saved=JSON.parse(sessionStorage.getItem('zhiyuan-auth')||'null');if(saved?.token&&saved.id){token=saved.token;const response=await api('/sys/user/info?user_id='+encodeURIComponent(saved.id),undefined,'GET');user=response.data;updateAccount();}}catch{logout();}if(location.hash==='#teacher')enter('EMPLOYEE');})();


