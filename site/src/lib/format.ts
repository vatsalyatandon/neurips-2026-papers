export function shortAuthors(authors: string[], n = 6): string {
  if (!authors?.length) return '';
  const head = authors.slice(0, n).join(', ');
  return authors.length > n ? `${head} +${authors.length - n} more` : head;
}

export function institutionLine(inst: any): string {
  const parts = [inst?.canonical || inst?.raw || ''];
  if (inst?.country && inst.country !== 'unknown') parts.push(inst.country);
  return parts.filter(Boolean).join(' · ');
}

export function typeClass(t: string): string {
  return t ? `t-${t.toLowerCase()}` : 't-none';
}

export function trim(s: string, n: number): string {
  if (!s) return '';
  return s.length <= n ? s : `${s.slice(0, n - 1).trimEnd()}…`;
}
