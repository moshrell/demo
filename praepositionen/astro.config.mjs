// @ts-check
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://moshrell.github.io',
  base: process.env.DEMO_BASE ?? '/demo/praepositionen/',
  trailingSlash: 'always',
  vite: { build: { assetsInlineLimit: 0 } },
});
