/* Presentation-friendly views over the existing local capture workflow. */
window.workbench = (() => {
  const el = id => document.getElementById(id);
  const tr = (en, zh) => window.eyeLocale.translate(en, zh);
  let stage = 0, inputMode = 'sample', compare = false, picked = 'refocus';
  let preview = null, state = null;
  let fitRequest = 0;
  const analysisPanel = document.querySelector('.analysis-panel');
  const analysisContent = document.createElement('div');
  analysisContent.className = 'analysis-content';
  while (analysisPanel.firstChild) analysisContent.append(analysisPanel.firstChild);
  analysisPanel.append(analysisContent);
  function fitWindow() {
    cancelAnimationFrame(fitRequest);
    fitRequest = requestAnimationFrame(() => {
      analysisContent.style.zoom = '';
      if (!matchMedia('(min-width: 851px)').matches) return;
      const style = getComputedStyle(analysisPanel);
      const available = analysisPanel.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
      let scale = 1;
      for (let i = 0; i < 4; i++) {
        const height = analysisContent.getBoundingClientRect().height;
        if (height <= available + .5 || available <= 0) break;
        scale *= available / height;
        analysisContent.style.zoom = String(scale);
      }
      document.body.dataset.panelScale = scale.toFixed(3);
    });
  }
  const selectionScore = capture => capture?.active_quality?.capture_quality_index ?? capture?.active_quality?.detail_index;
  const scoreText = value => Number.isFinite(value) ? (100 * value).toFixed(1) : '—';
  const photoName = index => index ? tr(`Retake ${index}`, `追加 ${index}`) : tr('First photo', '首张照片');
  const emit = (name, detail) => document.dispatchEvent(new CustomEvent(name, {detail}));
  function imageSource(node, source) {
    if (source && node.getAttribute('src') !== source) node.src = source;
    node.hidden = !source;
  }
  function clearPreview() {
    if (preview?.objectURL) URL.revokeObjectURL(preview.source);
    preview = null;
  }
  function selectStage(next) {
    if (!state || state.working) return;
    const count = state.session?.captures.length ?? 0;
    const canRetake = state.session && !state.session.closed && count < 1 + state.session.max_retakes;
    if (next > 0 && !count || next === 2 && !canRetake) return;
    stage = next;
    compare = next === 3 && count > 1;
    emit('workbench-stage', {stage, photo: next === 0 ? 0 : undefined});
  }
  function updateDisc() {
    const node = el('viewer-disc'), image = el('viewer-image'), viewer = el('viewer');
    const capture = state?.session?.captures[state.activePhoto];
    const box = capture?.quality.disc_box;
    const show = box && !compare && !preview && image.complete && image.naturalWidth > 0;
    node.hidden = !show;
    if (!show) return;
    const ratio = Math.min(viewer.clientWidth / image.naturalWidth, viewer.clientHeight / image.naturalHeight);
    const iw = image.naturalWidth * ratio, ih = image.naturalHeight * ratio;
    const sx = iw / capture.width, sy = ih / capture.height;
    Object.assign(node.style, {left: `${(viewer.clientWidth - iw) / 2 + box[0] * sx}px`,
      top: `${(viewer.clientHeight - ih) / 2 + box[1] * sy}px`,
      width: `${(box[2] - box[0]) * sx}px`, height: `${(box[3] - box[1]) * sy}px`});
  }
  function updateSlider() {
    const value = Number(el('comparison-slider').value);
    el('viewer-image').style.clipPath = compare ? `inset(0 ${100 - value}% 0 0)` : '';
    el('compare-divider').style.left = `${value}%`;
  }
  function renderSamples(samples) {
    const select = el('sample-select');
    if (select.options.length !== samples.length) {
      select.replaceChildren();
      samples.forEach(sample => {const option = document.createElement('option'); option.value = sample.id; select.append(option);});
    }
    Array.from(select.options).forEach((option, index) => {option.textContent = tr(samples[index].en, samples[index].zh);});
    if (!samples.some(sample => sample.id === picked)) picked = samples[0]?.id ?? '';
    select.value = picked;
    const sample = samples.find(sample => sample.id === picked);
    imageSource(el('sample-preview'), sample?.image);
    el('sample-name').textContent = sample ? tr(sample.en, sample.zh) : tr('Samples unavailable', '样例不可用');
    el('sample-description').textContent = sample ? `${sample.source} · ${sample.retake ? tr('Two existing same-eye photos', '两张既有同眼照片') : tr('One existing photograph', '一张既有照片')}` : '';
    return sample;
  }
  function renderViewer(sample) {
    const {session, activePhoto, working} = state;
    const count = session?.captures.length ?? 0;
    const capture = session?.captures[activePhoto];
    const image = el('viewer-image');
    let source = preview?.source ?? capture?.image_url;
    if (!session && inputMode === 'sample') source = sample?.image;
    const isCompare = compare && count > 1 && !preview;
    const comparedIndex = session?.decision?.best_capture_index || count - 1;
    if (isCompare) source = session.captures[0].image_url;
    imageSource(image, source);
    image.alt = preview ? tr('Photo being analyzed', '正在分析的照片') : !session && sample
      ? tr(`Preview of ${sample.en}`, `${sample.zh}的预览`) : photoName(isCompare ? 0 : activePhoto);
    imageSource(el('comparison-image'), isCompare ? session.captures[comparedIndex].image_url : null);
    el('comparison-image').alt = isCompare ? photoName(comparedIndex) : '';
    el('viewer-empty').hidden = Boolean(source);
    el('viewer-tag-first').hidden = !source;
    el('viewer-tag-first').textContent = preview ? tr('New input', '新输入') : count ? photoName(isCompare ? 0 : activePhoto) : tr('Sample preview', '样例预览');
    el('viewer-tag-second').hidden = !isCompare;
    el('viewer-tag-second').textContent = photoName(comparedIndex);
    el('compare-divider').hidden = !isCompare;
    el('compare-control').hidden = !isCompare;
    el('toggle-comparison').hidden = count < 2 || working;
    el('toggle-comparison').textContent = compare ? tr('View one photo', '查看单张照片') : tr('Compare photos', '对比照片');
    el('viewer-state').hidden = !source;
    el('viewer-state').textContent = working ? tr('Analyzing…', '正在分析…') : count
      ? tr(`Photo ${session.decision.best_capture_index + 1} kept`, `保留第 ${session.decision.best_capture_index + 1} 张`)
      : tr('Preview · not analyzed', '预览 · 尚未分析');
    el('image-source').textContent = session ? state.samples.find(s => s.id === session.sample_id)?.source ?? session.device : sample && inputMode === 'sample' ? sample.source : '';
    el('viewer-original').hidden = !capture || isCompare || Boolean(preview);
    if (capture) el('viewer-original').href = capture.image_url;
    if (!session) el('budget').textContent = inputMode === 'sample' && sample ? tr('Existing sample photograph', '既有样例照片') : tr('Waiting for the first input', '等待首张输入');
    updateSlider();
    updateDisc();
  }
  function renderGuidance() {
    const {session} = state;
    if (!session?.captures.length) return;
    const selectedIndex = session.decision.best_capture_index;
    const selected = session.captures[selectedIndex], active = selected.active_quality;
    const suggested = session.decision.action === 'retake';
    el('guidance-title').textContent = suggested ? actionName(active?.recommended_action) : tr('Review the current image', '查看当前图像');
    el('guidance-score-label').textContent = tr(`Photo ${selectedIndex + 1} selection score`, `第 ${selectedIndex + 1} 张照片选优分`);
    el('guidance-score').replaceChildren(document.createTextNode(scoreText(selectionScore(selected)) + ' '));
    const unit = document.createElement('small'); unit.textContent = '/ 100'; el('guidance-score').append(unit);
    el('action-scores').replaceChildren();
    Object.entries(active?.action_gains ?? {}).filter(([, gain]) => Number.isFinite(gain)).sort((a, b) => b[1] - a[1]).forEach(([key, gain]) => {
      const best = suggested && key === active.recommended_action;
      const row = document.createElement('div'); row.className = `action-row${best ? ' best' : ''}`;
      const label = document.createElement('span'); label.textContent = actionName(key);
      if (best) {const note = document.createElement('span'); note.className = 'suggested'; note.textContent = tr('Suggested', '推荐'); label.append(note);}
      const value = document.createElement('strong'); value.textContent = gainPoints(gain);
      row.append(label, value); el('action-scores').append(row);
    });
    el('guidance-advice').textContent = suggested ? actionAdvice(active) : tr('The current result is ready. Review it or add another photograph.', '当前结果已生成，可查看结果或继续追加照片。');
    el('first-recorded-score').textContent = scoreText(selectionScore(session.captures[0])) + ' / 100';
  }
  function renderResult() {
    const {session} = state;
    if (!session?.captures.length) return;
    const count = session.captures.length, selectedIndex = session.decision.best_capture_index;
    const selected = session.captures[selectedIndex];
    const ungradable = session.decision.triage?.disposition === 'further_imaging_or_exam';
    const positive = session.decision.result === 'screen_positive';
    el('result-pane').querySelector('h2').textContent = session.closed
      ? tr('Session finished', '采集记录已完成') : tr('View the selected photo result', '查看保留照片的结果');
    el('decision-title').textContent = tr(`Result for photo ${selectedIndex + 1}${session.closed ? ' · Session finished' : ''}`, `第 ${selectedIndex + 1} 张照片的结果${session.closed ? ' · 记录已完成' : ''}`);
    el('decision-result').textContent = ungradable ? tr('Image ungradable', '图像无法可靠判读')
      : positive ? tr('Research screen: positive', '研究筛查：阳性') : tr('Research screen: negative', '研究筛查：阴性');
    el('decision-result').className = ungradable ? 'ungradable' : positive ? 'positive' : 'negative';
    el('screen-score').hidden = ungradable;
    el('model-score').textContent = selected.disease.score.toFixed(3);
    el('model-cutoff').textContent = selected.disease.threshold.toFixed(3);
    el('comparison-panel').hidden = stage !== 3 || count < 2;
    if (count > 1) {
      const before = selectionScore(session.captures[0]), after = selectionScore(selected);
      el('score-before').textContent = scoreText(before);
      el('score-after').textContent = scoreText(after);
      const difference = Number.isFinite(before) && Number.isFinite(after) ? gainPoints(after - before) : '—';
      el('score-difference').textContent = tr(`First → kept photo ${selectedIndex + 1} · ${difference}`, `首张 → 保留第 ${selectedIndex + 1} 张 · ${difference}`);
    }
  }
  function render(nextState) {
    state = nextState;
    const {session, working, connection, samples} = state;
    const count = session?.captures.length ?? 0;
    const canRetake = Boolean(session && !session.closed && count < 1 + session.max_retakes);
    if (!count) stage = 0;
    if (stage === 2 && !canRetake) stage = 3;
    const sample = renderSamples(samples);
    el('first-input').hidden = stage !== 0;
    el('guidance-pane').hidden = stage !== 1;
    el('retake-pane').hidden = stage !== 2;
    el('result-pane').hidden = stage !== 3;
    el('initial-choice').hidden = Boolean(session);
    el('first-recorded').hidden = !count;
    el('sample-panel').hidden = Boolean(session) || inputMode !== 'sample';
    if (!el('sample-panel').hidden) el('sample-panel').open = true;
    el('metadata-panel').hidden = Boolean(session) || inputMode !== 'upload';
    const userInput = Boolean(session && !session.sample_id && canRetake && (stage === 0 && !count || stage === 2));
    el('upload-block').hidden = !userInput;
    el('upload-zone').hidden = !userInput;
    el('retake-controls').hidden = !userInput || !count;
    const sampleRetake = Boolean(stage === 2 && session?.sample_id && count === 1 && canRetake && state.samples.find(s => s.id === session.sample_id)?.retake);
    el('sample-retake').hidden = !sampleRetake;
    el('retake-file').hidden = !sampleRetake;
    el('sample-retake-note').hidden = !sampleRetake;
    el('prepare-retake').hidden = !canRetake;
    el('result-retake').hidden = !canRetake;
    el('sample-select').disabled = working || connection !== 'ready';
    el('run-sample').disabled = working || connection !== 'ready' || !sample;
    el('browse-samples').disabled = working || connection !== 'ready' || !samples.length;
    el('close-sample-browser').disabled = false;
    document.querySelectorAll('[data-input-mode]').forEach(button => button.classList.toggle('active', button.dataset.inputMode === inputMode));
    document.querySelectorAll('[data-workbench-stage]').forEach(button => {
      const index = Number(button.dataset.workbenchStage), li = button.parentElement;
      li.classList.toggle('current', index === stage);
      li.classList.toggle('done', index < stage && count > 0);
      button.disabled = working || index > 0 && !count || index === 2 && !canRetake;
      if (index === stage) button.setAttribute('aria-current', 'step'); else button.removeAttribute('aria-current');
    });
    el('analysis-status').textContent = working ? tr('Analyzing…', '正在分析…') : connection === 'ready'
      ? tr('Local analysis', '本机分析') : connection === 'missing' ? tr('Models unavailable', '模型不可用') : tr('Service offline', '服务未连接');
    el('workbench-board').setAttribute('aria-busy', String(working));
    renderGuidance(); renderResult(); renderViewer(sample);
    fitWindow();
  }
  document.querySelectorAll('[data-workbench-stage]').forEach(button => button.addEventListener('click', () => selectStage(Number(button.dataset.workbenchStage))));
  document.querySelectorAll('[data-input-mode]').forEach(button => button.addEventListener('click', () => {inputMode = button.dataset.inputMode; clearPreview(); emit('workbench-stage', {stage: 0});}));
  el('sample-select').addEventListener('change', event => {picked = event.target.value; emit('workbench-stage', {stage: 0});});
  el('run-sample').addEventListener('click', () => emit('workbench-sample', {id: picked}));
  el('browse-samples').addEventListener('click', () => el('sample-browser').showModal());
  el('close-sample-browser').addEventListener('click', () => el('sample-browser').close());
  el('sample-browser').addEventListener('click', event => {
    if (event.target !== el('sample-browser')) return;
    const bounds = event.target.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) event.target.close();
  });
  el('prepare-retake').addEventListener('click', () => selectStage(2));
  el('result-retake').addEventListener('click', () => selectStage(2));
  el('view-result').addEventListener('click', () => selectStage(3));
  el('to-guidance').addEventListener('click', () => selectStage(1));
  el('toggle-comparison').addEventListener('click', () => {compare = !compare; emit('workbench-stage', {stage});});
  el('comparison-slider').addEventListener('input', updateSlider);
  el('viewer-image').addEventListener('load', updateDisc);
  // Keep the longer comparison explanation with the existing model details.
  const comparisonDetails = el('comparison-details').parentElement;
  document.querySelector('.technical-details').append(comparisonDetails);
  new ResizeObserver(updateDisc).observe(el('viewer'));
  new ResizeObserver(fitWindow).observe(el('workbench-board'));
  window.addEventListener('resize', fitWindow);
  document.querySelectorAll('details').forEach(details => details.addEventListener('toggle', fitWindow));
  document.fonts.ready.then(fitWindow);
  return {
    render,
    capture(record) {clearPreview(); stage = record.closed || record.captures.length > 1 || !record.max_retakes ? 3 : 1; compare = record.captures.length > 1;},
    newSession() {clearPreview(); stage = 0; compare = false; inputMode = 'upload';},
    sample(sample) {if (el('sample-browser').open) el('sample-browser').close(); picked = sample.id; inputMode = 'sample'; stage = 0; compare = false; clearPreview(); if (state) render(state);},
    singlePhoto() {compare = false;},
    focusPane() {
      const heading = el(['first-input', 'guidance-pane', 'retake-pane', 'result-pane'][stage]).querySelector('h2');
      heading.tabIndex = -1;
      heading.focus({preventScroll: true});
      if (matchMedia('(max-width: 650px)').matches) heading.scrollIntoView({block: 'start'});
    },
    preview(file) {clearPreview(); preview = {source: URL.createObjectURL(file), objectURL: true}; if (state) render(state);},
    clearPreview,
    restore(record) {stage = record.closed || record.captures.length > 1 || !record.max_retakes ? 3 : record.captures.length ? 1 : 0; compare = record.captures.length > 1;}
  };
})();
