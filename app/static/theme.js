// Dark mode: applies the saved choice before the page paints, then wires the header switch.
(() => {
  const body = document.body, KEY = 'alkabir-dark';
  let dark = false;
  try { dark = localStorage.getItem(KEY) === '1'; } catch (e) {}
  const apply = () => {
    body.classList.toggle('dark', dark);
    body.classList.toggle('light', !dark);
    const b = document.getElementById('dark-toggle');
    if (b) { b.setAttribute('aria-pressed', dark); b.title = dark ? 'Light mode' : 'Dark mode'; }
  };
  apply();
  document.addEventListener('DOMContentLoaded', apply); // runs after alkabir.js resets the light class
  document.addEventListener('click', e => {
    if (!e.target.closest('#dark-toggle')) return;
    dark = !dark;
    try { localStorage.setItem(KEY, dark ? '1' : '0'); } catch (e) {}
    apply();
  });
})();