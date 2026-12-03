(() => {
  const key = 'eye-sentinel-language';
  const preferred = new URLSearchParams(location.search).get('lang');
  let language;
  try { language = preferred || localStorage.getItem(key); } catch { language = preferred; }
  language = language === 'zh' ? 'zh' : 'en';
  const translate = (en, zh) => language === 'zh' ? zh : en;
  const text = [...document.querySelectorAll('[data-zh]')].map(node => [node, node.textContent]);
  const attributes = ['alt', 'placeholder', 'aria-label'];
  const translatedAttributes = attributes.flatMap(attribute =>
    [...document.querySelectorAll(`[data-zh-${attribute}]`)].map(node =>
      [node, attribute, node.getAttribute(attribute)]));
  const title = document.title;

  function render() {
    document.documentElement.lang = translate('en', 'zh-CN');
    document.title = translate(title, document.documentElement.dataset.zhTitle);
    text.forEach(([node, english]) => { node.textContent = translate(english, node.dataset.zh); });
    translatedAttributes.forEach(([node, attribute, english]) => {
      node.setAttribute(attribute, translate(english, node.getAttribute(`data-zh-${attribute}`)));
    });
    document.querySelectorAll('[data-language]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.language === language));
    });
    document.querySelectorAll('[data-language-link]').forEach(link => {
      const url = new URL(link.getAttribute('href'), location.href);
      url.searchParams.set('lang', language);
      link.href = url.href;
    });
  }

  window.eyeLocale = { translate, get language() { return language; } };
  document.querySelectorAll('[data-language]').forEach(button => {
    button.addEventListener('click', () => {
      language = button.dataset.language;
      try { localStorage.setItem(key, language); } catch { /* The page still switches. */ }
      // Clear the incoming override so a later refresh uses the user's selection.
      if (location.protocol !== 'file:' && new URLSearchParams(location.search).has('lang')) {
        const url = new URL(location.href);
        url.searchParams.set('lang', language);
        history.replaceState(null, '', url);
      }
      render();
      document.dispatchEvent(new Event('eye-language-change'));
    });
  });
  render();
})();
