const byId = id => document.getElementById(id);
const data = window.EYE_SENTINEL_DEMO;
const l = window.eyeLocale.translate;
const actions = {
  refocus: ['Refocus', '重新对焦', 'Focus on the disc edge and steady the head and camera.'],
  exposure: ['Adjust exposure', '调整曝光', 'Adjust lighting and exposure to bring out detail in the optic disc.'],
  obstruction: ['Improve framing and eye opening', '调整睁眼与取景', 'Ask the participant to open their eye and fixate steadily. Adjust the camera to include the target region.'],
  recenter: ['Reframe', '调整取景', 'Reposition the camera to include the optic disc and surrounding retina.']
};
const parts = {
  superior: ['Upper disc rim', '上方盘缘邻域'],
  inferior: ['Lower disc rim', '下方盘缘邻域'],
  center: ['Disc center', '视盘中央']
};
let stage = 0;
let index = 0;

function make(tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  return node;
}

const selectionScore = quality => quality.capture_quality_index ?? quality.detail_index;
const signedPoints = number => `${number >= 0 ? '+' : ''}${(100 * number).toFixed(1)}`;

function slider(value) {
  byId('before-image').style.clipPath = `inset(0 ${100 - value}% 0 0)`;
  byId('slider-line').style.left = `${value}%`;
}

function placeBox(element, box, visible = true) {
  element.hidden = !box || !visible;
  if (element.hidden) return;
  Object.assign(element.style, {
    left: `${100 * box[0]}%`, top: `${100 * box[1]}%`,
    width: `${100 * (box[2] - box[0])}%`, height: `${100 * (box[3] - box[1])}%`
  });
}

function render() {
  if (!data?.cases?.length) {
    byId('advance').textContent = l('Sample data unavailable', '示例数据不可用');
    byId('advance').disabled = true;
    document.querySelectorAll('[data-stage], #case-select').forEach(control => { control.disabled = true; });
    return;
  }
  const item = data.cases[index];
  const first = item.first.active_quality;
  const second = item.second.active_quality;
  const compare = stage === 3;
  byId('before-image').src = item.first.image;
  byId('after-image').src = item.second.image;
  byId('after-image').hidden = !compare;
  byId('source-label').textContent = item.source;
  byId('pair-caption').textContent = l(`Pair ${item.pair_id}`, `同眼照片对 ${item.pair_id}`);
  byId('image-status').textContent = [
    l('Ready to replay', '等待回放'), l('Showing first photo', '正在显示首张照片'),
    l('Showing predicted gains', '正在显示预计收益'), l('Showing both photos', '正在对比两张照片')
  ][stage];

  byId('analysis-empty').hidden = stage > 0;
  byId('analysis-content').hidden = stage === 0;
  byId('action-scores').hidden = stage !== 2;
  byId('recommendation').hidden = stage !== 2;
  byId('replay-result').hidden = !compare;
  document.querySelectorAll('[data-stage]').forEach(button => {
    const selected = Number(button.dataset.stage) === stage;
    button.classList.toggle('active', selected);
    button.setAttribute('aria-pressed', String(selected));
  });

  const current = compare ? second : first;
  const score = selectionScore(current);
  byId('detail-score').replaceChildren(make('span', score == null ? '—' : (100 * score).toFixed(1)), make('small', '/ 100'));
  byId('part-scores').replaceChildren();
  (current.sharpness_parts ?? current.parts ?? []).forEach(part => {
    const row = make('div', '', 'part-row');
    const label = parts[part.key];
    row.append(make('span', label ? l(...label) : part.label), make('span', (100 * part.score).toFixed(0)));
    const track = make('div', '', 'track');
    const bar = document.createElement('i');
    bar.style.width = `${100 * part.score}%`;
    track.append(bar);
    row.append(track);
    byId('part-scores').append(row);
  });

  const recommended = actions[first.recommended_action] ?? actions.recenter;
  byId('action-scores').replaceChildren();
  Object.entries(first.action_gains ?? {}).sort((a, b) => b[1] - a[1]).forEach(([action, gain]) => {
    if (!actions[action] || gain == null) return;
    const best = action === first.recommended_action;
    const row = make('div', '', `action-row ${best ? 'best' : ''}`);
    const [en, zh] = actions[action];
    row.append(make('span', l(en, zh) + (best ? l(' (suggested)', '（推荐）') : '')),
      make('strong', signedPoints(gain) + l(' pts', ' 分')));
    byId('action-scores').append(row);
  });
  byId('recommendation').replaceChildren(make('strong', l(recommended[0], recommended[1])),
    make('span', l(recommended[2], first.advice)));

  if (compare) {
    const initial = selectionScore(first);
    const change = initial != null && score != null ? signedPoints(score - initial) : '—';
    const classification = item.second.disease.positive ? l('positive', '阳性') : l('negative', '阴性');
    byId('replay-result').replaceChildren(
      make('strong', l(`Photo selection score change: ${change} points`, `照片选优分变化 ${change} 分`)),
      make('p', l(`Second photo model score: ${item.second.disease.score.toFixed(3)}. Research result: ${classification}.`,
        `第二张模型分数 ${item.second.disease.score.toFixed(3)}，研究筛查结果为${classification}。`))
    );
  }

  placeBox(byId('disc-box'), item.first.preview_box, stage > 0 && !compare);
  byId('slider-line').style.display = compare ? 'block' : 'none';
  document.querySelector('.tag-right').style.display = compare ? 'block' : 'none';
  byId('slider-label').hidden = !compare;
  slider(compare ? Number(byId('comparison-slider').value) : 100);
  byId('advance').textContent = [
    l('Analyze first photo', '分析首张照片'), l('Compare capture actions', '比较拍摄动作'),
    l('Compare the two photos', '对比两张照片'), l('Restart this case', '重新体验本例')
  ][stage];
}

function showStage(next) {
  stage = next;
  if (stage === 3) byId('comparison-slider').value = 50;
  render();
}

if (data?.cases?.length) {
  data.cases.forEach((item, i) => {
    const option = make('option', item.title);
    option.value = i;
    byId('case-select').append(option);
  });
  byId('hero-image').src = data.cases[0].second.image;
  placeBox(document.querySelector('.hero-target'), data.cases[0].second.preview_box);
}
byId('case-select').addEventListener('change', event => { index = Number(event.target.value); showStage(0); });
byId('advance').addEventListener('click', () => showStage((stage + 1) % 4));
document.querySelectorAll('[data-stage]').forEach(button => {
  button.addEventListener('click', () => showStage(Number(button.dataset.stage)));
});
byId('comparison-slider').addEventListener('input', event => slider(Number(event.target.value)));
document.addEventListener('eye-language-change', render);
render();
