import { resolve } from 'path';
import { defineConfig } from 'vite';

/**
 * Vite plugin that preserves the local CSS cascade order in built HTML:
 * external stylesheets -> variables -> paper -> main/landing -> inline <style>.
 */
function preserveCssCascadeOrder() {
  const rank = (tag) => {
    if (/href=["']https?:\/\//i.test(tag)) return 0;
    if (/variables[-.]/i.test(tag)) return 1;
    if (/paper[-.]/i.test(tag)) return 2;
    if (/(?:main|landing)[-.]/i.test(tag)) return 3;
    return 4;
  };

  return {
    name: 'preserve-css-cascade-order',
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        const headMatch = html.match(/<head\b[^>]*>([\s\S]*?)<\/head>/i);
        if (!headMatch) return html;

        const headOpenEnd = headMatch.index + headMatch[0].indexOf('>') + 1;
        const headCloseStart = headMatch.index + headMatch[0].lastIndexOf('</head>');
        const headContent = html.slice(headOpenEnd, headCloseStart);

        const linkRegex = /[ \t]*<link\b[^>]*rel=["']stylesheet["'][^>]*>[ \t]*\r?\n?/gi;
        const links = [];
        const withoutLinks = headContent.replace(linkRegex, (match) => {
          links.push(match.trim());
          return '';
        });

        if (links.length === 0) return html;

        links.sort((a, b) => rank(a) - rank(b));
        const sortedLinksBlock = links.map((l) => `  ${l}`).join('\n');

        const styleIdx = withoutLinks.search(/[ \t]*<style\b/i);
        let newHeadContent;
        if (styleIdx !== -1) {
          newHeadContent =
            withoutLinks.slice(0, styleIdx) +
            sortedLinksBlock +
            '\n' +
            withoutLinks.slice(styleIdx);
        } else {
          const trimmedEnd = withoutLinks.replace(/\s*$/, '');
          newHeadContent = `${trimmedEnd}\n${sortedLinksBlock}\n`;
        }

        return html.slice(0, headOpenEnd) + newHeadContent + html.slice(headCloseStart);
      },
    },
  };
}

/**
 * Vite plugin that appends a per-build cache-busting query param to /assets/js/*
 * script URLs in built HTML so browsers and CDNs fetch fresh JS on every deploy.
 */
function bustJsAssetCache() {
  const buildId = Date.now().toString(36);
  return {
    name: 'bust-js-asset-cache',
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        return html.replace(
          /\/assets\/js\/([^"?]+)(\?v=[^"]*)?/g,
          `/assets/js/$1?v=${buildId}`,
        );
      },
    },
  };
}

export default defineConfig({
  plugins: [preserveCssCascadeOrder(), bustJsAssetCache()],
  root: 'frontend',
  publicDir: false,
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        ws: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'frontend/index.html'),
        home: resolve(__dirname, 'frontend/home.html'),
        latest: resolve(__dirname, 'frontend/latest.html'),
        trending: resolve(__dirname, 'frontend/trending.html'),
        article: resolve(__dirname, 'frontend/article.html'),
        factcheck: resolve(__dirname, 'frontend/factcheck.html'),
        about: resolve(__dirname, 'frontend/about.html'),
        profile: resolve(__dirname, 'frontend/profile.html'),
        bookmarks: resolve(__dirname, 'frontend/bookmarks.html'),
        login: resolve(__dirname, 'frontend/login.html'),
        register: resolve(__dirname, 'frontend/register.html'),
        privacy: resolve(__dirname, 'frontend/privacy.html'),
        terms: resolve(__dirname, 'frontend/terms.html'),
        notfound: resolve(__dirname, 'frontend/404.html'),
      },
    },
  },
});
