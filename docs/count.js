// One event per tab session. Never send a user ID, URL, input or result.
(() => {
  const nav = navigator;
  if (location.origin !== 'https://natezhn.github.io' || nav.doNotTrack === '1' ||
      nav.globalPrivacyControl || nav.webdriver || location.hash === '#nocount') return;
  function count(event) {
    const key = 'bucketbrief:' + event;
    try {
      if (sessionStorage.getItem(key)) return;
      sessionStorage.setItem(key, '1');
      fetch('https://bucketbrief-interest.tiledmask129.chatgpt.site/api/count', {
        method: 'POST', body: event, credentials: 'omit', referrerPolicy: 'origin',
        redirect: 'error', keepalive: true
      }).catch(() => {});
    } catch { /* Storage blocked. Leave the calculator alone. */ }
  }
  const page = document.body.dataset.page;
  if (page) {
    const visible = () => { if (!document.hidden) count(page); };
    visible();
    document.addEventListener('visibilitychange', visible);
  }
  document.addEventListener('input', e => {
    if (e.isTrusted && e.target.matches('input,select')) count('adjust');
  });
  document.addEventListener('click', e => {
    if (!e.isTrusted) return;
    const link = e.target.closest('a');
    if (link?.hostname === 'bucketbrief-interest.tiledmask129.chatgpt.site') count('feedback');
    if (link?.pathname.endsWith('/sample.json')) count('json');
    if (e.target.closest('#even,#burst')) count('adjust');
  });
})();
