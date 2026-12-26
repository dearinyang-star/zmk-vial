import assert from 'node:assert/strict';
import test from 'node:test';
import { layouts } from '../web/layout-catalog.mjs';
import { chooseLayout, positionKeys } from '../web/keyboard-layout.mjs';

test('catalog includes the 23 KeymapDB name and count combinations', () => {
  const expected = {
    naginata31: 31, ahokore34: 34, battoota30: 30, bgkeeb36: 36, 'charybdis-nano34': 34,
    chocofi34: 34, corne34: 34, corne36: 36, corne42: 42, diamond24: 24,
    ferris33: 33, ferris34: 34, 'glove80-70': 70, hummingbird26: 26, hummingbird30: 30,
    adv360pro36: 36, kyria50: 50, minidox36: 36, rollow34: 34, splaytoraid40: 40,
    temper36: 36, paintbrush8: 8, akohekohe26: 26,
  };
  assert.equal(layouts.length, 33);
  assert.equal(new Set(layouts.map(({ id }) => id)).size, layouts.length);
  for (const [id, count] of Object.entries(expected)) {
    assert.equal(layouts.find((item) => item.id === id)?.keys.length, count, id);
  }
  for (const layout of layouts) {
    const view = positionKeys(layout.keys);
    assert.equal(view.keys.length, layout.keys.length, layout.id);
    assert.ok(view.width > 0 && view.height > 0, layout.id);
    assert.ok(view.keys.every(({ x, y, w, h, angle }) =>
      [x, y, w, h, angle].every(Number.isFinite) && w > 0 && h > 0), layout.id);
    assert.equal(new Set(view.keys.map(({ x, y, angle }) => `${x}/${y}/${angle}`)).size, view.keys.length,
      `${layout.id} has distinct key centres`);
  }
});

test('matches Lily58 and Aurora Lily58 and preserves the inner and thumb position indices', () => {
  const layout = chooseLayout('config/lily58.keymap', [], 58);
  assert.equal(layout.id, 'lily58');
  assert.equal(layout.keys.length, 58);
  assert.equal(chooseLayout('config/shared.keymap', ['splitkb_aurora_lily58_left', 'splitkb_aurora_lily58_right'], 58), layout);
  assert.deepEqual(layout.keys.slice(42, 44), [[6, 2.75], [9.5, 2.75]]);
  assert.deepEqual(layout.keys.slice(53, 55), [[5.75, 4, 1, 1.5, 30, 6.25, 4.75], [9.75, 4, 1, 1.5, -30, 10.25, 4.75]]);
  assert.equal(chooseLayout('config/lily68.keymap', [], 68), null);
});

test('selects an exact model and binding count without guessing from count', () => {
  assert.equal(chooseLayout('config/corne_right.keymap', [], 42)?.id, 'corne42');
  assert.equal(chooseLayout('config/ʻākohekohe.keymap', [], 26)?.id, 'akohekohe26');
  assert.equal(chooseLayout('config/zmk.keymap', ['bgkeeb'], 36)?.id, 'bgkeeb36');
  assert.equal(chooseLayout('config/unknown.keymap', ['ahokore', 'temper'], 36), null);
  assert.equal(chooseLayout('config/unknown.keymap', [], 34), null);
  assert.equal(chooseLayout('config/ferris.keymap', ['ferris'], 33), null);
  assert.equal(chooseLayout('config/unknown.keymap', [], 33, 'ferris33')?.id, 'ferris33');
  assert.equal(chooseLayout('config/corne.keymap', [], 36, 'kyria50'), null);
  assert.equal(chooseLayout('config/corne.keymap', [], 36, 'grid'), null);
});

test('prefers the chosen project layout while keeping logical index order', () => {
  const native = [{ id: 'project-alt', keys: [[2, 1], [1, 1]], selected: true },
    { id: 'project-other', keys: [[1, 2], [1, 1]] }];
  assert.equal(chooseLayout('test.keymap', [], 2, 'auto', native), native[0]);
  assert.equal(chooseLayout('test.keymap', [], 2, 'project-other', native), native[1]);
  assert.ok(positionKeys(native[0].keys).keys[0].x > positionKeys(native[0].keys).keys[1].x);
});

test('includes the overhang after rotation around a noncentral origin', () => {
  const view = positionKeys([[2, 0, 2, 1, 90, 0, 0], [0, 0]]);
  assert.equal(view.width.toFixed(4), '2.0000');
  assert.equal(view.height.toFixed(4), '4.0000');
  assert.equal(view.keys[0].angle, 90);
  assert.equal(view.keys[0].y, 2.5);
});
