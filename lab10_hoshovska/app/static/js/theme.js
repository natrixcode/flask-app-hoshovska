(function () {
  const root = document.documentElement, button = document.getElementById('theme-toggle');
  const icon = document.getElementById('theme-icon');
  if (!button) return;
  function apply(theme) {
    root.dataset.theme = theme;
    if (icon) icon.textContent = theme === 'dark' ? '☀' : '☾';
    button.setAttribute('aria-label', theme === 'dark' ? 'Увімкнути світлу тему' : 'Увімкнути темну тему');
    button.title = theme === 'dark' ? 'Світла тема' : 'Темна тема';
  }
  let saved = 'light';
  try { saved = localStorage.getItem('shop-theme') || root.dataset.theme || 'light'; } catch (_) {}
  apply(saved);
  button.addEventListener('click', () => {
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    apply(next); try { localStorage.setItem('shop-theme', next); } catch (_) {}
  });
})();
