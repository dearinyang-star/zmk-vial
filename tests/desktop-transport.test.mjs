import assert from 'node:assert/strict';
import test from 'node:test';
import { createTransport } from '../web/desktop-transport.mjs';

test('desktop requests use the command bridge and retain source diagnostics', async () => {
  const calls = [];
  const transport = createTransport({
    invoke: async (command, args) => {
      calls.push([command, args]);
      return {status: 422, body: {error: 'Fix syntax', diagnostics: [{line: 7, column: 2}]}};
    },
    fetcher: () => assert.fail('The desktop UI must use its command bridge'),
  });
  await assert.rejects(transport.request('/api/projects/sample/keymap', 'PUT', {source: '<'}),
    error => error.message === 'Fix syntax' && error.diagnostics[0].line === 7);
  assert.deepEqual(calls, [['desktop_request', {
    method: 'PUT', path: '/api/projects/sample/keymap', body: {source: '<'},
  }]]);
});

test('the web edition keeps its HTTP contract', async () => {
  const transport = createTransport({
    fetcher: async (path, request) => {
      assert.equal(path, '/api/projects');
      assert.equal(request.method, 'GET');
      return {status: 200, json: async () => ({projects: []})};
    },
  });
  assert.deepEqual(await transport.request('/api/projects'), {projects: []});
});
