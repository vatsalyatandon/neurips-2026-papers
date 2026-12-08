/** Depth dial + source-sentence highlighting on a paper page. */
function init(): void {
  const root = document.querySelector<HTMLElement>('[data-paper-reading]');
  if (!root) return;

  const dial = root.querySelectorAll<HTMLButtonElement>('[data-depth]');
  const panels = root.querySelectorAll<HTMLElement>('[data-panel]');
  const sourcePanel = root.querySelector<HTMLElement>('[data-source-panel]');
  if (sourcePanel && window.matchMedia('(min-width: 900px)').matches) {
    sourcePanel.hidden = false;
    root.querySelector<HTMLButtonElement>('[data-source-toggle]')?.setAttribute('aria-expanded', 'true');
  }
  const show = (depth: string) => {
    dial.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.depth === depth)));
    panels.forEach((p) => { p.hidden = p.dataset.panel !== depth; });
  };
  dial.forEach((b) => b.addEventListener('click', () => show(b.dataset.depth || 'one')));

  let pinned = false;
  const clear = () => root.querySelectorAll('.s.hl').forEach((s) => s.classList.remove('hl'));
  const highlight = (indices: number[]) => {
    clear();
    const scope = root;
    for (const i of indices) {
      scope.querySelectorAll<HTMLElement>(`.s[data-i="${i}"]`).forEach((s) => s.classList.add('hl'));
    }
  };

  const openSources = () => {
    const panel = root.querySelector<HTMLElement>('[data-source-panel]');
    if (panel) panel.hidden = false;
    const toggle = root.querySelector<HTMLButtonElement>('[data-source-toggle]');
    if (toggle) toggle.setAttribute('aria-expanded', 'true');
  };

  root.querySelectorAll<HTMLButtonElement>('.summary-sentence').forEach((btn) => {
    let sources: number[] = [];
    try { sources = JSON.parse(btn.dataset.src || '[]'); } catch { sources = []; }
    const on = () => { if (!pinned) { highlight(sources); openSources(); } };
    const off = () => { if (!pinned) clear(); };
    btn.addEventListener('mouseenter', on);
    btn.addEventListener('focus', on);
    btn.addEventListener('mouseleave', off);
    btn.addEventListener('blur', off);
    btn.addEventListener('click', () => {
      if (pinned && btn.dataset.pinned === '1') {
        pinned = false;
        btn.dataset.pinned = '0';
        clear();
        return;
      }
      pinned = true;
      root.querySelectorAll('.summary-sentence').forEach((b) => { b.dataset.pinned = '0'; });
      btn.dataset.pinned = '1';
      highlight(sources);
      openSources();
      // On narrow screens, scroll the source panel into view.
      requestAnimationFrame(() => {
        const panel = root.querySelector<HTMLElement>('[data-source-panel]');
        if (panel && window.matchMedia('(max-width: 899px)').matches) {
          panel.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        }
      });
    });
  });

  const toggle = root.querySelector<HTMLButtonElement>('[data-source-toggle]');
  toggle?.addEventListener('click', () => {
    const panel = root.querySelector<HTMLElement>('[data-source-panel]');
    if (!panel) return;
    panel.hidden = !panel.hidden;
    toggle.setAttribute('aria-expanded', String(!panel.hidden));
  });

  if (location.hash === '#abstract') show('abstract');
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
else init();
