'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { notifyTotal } = require('../src/notify');

test('notifyTotal says whether the total was accepted', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => ({ ok: true }));
  const sent = await notifyTotal({ id: 'TEST-1', lines: [{ qty: 1, unitCents: 500 }] });
  assert.strictEqual(sent, true);
});
