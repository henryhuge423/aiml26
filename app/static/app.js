const $ = id => document.getElementById(id);
const l = window.eyeLocale.translate;
let session = null, activePhoto = 0, working = false, connection = 'connecting';
let samples = [], sampleCatalogFailed = false;
let toastMessage, toastTimer;
const actionLabels = {
  refocus: ['Refocus', '重新对焦', 'Focus on the disc edge and steady the head and camera.'],
  exposure: ['Adjust exposure', '调整曝光', 'Adjust lighting and exposure to bring out disc detail.'],
  obstruction: ['Improve framing and eye opening', '调整睁眼与取景', 'Ask the participant to open their eye and fixate steadily. Adjust the camera to include the target.'],
  recenter: ['Reframe', '调整取景', 'Reposition the camera to include the disc and surrounding retina.']
};
const partLabels = {
  superior: ['Upper disc rim', '上方盘缘邻域'],
  inferior: ['Lower disc rim', '下方盘缘邻域'],
  center: ['Disc center', '视盘中央']
};
const routeLabels = {
  robust_resglobal_320: ['Full-field → Robust-ResGlobal-320', '全幅眼底 → Robust-ResGlobal-320'],
  robust_resdisc_2x: ['Pre-cropped / fallback → Robust-ResDisc-2.0×', '预裁剪/回退 → Robust-ResDisc-2.0×']
};
const englishGuidance = {
  localization: ['Optic disc could not be located', 'Reframe to include the disc and surrounding rim. Confirm the eye before retaking.'],
  coverage: ['Disc area is cut off', 'Include the full disc and about one disc diameter of surrounding retina.'],
  defocus: ['Optic disc detail is blurred', 'Refocus on the disc rim and stabilize the camera before retaking.'],
  dark: ['Optic disc area is dark', 'Check alignment and illumination. Adjust exposure and check that the rim is visible.'],
  bright: ['Highlights obscure disc detail', 'Lower exposure or adjust the camera angle to reduce reflections.'],
  obstruction: ['The view may be obstructed', 'Ask the participant to open their eye and fixate. Check the lens and framing before retaking.'],
  unreadable: ['The rim or cup boundary is hard to read', 'Check focus, exposure, and framing. Flag the image for manual assessment if detail remains unclear.']
};
const chineseErrors = {
  'Session not found': '找不到采集记录',
  'Invalid capture action or note': '请检查采集动作或备注',
  'Image exceeds 20 MiB': '图像超过 20 MiB',
  'Image must have at least 128 pixels per side and at most 25 million pixels': '图像每边须至少 128 像素，总像素数须不超过 2,500 万',
  'Cannot decode image': '无法读取图像，请选择有效文件',
  'Session closed or retake budget exhausted': '采集记录已完成，或已用完重拍次数',
  'Select the action used for the retake': '请选择重拍时采取的动作',
  'First capture must use first_capture action': '请先上传首张照片',
  'Capture not found': '找不到照片',
  'Session closed': '采集记录已完成',
  'A capture is required': '请先上传一张照片',
  'Cannot connect to the local service.': '无法连接本地服务。',
  'Check the submitted information.': '请检查填写的信息。',
  'The local service could not complete the request.': '本地服务未能完成请求。',
  'The sample photo could not be loaded. Try another sample.': '无法载入样例照片，请尝试其他样例。'
};
function actionName(key) {
  const action = actionLabels[key];
  return action ? l(action[0], action[1]) : l('Retake', '重拍');
}
function actionAdvice(active) {
  if (!active?.advice) return '';
  const action = actionLabels[active.recommended_action];
  return l(action?.[2] ?? 'Check the image before retaking.', active.advice);
}
function partName(part) {
  return partLabels[part.key] ? l(...partLabels[part.key]) : l('Disc detail', '视盘细节');
}
function routeName(route) {
  return routeLabels[route] ? l(...routeLabels[route]) : route;
}
function guidanceText(hint, index) {
  return l(englishGuidance[hint.code]?.[index] ?? l('Check image quality', '检查图像质量'), index ? hint.advice : hint.title);
}
function gainPoints(gain) {
  return (gain >= 0 ? '+' : '') + (100 * gain).toFixed(1) + l(' pts', ' 分');
}
function errorText(message) {
  if (message.startsWith('Models unavailable:')) {
    return l('Model files are missing or invalid. Check the model setup and try again.', '模型文件缺失或校验失败。请检查模型安装后重试。');
  }
  return l(message, chineseErrors[message]);
}
function calibrationText(value) {
  if (value?.includes('2,046-image')) {
    return l(value, '2,046 张多来源验证集冻结阈值 τ₉₅ = 0.735（95% 验证特异度）；成对退化稳健阶段二模型。');
  }
  const label = 'AIROGS-light-v2 validation, 767 images; negative-score 95th percentile; research threshold';
  return value === label ? l(label, 'AIROGS-light-v2 验证集（767 张），研究阈值取阴性分数的第 95 百分位。') : value;
}
function triageSummary(triage) {
  if (!triage) return null;
  if (triage.disposition === 'further_imaging_or_exam') {
    return {
      cls: 'review',
      title: l('Mandatory specialist / further exam (ungradable)', '强制人工复核 / 进一步检查（无法可靠判读）'),
      detail: l('Save the review packet for further imaging or a clinical exam.', '请保留复核任务包，以便进一步拍摄或安排眼科检查。')
    };
  }
  if (triage.disposition === 'specialist_review') {
    const why = triage.reason === 'borderline_negative'
      ? l('This score falls within the borderline-negative review band. Export the review packet for follow-up.', '分数落在判阴边界复核区间，可导出任务包供人工复核。')
      : l('This score falls within the gray-zone review band. Export the review packet for follow-up.', '分数落在灰区复核区间，可导出任务包供人工复核。');
    return {
      cls: 'review',
      title: l('Queued for 10% specialist review', '进入 10% 人工眼科复核队列'),
      detail: why
    };
  }
  if (triage.disposition === 'refer_clinical_exam') {
    return {
      cls: 'refer',
      title: l('Refer for confirmatory clinical exam', '建议进一步临床评估与确诊转诊'),
      detail: l('The screening score exceeds the cutoff and meets the selected rule for direct referral.', '筛查分数高于阈值，按所选规则直接建议转诊。')
    };
  }
  return {
    cls: 'clear',
    title: l('Routine follow-up', '常规随访'),
    detail: l('The selected photo is gradable and its score is below the specialist-review band.', '保留照片可判读，分数低于所选策略的人工复核区间。')
  };
}
function renderConnection() {
  const labels = {
    connecting: l('Connecting', '正在连接'),
    ready: l('Local service connected', '本地服务已连接'),
    missing: l('Install model files to analyze photos', '请安装模型文件后再分析照片'),
    offline: l('Local service offline', '本地服务未连接')
  };
  $('connection').textContent = labels[connection];
}
const items = () => ({disc_complete:l("Entire optic disc is in frame", "整个视盘在画面内"),superior_rim:l("Upper rim is readable", "上方神经视网膜盘缘可判"),inferior_rim:l("Lower rim is readable", "下方神经视网膜盘缘可判"),cup_boundary:l("Cup boundary is readable", "视杯边界可判")});
const text = (tag,value,className) => {const el=document.createElement(tag);el.textContent=value;if(className)el.className=className;return el;};
function toast(message) {
  toastMessage = message;
  $('toast').textContent = message();
  $('toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, 6000);
}
function requestError(error) {
  const message = error.message;
  const known = message.startsWith('Models unavailable:') || Object.hasOwn(chineseErrors, message);
  toast(() => errorText(known ? message : 'The local service could not complete the request.'));
}
async function fetchLocal(path, options) {
  try {
    return await fetch(path, options);
  } catch {
    throw new Error('Cannot connect to the local service.');
  }
}
async function api(path, options) {
  const response = await fetchLocal(path, options);
  if (response.ok) return response.json();
  const {detail} = await response.json().catch(() => ({}));
  if (typeof detail === 'string' && (Object.hasOwn(chineseErrors, detail) || detail.startsWith('Models unavailable:'))) {
    throw new Error(detail);
  }
  if (response.status === 422) throw new Error('Check the submitted information.');
  throw new Error('The local service could not complete the request.');
}

function createSession(data) {
  return api('/api/sessions', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data)
  });
}
function submitCapture(identity, file, action, note = '') {
  const form = new FormData();
  form.append('image', file);
  form.append('action', action);
  form.append('note', note);
  return api(`/api/sessions/${identity}/captures`, {method: 'POST', body: form});
}
function showCapture(record) {
  session = record;
  activePhoto = record.captures.length - 1;
  window.workbench.capture(record);
  $('capture-action').value = '';
  $('capture-note').value = '';
  render();
  window.workbench.focusPane();
}
async function sampleFile(path) {
  const response = await fetchLocal(path);
  if (!response.ok) throw new Error('The sample photo could not be loaded. Try another sample.');
  const blob = await response.blob();
  return new File([blob], path.split('/').pop(), {type: blob.type});
}
function activeSample() {
  return samples.find(sample => sample.id === session?.sample_id);
}
function renderSamples() {
  for (const [index, button] of Array.from($('sample-gallery').children).entries()) {
    const sample = samples[index];
    button.querySelector('strong').textContent = l(sample.en, sample.zh);
    button.querySelector('small').textContent = sample.retake
      ? l('Two photos', '两张同眼照片')
      : l('Single photo', '单张照片');
  }
  const status = $('sample-status');
  status.hidden = !working && !sampleCatalogFailed;
  status.textContent = working
    ? l('Running local analysis…', '正在本机分析…')
    : l('Sample photos are unavailable. Reload the workbench to try again.', '样例照片暂不可用，请刷新工作台后重试。');
  $('run-retake').textContent = l('Analyze second photo', '分析第二张照片');
}
async function runSample(sample) {
  if (working || connection !== 'ready') return;
  window.workbench.sample(sample);
  const policy = $('sample-policy').value;
  busy(true);
  try {
    const file = await sampleFile(sample.image);
    const record = await createSession({
      subject: sample.id,
      eye: sample.eye,
      device: sample.source,
      operator: 'Eye Sentinel',
      max_retakes: sample.retake ? 1 : 0,
      triage_policy: policy,
      sample_id: sample.id
    });
    showCapture(await submitCapture(record.id, file, 'first_capture'));
    $('sample-panel').open = false;
  } catch (error) {
    requestError(error);
  } finally {
    busy(false);
  }
}
async function loadSamples() {
  try {
    samples = await api('/workbench-samples/catalog.json');
    for (const sample of samples) {
      const button = text('button', '', 'sample-card');
      button.type = 'button';
      const image = document.createElement('img');
      image.alt = '';
      image.src = sample.image;
      image.loading = 'lazy';
      button.append(image, text('strong', ''), text('small', ''));
      button.onclick = () => runSample(sample);
      $('sample-gallery').append(button);
    }
  } catch {
    sampleCatalogFailed = true;
  }
  renderSamples();
  syncUpload();
  render();
}
const capacity=()=>1+(session?.max_retakes??1);
function syncUpload() {
  const count = session?.captures.length ?? 0;
  $('image-input').disabled = working || connection !== 'ready' || !session || Boolean(session.sample_id) || session.closed || count >= capacity()
    || (count > 0 && !$('capture-action').value);
  const disableSamples = working || connection !== 'ready';
  $('sample-policy').disabled = disableSamples;
  $('sample-gallery').querySelectorAll('button').forEach(button => { button.disabled = disableSamples; });
  $('run-retake').disabled = disableSamples;
}
function busy(value) {
  working = value;
  $('busy').hidden = !value;
  document.querySelectorAll('button:not([data-language])').forEach(button => { button.disabled = value; });
  syncUpload();
  renderSamples();
  render();
}
function render(){
  const viewState = () => ({session, activePhoto, working, connection, samples});
  if(!session){window.workbench.render(viewState());return;}
  $('capture-panel').hidden=false;
  localStorage.setItem('eye-sentinel-session',session.id);
  $('metadata-panel').hidden=true;$('new-session').hidden=false;$('session-bar').hidden=false;
  const policyLabel = session.triage_policy === 'gray_zone_uncertainty'
    ? l('Triage: Gray-zone 10%', '复核策略：灰区 10%')
    : l('Triage: Borderline-neg 10%', '复核策略：判阴边界 10%');
  const eyes = {right: l('Right eye (OD)', '右眼 OD'), left: l('Left eye (OS)', '左眼 OS'), unknown: l('Eye side unavailable', '未提供眼别')};
  $('session-bar').replaceChildren(text('strong',session.subject),text('span',eyes[session.eye]),text('span',session.device),text('span',session.operator),text('span',policyLabel));
  const count=session.captures.length;
  const sample = activeSample();
  $('heading').textContent = sample ? l(sample.en, sample.zh)
    : session.closed ? l('Session finished', '采集记录已完成')
    : count ? l('Review this session', '检查本次采集') : l('Upload the first photo', '上传首拍照片');
  $('capture-title').textContent = count > 1 ? l('First photo and retake', '首拍与重拍')
    : count ? l('First photo', '首拍照片') : l('Upload the first photo', '上传首拍照片');
  $('budget').textContent=l(`${count} of ${capacity()} photos`, `已采集 ${count}/${capacity()} 张`);
  const canUpload = !session.closed && count < capacity();
  $('upload-zone').hidden = !canUpload || Boolean(session.sample_id);
  $('retake-controls').hidden = $('upload-zone').hidden || !count;
  $('upload-label').textContent=count?l("Choose a new photo of the same eye", "选择同一只眼的追加照片"):l("Choose a retinal photo", "选择眼底照片");
  const showSampleRetake = canUpload && count === 1 && Boolean(sample?.retake);
  $('sample-retake').hidden = !showSampleRetake;
  if (showSampleRetake) $('retake-preview').src = sample.retake;
  syncUpload();
  $('photos').hidden=!count;$('photos').replaceChildren();
  if(activePhoto>=count)activePhoto=Math.max(0,count-1);
  session.captures.forEach((capture,i)=>{
    const card=text('div','',`photo-card ${activePhoto===i?'selected':''}`);card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-pressed',String(activePhoto===i));card.setAttribute('aria-label',i?l("View retake", "查看重拍"):l("View first photo", "查看首拍"));
    const view=text('div','','photo-view');const image=document.createElement('img');image.src=capture.image_url;image.alt=i?l("Retaken retinal photo", "重拍眼底照片"):l("First retinal photo", "首拍眼底照片");view.append(image);
    const box=capture.quality.disc_box;if(box){const overlay=text('span','','disc-overlay');Object.assign(overlay.style,{left:`${100*box[0]/capture.width}%`,top:`${100*box[1]/capture.height}%`,width:`${100*(box[2]-box[0])/capture.width}%`,height:`${100*(box[3]-box[1])/capture.height}%`});view.append(overlay);}
    const caption=text('div','','photo-caption');caption.append(text('span',i?l(`Retake ${i}`, `追加 ${i}`):l("First photo", "首拍")));
    const original=text('a',l("Open image", "查看原图 ↗"));original.href=capture.image_url;original.target='_blank';original.rel='noopener';original.onclick=e=>e.stopPropagation();caption.append(original);
    if(session.decision?.best_capture_index===i)caption.append(text('span',l("Selected photo", "保留候选"),'best-label'));
    card.append(view,caption);card.onclick=()=>{activePhoto=i;window.workbench.singlePhoto();render();};card.onkeydown=e=>{if(e.target===card&&(e.key==='Enter'||e.key===' ')){e.preventDefault();activePhoto=i;window.workbench.singlePhoto();render();$('photos').children[i].focus();}};$('photos').append(card);
  });
  $('quality-empty').hidden=!!count;$('quality-details').hidden=!count;$('readability-panel').hidden=!count;
  if(count){
    const capture=session.captures[activePhoto],q=capture.quality;const details=$('quality-details');details.replaceChildren();
    function metric(label,value){const row=text('div','','metric');row.append(text('span',label),text('span',value));details.append(row);}
    metric(l("Optic disc location", "视盘定位"),q.localization==='ok'?l("Located", "已找到"):l("Check manually", "待核对"));metric(l("Coverage around the disc", "视盘周围画面覆盖"),q.coverage===null?l("Unavailable", "无法测量"):`${(100*q.coverage).toFixed(1)}%`);
    metric(l("Local sharpness", "局部清晰度"),q.local_sharpness===null?l("Unavailable", "无法测量"):l("Measured for photo selection", "已测量 · 用于选图"));
    const active=capture.active_quality;
    if(active?.detail_index!=null){metric(l("Photo selection score", "影像选优分"),l(`${(100*(active.capture_quality_index??active.detail_index)).toFixed(1)} pts`, `${(100*(active.capture_quality_index??active.detail_index)).toFixed(1)} 分`));(active.sharpness_parts??active.parts).forEach(part=>{const row=text('div','','detail-part');row.append(text('span',partName(part)),text('strong',`${(100*part.score).toFixed(0)}`));const bar=text('div','','detail-track');const fill=document.createElement('span');fill.style.width=`${100*part.score}%`;bar.append(fill);row.append(bar);details.append(row);});}
    if(active?.action_gains){Object.entries(active.action_gains).forEach(([key,gain])=>{if(gain!=null)metric(actionName(key),gainPoints(gain));});}
    q.guidance.forEach(h=>{const hint=text('div','','hint');hint.append(text('strong',guidanceText(h,0)),text('p',guidanceText(h,1)));details.append(hint);});
    if(!q.guidance.length)details.append(text('div',actionAdvice(active)||l("Analysis complete. Review the model output or continue capturing.", "自动分析完成，可直接查看筛查结果或继续拍摄。"),'positive-hint'));
    const d = capture.disease;
    const modelDetails=document.createElement('details');
    modelDetails.append(
      text('summary',l("Model scores & robust Stage-2 details", "查看模型分数与稳健阶段二详情")),
      text('p',l(`Local log sharpness: ${q.local_sharpness===null?'—':q.local_sharpness.toFixed(2)}. Compare within the same eye.`, `局部对数锐度：${q.local_sharpness===null?'—':q.local_sharpness.toFixed(2)}；仅用于同眼照片比较。`)),
      text('p',l(`Whole-image quality score: ${q.whole_q===null?'—':q.whole_q.toFixed(3)}.`, `整图质量分：${q.whole_q===null?'—':q.whole_q.toFixed(3)}。不使用统一质量门槛。`)),
      text('p',l(`Stage-2 score: ${d.score.toFixed(4)} (threshold τ₉₅ = ${d.threshold.toFixed(4)}).`, `稳健阶段二分数：${d.score.toFixed(4)}（冻结阈值 τ₉₅ = ${d.threshold.toFixed(4)}）。`))
    );
    if(d.stage2){
      modelDetails.append(
        text('p',l(`Field route: ${routeName(d.route)}. Robust-B0 initial z₀ = ${d.z0.toFixed(3)} (p₀ = ${d.b0_score.toFixed(3)}), bounded residual Δ = ${d.delta>=0?'+':''}${d.delta.toFixed(3)} (|Δ| < ${d.alpha_max}).`, `视野路由：${routeName(d.route)}。稳健 B0 初读 z₀ = ${d.z0.toFixed(3)}（p₀ = ${d.b0_score.toFixed(3)}），有界残差 Δ = ${d.delta>=0?'+':''}${d.delta.toFixed(3)}（|Δ| < ${d.alpha_max}）。`))
      );
    }
    modelDetails.append(text('p',calibrationText(d.calibration)));
    details.append(modelDetails);
    $('rating-photo').textContent=l(`Photo ${activePhoto+1}`, `第 ${activePhoto+1} 张照片`);$('rating-items').replaceChildren();
    Object.entries(items()).forEach(([key,label])=>{const row=text('label','','rating-row');row.append(text('span',label));const select=document.createElement('select');select.name=key;select.disabled=session.closed;[['U',l("Unsure", "不确定")],['Y',l("Yes", "可以")],['N',l("No", "不可以")]].forEach(([value,label])=>{const option=text('option',label);option.value=value;select.append(option);});select.value=q.requirements[key];row.append(select);$('rating-items').append(row);});
    $('ratings').querySelector('button').hidden=session.closed;
  }
  const decision=session.decision;const selected=count?session.captures[decision.best_capture_index]:null;const active=selected?.active_quality;
  const states={retake:[l("Suggested retake", "建议下一次拍摄"),actionAdvice(active)||l("Follow the guidance and upload a new photo of the same eye.", "根据提示调整拍摄，上传同一只眼的新照片。")],analyze:[l("Analysis complete", "自动分析已完成"),l("Review the robust screening output and disposition.", "离线稳健筛查与分流建议已生成，可完成并导出记录。")]};
  const state=decision?states[decision.action]:[l("Waiting for first photo", "等待首拍照片"),l("Upload a photograph of this eye to begin.", "上传本只眼的照片后开始检查。")];$('decision-title').textContent=state[0];$('decision-text').textContent=state[1];
  if(session.closed){
    $('decision-title').textContent=l("Session finished", "记录已完成");
    $('decision-text').textContent=l("Export the review packet or full session log.", "可导出复核任务包或完整采集与模型记录。");
  }
  $('decision-result').hidden=!count;
  if(count && decision.triage?.reason === 'persistently_ungradable') {
    $('decision-result').textContent = l('Image ungradable', '图像无法判读');
  } else if(count){
    $('decision-result').textContent=decision.result==='screen_positive'
      ? l(`Screen positive (${selected.disease.score.toFixed(3)} > τ₉₅)`, `筛查判阳（${selected.disease.score.toFixed(3)} > τ₉₅）`)
      : l(`Screen negative (${selected.disease.score.toFixed(3)} ≤ τ₉₅)`, `筛查判阴（${selected.disease.score.toFixed(3)} ≤ τ₉₅）`);
  }
  const triageInfo = count ? triageSummary(decision.triage) : null;
  $('triage-box').hidden = !triageInfo;
  if(triageInfo){
    $('triage-box').className = `triage-card ${triageInfo.cls}`;
    $('triage-box').replaceChildren(text('strong', triageInfo.title), text('p', triageInfo.detail));
    if(selected?.disease?.route){
      $('triage-box').append(text('span', routeName(selected.disease.route), 'route-chip'));
    }
  }
  if(count&&decision.action==='retake'&&active?.expected_gain!=null)$('decision-title').textContent=l(`${actionName(active.recommended_action)} · predicted ${gainPoints(active.expected_gain)}`, `${actionName(active.recommended_action)} · 预计 ${gainPoints(active.expected_gain)}`);
  if (showSampleRetake && decision.action === 'retake') {
    $('decision-text').textContent = l('Analyze the second photo to see which image the workflow keeps.', '分析第二张同眼照片，查看工作流最终保留哪张。');
  }
  $('finish').hidden=!count||session.closed;$('finish').textContent=l("Finish session", "完成当前分析");
  $('comparison-panel').hidden=count<2;
  if(count>=2){const comparison=$('comparison-details');comparison.replaceChildren();const first=session.captures[0];const a=first.active_quality?.capture_quality_index??first.active_quality?.detail_index,b=selected.active_quality?.capture_quality_index??selected.active_quality?.detail_index;if(a!=null&&b!=null)comparison.append(text('p',l(`Photo selection score: first ${(100*a).toFixed(1)} → selected ${(100*b).toFixed(1)} (${gainPoints(b-a)}).`, `保留结果：首拍 ${(100*a).toFixed(1)} → 保留照片 ${(100*b).toFixed(1)}；改善 ${b>=a?'+':''}${(100*(b-a)).toFixed(1)} 分。`)));comparison.append(text('p',l(`Selected photo ${decision.best_capture_index+1}. Stage-2 score: first ${first.disease.score.toFixed(3)}, selected ${selected.disease.score.toFixed(3)}.`, `系统保留第 ${decision.best_capture_index+1} 张照片；首拍稳健分数 ${first.disease.score.toFixed(3)}，保留照片 ${selected.disease.score.toFixed(3)}。`),'muted'));}
  $('review-packet').hidden=!count;if(count)$('review-packet').href=`/api/sessions/${session.id}/review-packet`;
  $('export').hidden=!count;if(count)$('export').href=`/api/sessions/${session.id}/export`;
  window.workbench.render(viewState());
}
$('metadata').onsubmit = async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  for (const name of ['subject', 'device', 'operator']) {
    data[name] = data[name].trim();
    const input = event.target.elements[name];
    if (!data[name] || !input.validity.valid) {
      const settings = input.closest('details');
      if (settings) settings.open = true;
      input.focus();
      toast(() => l(`Enter a value for ${input.labels[0].querySelector('span').textContent.toLowerCase()}.`,
        `请填写${input.labels[0].querySelector('span').textContent}。`));
      return;
    }
  }
  data.max_retakes = Number(data.max_retakes);
  busy(true);
  try {
    session = await createSession(data);
    window.workbench.newSession();
    $('sample-panel').open = false;
    render();
  } catch (error) {
    requestError(error);
  } finally {
    busy(false);
  }
};
$('capture-action').addEventListener('change', syncUpload);
$('image-input').onchange = async event => {
  const file = event.target.files[0];
  if (!file || !session) return;
  const action = session.captures.length ? $('capture-action').value : 'first_capture';
  if (working || !action) return;
  window.workbench.preview(file);
  busy(true);
  try {
    showCapture(await submitCapture(session.id, file, action, $('capture-note').value));
  } catch (error) {
    requestError(error);
  } finally {
    event.target.value = '';
    window.workbench.clearPreview();
    busy(false);
  }
};
$('run-retake').onclick = async () => {
  const sample = activeSample();
  if (working || session?.closed || session?.captures.length !== 1 || !sample?.retake) return;
  busy(true);
  try {
    const file = await sampleFile(sample.retake);
    showCapture(await submitCapture(session.id, file, 'routine'));
  } catch (error) {
    requestError(error);
  } finally {
    busy(false);
  }
};
$('ratings').onsubmit=async e=>{e.preventDefault();busy(true);try{session=await api(`/api/sessions/${session.id}/ratings/${session.captures[activePhoto].id}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});render();toast(()=>l("Observations saved", "观察记录已保存"));}catch(error){requestError(error);}finally{busy(false);}};
$('finish').onclick=async()=>{busy(true);try{session=await api(`/api/sessions/${session.id}/finish`,{method:'POST'});render();}catch(error){requestError(error);}finally{busy(false);}};
$('new-session').onclick=()=>{localStorage.removeItem('eye-sentinel-session');location.reload();};
async function start() {
  const catalog = loadSamples();
  try {
    const health = await api('/api/health');
    const identity = localStorage.getItem('eye-sentinel-session');
    if (identity) {
      try {
        session = await api(`/api/sessions/${identity}`);
      } catch {
        localStorage.removeItem('eye-sentinel-session');
      }
    }
    await catalog;
    connection = health.model_config_available && health.model_artifacts_available !== false ? 'ready' : 'missing';
    if (session) {
      activePhoto = session.decision?.best_capture_index ?? 0;
      $('sample-panel').open = false;
      if (session.sample_id) $('sample-policy').value = session.triage_policy;
      render();
    }
  } catch {
    connection = 'offline';
    toast(() => l('Start the local service and reload the page.', '请启动本地服务后刷新页面。'));
  }
  renderConnection();
  syncUpload();
  if (session) window.workbench.restore(session);
  render();
}
document.addEventListener('workbench-stage', event => {
  if (event.detail.photo !== undefined && session?.captures.length) activePhoto = event.detail.photo;
  render();
});
document.addEventListener('workbench-sample', event => {
  const sample = samples.find(item => item.id === event.detail.id);
  if (sample) runSample(sample);
});
document.addEventListener('eye-language-change', () => {
  renderConnection();
  renderSamples();
  render();
  if (!$('toast').hidden && toastMessage) $('toast').textContent = toastMessage();
});
start();
