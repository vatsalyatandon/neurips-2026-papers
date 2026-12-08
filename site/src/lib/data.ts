import fs from 'node:fs';
import path from 'node:path';

function find(rel: string): string {
  const candidates = [
    path.resolve(process.cwd(), rel),
    path.resolve(process.cwd(), 'site', rel),
  ];
  for (const c of candidates) if (fs.existsSync(c)) return c;
  throw new Error(`cannot find ${rel}; run scripts/build_data.py from the repo root`);
}

function read<T>(rel: string): T {
  return JSON.parse(fs.readFileSync(find(rel), 'utf8')) as T;
}

export const papers: any[] = read('src/data/papers.json');
export const lookups: any = read('src/data/lookups.json');
export const stats: any = read('src/data/stats.json');
export const institutions: any[] = read('src/data/institutions.json');

export const paperById = new Map<number, any>(papers.map((p) => [p.id, p]));
export const institutionByCanonical = new Map<string, any>(
  institutions.map((i: any) => [i.canonical, i]),
);
export const papersByInstitution = new Map<string, any[]>();
for (const p of papers) {
  const names = new Set<string>(
    (p.institutions || []).map((i: any) => i.canonical).filter(Boolean),
  );
  for (const name of names) {
    if (!papersByInstitution.has(name)) papersByInstitution.set(name, []);
    papersByInstitution.get(name)!.push(p);
  }
}
export const themeById = new Map<string, any>(
  (lookups.themes || []).map((t: any) => [t.id, t]),
);
export const topicById = new Map<string, any>(
  (lookups.topics || []).map((t: any) => [t.id, t]),
);
export const sessionByLabel = new Map<string, any>(
  (lookups.sessions || []).map((s: any) => [s.label, s]),
);

export function papersForTheme(id: string): any[] {
  return papers.filter((p) => p.theme === id);
}

export function papersForTopic(id: string): any[] {
  return papers.filter((p) => p.topic === id);
}

export function papersForSession(label: string): any[] {
  return papers.filter((p) => p.session === label);
}

export function sortPapers(list: any[]): any[] {
  const order: Record<string, number> = { Oral: 0, Spotlight: 1, Poster: 2, '': 3 };
  return list.slice().sort((a, b) =>
    (order[a.type] ?? 3) - (order[b.type] ?? 3) ||
    a.title.localeCompare(b.title));
}
