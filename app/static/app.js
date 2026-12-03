const $ = id => document.getElementById(id);
let session = null, activePhoto = 0, working = false;
const items = {disc_complete:'整个视盘在画面内',superior_rim:'上方神经视网膜盘缘可判',inferior_rim:'下方神经视网膜盘缘可判',cup_boundary:'视杯边界可判'};
const text = (tag,value,className) => {const el=document.createElement(tag);el.textContent=value;if(className)el.className=className;return el;};
function toast(message){$('toast').textContent=message;$('toast').hidden=false;setTimeout(()=>$('toast').hidden=true,6000);}
async function api(path,options={}){const response=await fetch(path,options);if(!response.ok){const error=await response.json().catch(()=>({detail:'请求失败'}));throw new Error(typeof error.detail==='string'?error.detail:'请检查填写的信息');}return response.json();}
const capacity=()=>1+(session?.max_retakes??1);
function busy(value){working=value;$('busy').hidden=!value;$('image-input').disabled=value||!session||session.closed||session.captures.length>=capacity();document.querySelectorAll('button').forEach(b=>b.disabled=value);}
function render(){
  if(!session)return;
  localStorage.setItem('eye-sentinel-session',session.id);
  $('metadata-panel').hidden=true;$('new-session').hidden=false;$('session-bar').hidden=false;
  $('session-bar').replaceChildren(text('strong',session.subject),text('span',session.eye==='right'?'右眼 OD':'左眼 OS'),text('span',session.device),text('span',session.operator));
  const count=session.captures.length;
  $('heading').textContent=session.closed?'采集记录已完成':count?'检查本次采集':'上传首拍照片';
  $('step-1').classList.remove('current');$('step-2').classList.toggle('current',!session.closed);$('step-3').classList.toggle('current',session.closed);
  $('capture-title').textContent=count?'首拍与追加照片':'上传首拍照片';$('budget').textContent=`已采集 ${count}/${capacity()} 张`;
  $('upload-zone').hidden=session.closed||count>=capacity();$('retake-controls').hidden=!count||session.closed||count>=capacity();$('upload-label').textContent=count?'选择同一只眼的追加照片':'选择眼底照片';
  $('image-input').disabled=working||session.closed||count>=capacity();
  $('photos').hidden=!count;$('photos').replaceChildren();
  if(activePhoto>=count)activePhoto=Math.max(0,count-1);
  session.captures.forEach((capture,i)=>{
    const card=text('div','',`photo-card ${activePhoto===i?'selected':''}`);card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-label',i?'查看重拍':'查看首拍');
    const view=text('div','','photo-view');const image=document.createElement('img');image.src=capture.image_url;image.alt=i?'重拍眼底照片':'首拍眼底照片';view.append(image);
    const box=capture.quality.disc_box;if(box){const overlay=text('span','','disc-overlay');Object.assign(overlay.style,{left:`${100*box[0]/capture.width}%`,top:`${100*box[1]/capture.height}%`,width:`${100*(box[2]-box[0])/capture.width}%`,height:`${100*(box[3]-box[1])/capture.height}%`});view.append(overlay);}
    const caption=text('div','','photo-caption');caption.append(text('span',i?`追加 ${i}`:'首拍'));
    const original=text('a','查看原图 ↗');original.href=capture.image_url;original.target='_blank';original.rel='noopener';original.onclick=e=>e.stopPropagation();caption.append(original);
    if(session.decision?.best_capture_index===i)caption.append(text('span','保留候选','best-label'));
    card.append(view,caption);card.onclick=()=>{activePhoto=i;render();};card.onkeydown=e=>{if(e.key==='Enter'){activePhoto=i;render();}};$('photos').append(card);
  });
  $('quality-empty').hidden=!!count;$('quality-details').hidden=!count;$('readability-panel').hidden=!count;
  if(count){
    const capture=session.captures[activePhoto],q=capture.quality;const details=$('quality-details');details.replaceChildren();
    function metric(label,value){const row=text('div','','metric');row.append(text('span',label),text('span',value));details.append(row);}
    metric('视盘定位',q.localization==='ok'?'已找到':'待核对');metric('视盘周围画面覆盖',q.coverage===null?'无法测量':`${(100*q.coverage).toFixed(1)}%`);
    metric('局部清晰度',q.local_sharpness===null?'无法测量':'已测量 · 用于选图');
    const active=capture.active_quality;
    if(active?.detail_index!=null){metric('影像选优分',`${(100*(active.capture_quality_index??active.detail_index)).toFixed(1)} 分`);(active.sharpness_parts??active.parts).forEach(part=>{const row=text('div','','detail-part');row.append(text('span',part.label),text('strong',`${(100*part.score).toFixed(0)}`));const bar=text('div','','detail-track');const fill=document.createElement('span');fill.style.width=`${100*part.score}%`;bar.append(fill);row.append(bar);details.append(row);});}
    if(active?.action_gains){Object.entries(active.action_gains).forEach(([key,gain])=>{metric({refocus:'重新对焦',exposure:'调整曝光',obstruction:'调整睁眼与取景'}[key],`${gain>=0?'+':''}${(100*gain).toFixed(1)} 分`);});}
    q.guidance.forEach(h=>{const hint=text('div','','hint');hint.append(text('strong',h.title),text('p',h.advice));details.append(hint);});
    if(!q.guidance.length)details.append(text('div',active?.advice||'自动分析完成，可直接查看筛查结果或继续拍摄。','positive-hint'));
    const modelDetails=document.createElement('details');modelDetails.append(text('summary','查看模型分数与说明'),text('p',`局部对数锐度：${q.local_sharpness===null?'—':q.local_sharpness.toFixed(2)}；仅用于同眼照片比较。`),text('p',`整图质量分：${q.whole_q===null?'—':q.whole_q.toFixed(3)}。不使用统一质量门槛。`),text('p',`疾病模型分数：${capture.disease.score.toFixed(4)}；研究判阳门槛：${capture.disease.threshold.toFixed(4)}。分数不是患病概率。`),text('p',capture.disease.calibration));details.append(modelDetails);
    $('rating-photo').textContent=`当前确认：${activePhoto?'重拍':'首拍'}`;$('rating-items').replaceChildren();
    Object.entries(items).forEach(([key,label])=>{const row=text('label','','rating-row');row.append(text('span',label));const select=document.createElement('select');select.name=key;select.disabled=session.closed;[['U','不确定'],['Y','可以'],['N','不可以']].forEach(([value,label])=>{const option=text('option',label);option.value=value;select.append(option);});select.value=q.requirements[key];row.append(select);$('rating-items').append(row);});
    $('ratings').querySelector('button').hidden=session.closed;
  }
  const decision=session.decision;const selected=count?session.captures[decision.best_capture_index]:null;const active=selected?.active_quality;
  const states={retake:['建议下一次拍摄',active?.advice||'根据提示调整拍摄，上传同一只眼的新照片。'],analyze:['自动分析已完成','当前照片的筛查结果已计算，可以完成记录。']};
  const state=decision?states[decision.action]:['等待首拍照片','上传本只眼的照片后开始检查。'];$('decision-title').textContent=state[0];$('decision-text').textContent=state[1];
  if(session.closed)$('decision-title').textContent='记录已完成';
  $('decision-result').hidden=!count;if(count)$('decision-result').textContent=decision.result==='screen_positive'?'筛查判阳 · 建议临床评估':'筛查判阴';
  if(count&&decision.action==='retake'&&active?.expected_gain!=null)$('decision-title').textContent=`${active.recommended_label} · 预计 +${(100*active.expected_gain).toFixed(1)} 分`;
  $('finish').hidden=!count||session.closed;$('finish').textContent='完成当前分析';
  $('comparison-panel').hidden=count<2;
  if(count>=2){const comparison=$('comparison-details');comparison.replaceChildren();const first=session.captures[0];const latest=session.captures[count-1];const a=first.active_quality?.capture_quality_index??first.active_quality?.detail_index,b=selected.active_quality?.capture_quality_index??selected.active_quality?.detail_index;if(a!=null&&b!=null)comparison.append(text('p',`保留结果：首拍 ${ (100*a).toFixed(1)} → 保留照片 ${(100*b).toFixed(1)}；改善 ${b>=a?'+':''}${(100*(b-a)).toFixed(1)} 分。`));comparison.append(text('p',`系统保留第 ${decision.best_capture_index+1} 张照片；首拍模型分数 ${first.disease.score.toFixed(3)}，保留照片 ${selected.disease.score.toFixed(3)}。`,'muted'));}
  $('export').hidden=!count;$('export').href=`/api/sessions/${session.id}/export`;
}
$('metadata').onsubmit=async e=>{e.preventDefault();busy(true);try{const data=Object.fromEntries(new FormData(e.target));data.max_retakes=Number(data.max_retakes);session=await api('/api/sessions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});render();}catch(error){toast(error.message);}finally{busy(false);}};
$('image-input').onchange=async e=>{const file=e.target.files[0];if(!file||!session)return;const form=new FormData();form.append('image',file);form.append('action',session.captures.length?$('capture-action').value:'first_capture');form.append('note',$('capture-note').value);busy(true);try{session=await api(`/api/sessions/${session.id}/captures`,{method:'POST',body:form});activePhoto=session.captures.length-1;render();}catch(error){toast(error.message);}finally{e.target.value='';busy(false);}};
$('ratings').onsubmit=async e=>{e.preventDefault();busy(true);try{session=await api(`/api/sessions/${session.id}/ratings/${session.captures[activePhoto].id}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});render();toast('判读确认已保存');}catch(error){toast(error.message);}finally{busy(false);}};
$('finish').onclick=async()=>{busy(true);try{session=await api(`/api/sessions/${session.id}/finish`,{method:'POST'});render();}catch(error){toast(error.message);}finally{busy(false);}};
$('new-session').onclick=()=>{localStorage.removeItem('eye-sentinel-session');location.reload();};
async function start(){try{const health=await api('/api/health');$('connection').textContent=health.model_config_available?'本地服务已连接':'模型待准备';const identity=localStorage.getItem('eye-sentinel-session');if(identity){try{session=await api(`/api/sessions/${identity}`);render();}catch{localStorage.removeItem('eye-sentinel-session');}}}catch{$('connection').textContent='服务未连接';toast('请启动本地服务后刷新页面');}}
start();
