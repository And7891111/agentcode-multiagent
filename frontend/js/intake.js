(function(global){
  'use strict';
  const TEMPLATES=[
    {id:'TPL-SE-WORKFLOW',version:'3.0',name:'标准软件工程',extra:[]},
    {id:'TPL-CHAT-WORKFLOW',version:'3.0',name:'即时通讯 / 对话应用',extra:[['CHAT-CHECK','会话状态与消息一致性检查','tester','会话状态检查报告']]},
    {id:'TPL-CONTENT-COMMUNITY-WORKFLOW',version:'3.0',name:'内容社区 / 分享平台',extra:[['CONTENT-CHECK','内容流程与发布验收','tester','内容发布验证报告']]},
    {id:'TPL-CAMPUS-REGISTRATION',version:'3.0',name:'校园报名 / 容量验收',extra:[]}
  ];
  const trim=v=>String(v??'').trim(),copy=v=>JSON.parse(JSON.stringify(v)),MAX_FEATURES=30;
  const initial=()=>({name:'',goal:'',users:'',constraints:'',template:TEMPLATES[0].id,features:[{name:'',acceptance:''}]});
  const examples={
    registration:{name:'校园活动报名',goal:'实现社团活动报名并保证报名人数不超过名额。',users:'学生、活动组织者',constraints:'以两人名额和三位虚拟学生验证报名边界。',template:'TPL-CAMPUS-REGISTRATION',features:[
      {name:'报名容量与防重复',acceptance:'剩余名额允许报名；重复报名不占名额；满员后拒绝并保持人数不变。'}
    ]},
    chat:{name:'校园即时通讯原型',goal:'开发一个面向校园社团成员的轻量即时通讯应用，支持消息交流和会话管理。',users:'学生、社团负责人',constraints:'先实现本地演示版；使用虚拟测试数据；不实现真实支付或第三方账号登录。',template:TEMPLATES[1].id,features:[{name:'会话列表与消息发送',acceptance:'选择会话后可以发送文本消息；发送成功后列表显示最新消息。'},{name:'历史消息查询',acceptance:'刷新页面后仍能查看已保存的本地消息；按关键词查询返回匹配结果。'},{name:'未读消息状态',acceptance:'收到新的示例消息时未读数增加；打开会话后清零。'}]},
    community:{name:'校园学习笔记分享原型',goal:'开发一套校园学习经验分享平台，学生可以发布学习笔记、浏览内容并收藏。',users:'大学生、内容管理员',constraints:'只使用测试数据；UI 为原创设计；先完成可运行的最小版本。',template:TEMPLATES[2].id,features:[{name:'笔记发布与编辑',acceptance:'填写标题正文后可以发布；作者能修改自己的示例笔记。'},{name:'笔记列表与分类筛选',acceptance:'首页按最新发布时间展示笔记；切换分类仅显示对应笔记。'},{name:'收藏与取消收藏',acceptance:'点击收藏后出现在个人收藏列表；取消后立即移除。'}]},
    labBooking:{name:'实验室设备预约与借用平台',goal:'开发一个面向学生的实验室设备预约与借用平台，支持按日期查看设备空闲情况、提交预约申请并由管理员审核，借用后记录归还状态。',users:'在校学生、实验室管理员',constraints:'使用虚拟测试数据；不接入真实校园账号或支付；以少量设备与日期验证预约冲突、审核与归还边界。',template:TEMPLATES[0].id,features:[{name:'设备列表与空闲查询',acceptance:'按设备名称或类别筛选可得设备；选择日期后显示该日可预约时段，已被占用时段不可再选。'},{name:'预约提交与冲突校验',acceptance:'同一设备同一天同一时段只能提交一次预约；时段冲突时拒绝提交并说明冲突原因，不产生重复记录。'},{name:'管理员审核预约',acceptance:'待审核预约可批准或驳回；批准后设备在该时段变为占用，驳回后恢复可预约且保留审核记录。'},{name:'借用归还与逾期标记',acceptance:'借用中的设备可登记归还；超过约定归还日期的记录自动标记为逾期并在列表中突出显示。'}]},
    campusTreasure:{"name":"校园寻宝打卡挑战赛","goal":"开发一套完整可运行的校园寻宝打卡挑战赛前后端原型，支持队伍报名、路线选择、顺序打卡、提示扣分、进度与记录查看、排行榜及管理后台。","users":"学生参赛队伍、活动主办方管理员","constraints":"后端使用 Python 标准库实现并提供完整 HTTP API；前端使用单个 HTML 文件实现，包含 CSS 和 JavaScript，不引入外部 CSS/JS/字体框架；前后端必须通过 fetch() 真实交互，不得使用静态假按钮；数据可保存在内存或 JSON 文件中；不需要登录、支付、真实地图、扫码识别；所有界面、按钮、提示文字使用中文；图片使用固定白名单 HTTPS 图片 URL，加载失败时必须有 onerror 回退到内置卡通占位图；后端必须提供 /api/config 接口，返回应用名称、模式、路线数、队伍数、打卡点数；后端启动时写出 runtime.json，包含实际端口和访问地址；所有 GET 接口未传参数时也必须返回可展示数据；所有 POST 接口字段缺失时返回 400 和中文错误信息；页面风格为清新校园风，浅蓝白底、青绿主色、橙色强调，卡片圆角、柔和阴影、渐变按钮、进度时间线、地图式路线节点、响应式布局；不实现登录注册、支付、真实地图、扫码识别、复杂权限系统，不引入外部前端框架。","template":"TPL-SE-WORKFLOW","features":[{"name":"入口页","acceptance":"首页显示活动名称“校园寻宝打卡挑战赛”、活动简介、活动时间、参赛队伍数；展示新手线、进阶线、隐藏线三张路线卡片及排行榜前三名；点击“报名参赛”可进入报名区域或报名视图；页面具备空状态、加载状态和错误提示。"},{"name":"队伍报名","acceptance":"报名表单包含队名、队员名单、联系电话字段；队名为空时阻止提交并提示；队名重复时提示“队名已存在”；报名成功后生成队伍 ID，状态为 REGISTERED，并提示“报名成功，请选择路线”。"},{"name":"路线选择","acceptance":"页面展示至少三条路线，每条显示名称、难度、站点数、预计用时、基础分；队伍只能选择一条路线；选择后队伍状态变为 READY；点击“开始挑战”后队伍状态变为 IN_PROGRESS，并解锁第 1 个打卡点。"},{"name":"当前任务与打卡码","acceptance":"当前任务页显示第几站、打卡点名称、线索、地点提示；打卡码输入框不能为空，提交时自动去除前后空格且不区分大小写；打卡码正确时当前打卡点变为 PASSED、下一条变为 AVAILABLE，并提示“打卡成功，已解锁下一个任务点”；打卡码错误时不解锁下一点、错误次数加 1，并提示“打卡码不正确，请重新查看线索”；每个打卡点最多允许 3 次错误尝试，超过后提示“尝试次数过多，可使用提示或联系工作人员”；未解锁打卡点不能提交打卡；全部打卡点完成后队伍状态自动变为 FINISHED。"},{"name":"提示扣分","acceptance":"当前任务页提供“查看提示”按钮；点击后显示更明确的地点提示；每个打卡点只能记录一次提示扣分；使用提示后队伍 hints_used 加 1，最终得分扣除对应 hint_penalty，打卡记录中标记“是否使用提示”。"},{"name":"队伍进度","acceptance":"进度页显示队伍名、路线名、状态、得分、错误次数、提示次数；时间线用“✅”表示已完成、“🔓”表示当前任务、“🔒”表示未解锁；显示当前完成站点数，例如 3 / 6；队伍完成后显示完成时间和最终得分。"},{"name":"打卡记录","acceptance":"记录列表展示时间、打卡点、输入码、结果、是否使用提示；支持只看成功记录、只看失败记录、按打卡点筛选；无记录时显示中文空状态。"},{"name":"排行榜","acceptance":"排行榜显示排名、队伍名、路线、得分、完成时间、错误次数、提示次数；按得分高优先、完成时间早优先、错误次数少优先、提示次数少优先排序；前三名使用醒目样式；未完成队伍也显示但排在已完成队伍之后；支持按路线筛选。"},{"name":"管理后台","acceptance":"管理后台可查看活动列表、所有路线、所有打卡点、所有队伍和全部打卡日志；可重置指定队伍进度；管理端可看到每个打卡点的打卡码，普通参赛页不能看到。"},{"name":"数据统计","acceptance":"统计页显示报名队伍数、进行中队伍数、已完成队伍数、完成率、平均用时、错误打卡次数、提示使用次数；使用卡片、进度条或简单柱状图展示，界面清晰美观。"},{"name":"数据模型与接口契约","acceptance":"后端必须包含 events、routes、checkpoints、teams、checkins 五类数据；\n必须提供 /api/config、/api/events、/api/events/:id/routes、/api/routes/:id/checkpoints、/api/teams、/api/teams/:id/start、/api/teams/:id/progress、/api/checkins、/api/leaderboard、/api/stats 接口。"},{"name":"界面视觉与交互","acceptance":"前端必须使用入口页 + 应用内页双层结构；\n应用内页使用左侧导航，右侧内容区；\n路线卡片展示难度、站点数、预计用时和基础分；\n当前任务页展示线索、地点提示、打卡码输入框、提示按钮和进度时间线；\n排行榜前三名使用醒目样式；\n所有列表有空状态，所有接口失败有中文错误提示；\n页面在窄屏下可用。"},{"name":"两种进入路线，管理员模式和学生模式","acceptance":"管理员模式可以设置各个地点的密码"}]},
  };
  function validateBrief(raw){
    const errors=[];if(!trim(raw.name))errors.push('请填写项目名称');if(!trim(raw.goal))errors.push('请填写项目目标 / 自然语言需求');
    if(!TEMPLATES.some(t=>t.id===raw.template))errors.push('请选择有效的流程模板');
    const rows=Array.isArray(raw.features)?raw.features:[];
    if(!rows.length||rows.length>MAX_FEATURES)errors.push('须有 1–'+MAX_FEATURES+' 条功能需求');
    const seen=new Set();rows.forEach((r,i)=>{if(!trim(r.name))errors.push('第 '+(i+1)+' 条功能缺少名称');if(!trim(r.acceptance))errors.push('第 '+(i+1)+' 条功能缺少可验收条件');const n=trim(r.name).toLowerCase();if(n&&seen.has(n))errors.push('第 '+(i+1)+' 条功能重复');seen.add(n);});
    return {valid:!errors.length,issues:errors};
  }
  function buildBrief(raw,createdAt=new Date().toISOString()){
    const check=validateBrief(raw);if(!check.valid)throw Error(check.issues.join('；'));
    const template=TEMPLATES.find(t=>t.id===raw.template);
    const reqs=raw.features.map((r,i)=>({requirement_id:'REQ-'+String(i+1).padStart(3,'0'),title:trim(r.name),acceptance_id:'AC-'+String(i+1).padStart(3,'0'),acceptance_criteria:trim(r.acceptance)}));
    const text=[trim(raw.name),trim(raw.goal),trim(raw.users),trim(raw.constraints),template.id,...reqs.map(r=>r.title+'|'+r.acceptance_criteria)].join('\n');
    let h=2166136261;for(let i=0;i<text.length;i++){h^=text.charCodeAt(i);h=Math.imul(h,16777619)>>>0;}
    return {brief_id:'BRIEF-'+h.toString(36).toUpperCase(),status:'DRAFT',created_at:createdAt,project_name:trim(raw.name),goal:trim(raw.goal),target_users:trim(raw.users),constraints:trim(raw.constraints),template_id:template.id,template_version:template.version,requirements:reqs,source:'user-structured-input'};
  }
  function buildPlan(brief){
    const template=TEMPLATES.find(t=>t.id===brief.template_id);if(!template)throw Error('未知工作流模板');
    const tasks=[],all=brief.requirements.map(r=>r.requirement_id);
    function add(id,title,role,deps,deliverable,refs,criteria,description){
      const index=tasks.length,row=Math.floor(index/3),col=index%3;
      tasks.push({task_id:id,title,role,dependencies:deps,priority:10,deliverable,requirement_ids:refs,acceptance_criteria:criteria,description,status:'PLANNED',model_profile:'default',x:35+(row%2?2-col:col)*223,y:48+row*174});
    }
    add('REQ-BASE','需求基线整理','requirement',[],'需求规格草案',all,'需求 ID、验收条件、范围完整',brief.goal);
    add('REVIEW-REQ','人工确认需求基线','reviewer',['REQ-BASE'],'批准或退回的记录',all,'由用户确认需求与验收编号','未确认不得进入正式执行。');
    add('ARC-01','架构与 Design Spec','architect',['REVIEW-REQ'],'设计规格',all,'设计覆盖全部需求并记录接口及约束',brief.constraints);
    add('PM-01','WBS / DAG 规划','decomposer',['ARC-01'],'WBS、DAG 与任务依赖',all,'每项需求关联开发和测试任务','根据已确认规格生成计划。');
    add('QA-PRE','执行前质量门禁','quality-gate',['PM-01'],'预检报告',all,'依赖无环；需求可追踪；测试和交付标准完整','P3 检查规划证据；通过后才进入执行。');
    brief.requirements.forEach((r,i)=>{
      const suffix=String(i+1).padStart(3,'0'), refs=[r.requirement_id];
      add('DEV-'+suffix,'开发 · '+r.title,'developer',['QA-PRE'],'源代码 / 实现产物',refs,r.acceptance_criteria,'实现：'+r.title);
      add('TEST-'+suffix,'验证 · '+r.title,'tester',['DEV-'+suffix],'测试报告与验收证据',refs,r.acceptance_id+'：'+r.acceptance_criteria,'记录通过/失败及可复现证据。');
      if(brief.template_id==='TPL-CAMPUS-REGISTRATION'&&i===0){
        tasks[tasks.length-1].test_suite='campus-registration';
      }
    });
    const tests=brief.requirements.map((_,i)=>'TEST-'+String(i+1).padStart(3,'0'));
    const extra=[];
    template.extra.forEach(([id,title,role,artifact])=>{add(id,title,role,tests,artifact,all,'记录专项验证的真实结果','模板专属检查');extra.push(id);});
    add('QA-FINAL','产物质量验收','quality-gate',tests.concat(extra),'门禁结论与追溯矩阵',all,'全部功能验收证据齐全；失败项记录返工建议','由 P3 评审测试报告。');
    add('RELEASE','人工验收与交付','reviewer',['QA-FINAL'],'交付清单及审批记录',all,'用户确认验收结果和交付项','人工审批，未通过不得交付。');
    add('OBS-01','观测数据与复盘','observer',['RELEASE'],'执行记录、失败原因与改进建议',all,'可定位到节点、尝试编号和证据引用','汇总各阶段真实记录。');
    return {graph_id:brief.brief_id+'-GRAPH',version:'1.0',name:brief.project_name,source:'结构化输入 · 规则规划草案',brief_id:brief.brief_id,template_id:brief.template_id,template_version:brief.template_version,tasks};
  }
  function validateTrace(brief,graph){
    const issues=[], tasks=Array.isArray(graph.tasks)?graph.tasks:[];
    const byId=new Map(tasks.map(t=>[t.task_id,t]));
    function ancestors(t){const seen=new Set(),pending=[...(t.dependencies||[])];while(pending.length){const id=pending.pop();if(seen.has(id))continue;seen.add(id);const item=byId.get(id);if(item)pending.push(...(item.dependencies||[]));}return seen;}
    for(const r of brief.requirements){
      const dev=tasks.filter(t=>t.role==='developer'&&Array.isArray(t.requirement_ids)&&t.requirement_ids.includes(r.requirement_id));
      const test=tasks.filter(t=>t.role==='tester'&&Array.isArray(t.requirement_ids)&&t.requirement_ids.includes(r.requirement_id)&&String(t.acceptance_criteria||'').includes(r.acceptance_id)&&dev.some(d=>ancestors(t).has(d.task_id)));
      if(!dev.length)issues.push(r.requirement_id+' 缺少开发节点');
      if(!test.length)issues.push(r.requirement_id+' 缺少关联验收编号且依赖开发任务的测试节点');
    }
    if(!tasks.some(t=>t.role==='quality-gate'))issues.push('至少保留一道质量门禁');
    return {valid:!issues.length,issues};
  }
  function asText(brief){return [brief.project_name,'项目目标：'+brief.goal,'流程模板：'+brief.template_id+'@'+brief.template_version,'面向用户：'+(brief.target_users||'待确认'),'约束：'+(brief.constraints||'待确认'),...brief.requirements.flatMap(r=>[r.requirement_id+' '+r.title,r.acceptance_id+' '+r.acceptance_criteria])].join('\n');}
  function structuredSpec(brief,graph){return {brief_id:brief.brief_id,baseline_status:'DRAFT',project_goal:brief.goal,target_users:brief.target_users,constraints:brief.constraints,template_id:brief.template_id,template_version:brief.template_version,requirements:copy(brief.requirements),planned_graph:copy(graph),source:'structured-user-input',stages:['需求基线','架构设计','WBS / DAG 规划','执行前质量门禁','开发与验证','产物验收','交付与复盘']};}
  const api={templates:TEMPLATES,maxFeatures:MAX_FEATURES,initial,examples,validateBrief,buildBrief,buildPlan,validateTrace,asText,structuredSpec};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  global.TaskflowIntake=Object.freeze(api);
})(typeof window!=='undefined'?window:globalThis);
