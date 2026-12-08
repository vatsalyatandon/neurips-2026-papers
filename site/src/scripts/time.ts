/** Fill elements carrying data-utc with the reader's local time. */
export function renderReaderTimes(root: ParentNode = document): void {
  const fmt = new Intl.DateTimeFormat(undefined, {
    weekday: 'short', day: 'numeric', month: 'short',
    hour: '2-digit', minute: '2-digit', timeZoneName: 'short',
  });
  root.querySelectorAll<HTMLElement>('[data-utc]').forEach((el) => {
    if (el.dataset.readerDone === '1') return;
    const raw = el.dataset.utc;
    const d = raw ? new Date(raw) : null;
    if (!d || Number.isNaN(d.getTime())) return;
    el.textContent = fmt.format(d);
    el.title = d.toISOString();
    el.dataset.readerDone = '1';
  });
}

if (typeof document !== 'undefined') {
  const run = () => renderReaderTimes();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
  else run();
}
