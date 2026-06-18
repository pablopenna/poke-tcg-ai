import { defineConfig } from 'vite';
import cssInjectedByJsPlugin from 'vite-plugin-css-injected-by-js';
import { viteSingleFile } from 'vite-plugin-singlefile';

// Produces a single self-contained dist/index.html (all JS/CSS inlined) so it can
// be embedded in an iframe srcdoc and fed replay data via postMessage. This mirrors
// the relevant parts of the kaggle-environments monorepo's shared base config.
export default defineConfig({
  base: './',
  build: {
    rollupOptions: {
      // Suppress "use client" directive warnings from MUI (used by core).
      onwarn(warning, warn) {
        if (
          warning.code === 'MODULE_LEVEL_DIRECTIVE' &&
          warning.message.includes('"use client"')
        ) {
          return;
        }
        warn(warning);
      },
    },
  },
  plugins: [cssInjectedByJsPlugin(), viteSingleFile()],
});
