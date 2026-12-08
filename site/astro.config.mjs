import { defineConfig } from 'astro/config';

// GitHub Pages project sites need BASE_PATH=/<repo>. A custom domain or local
// dev uses the default "/". SITE_URL is only used for canonical/OG metadata.
const base = process.env.BASE_PATH || '/';

export default defineConfig({
  site: process.env.SITE_URL || 'https://vatsalyatandon.github.io',
  base,
  output: 'static',
  trailingSlash: 'always',
  build: { format: 'directory' },
  compressHTML: true,
  vite: {
    build: { chunkSizeWarningLimit: 2000 },
  },
});
