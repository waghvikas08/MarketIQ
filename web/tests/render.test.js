import test from 'node:test';
import assert from 'node:assert/strict';
import React from 'react';
import { renderToString } from 'react-dom/server';
import { createServer } from 'vite';

test('Vite-rendered MarketIQ app mounts its initial sample dashboard shell', async () => {
  const server = await createServer({
    configFile: new URL('../vite.config.js', import.meta.url).pathname,
    server: { middlewareMode: true },
    optimizeDeps: { noDiscovery: true, include: [] },
    appType: 'custom',
  });
  try {
    const { default: App } = await server.ssrLoadModule('/src/App.jsx');
    const markup = renderToString(React.createElement(App));
    assert.ok(markup.includes('MarketIQ'));
    assert.ok(markup.includes('MarketIQ synthetic sample'));
    assert.ok(markup.includes('Explore dashboard'));
  } finally {
    await server.close();
  }
});
