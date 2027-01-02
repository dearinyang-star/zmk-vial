// 키캡 표기와 바인딩 설명 테스트
import assert from 'node:assert/strict';
import test from 'node:test';
import { capKey, describeBinding } from '../web/key-labels.mjs';

test('every ZMK alias of a key gets the same short label', () => {
  for (const [label, codes] of Object.entries({
    '⌫': ['BACKSPACE', 'BSPC', 'BKSP'], '↵': ['ENTER', 'RET', 'RETURN'], Esc: ['ESCAPE', 'ESC'],
    '/': ['SLASH', 'FSLH'], "'": ['SINGLE_QUOTE', 'SQT'], LGUI: ['LEFT_COMMAND', 'LCMD', 'LGUI'], 1: ['N1', 'NUMBER_1'],
  })) {
    for (const code of codes) assert.equal(capKey(code), label, code);
  }
});

test('modified keys show the typed symbol or a short prefix', () => {
  assert.equal(capKey('LS(SINGLE_QUOTE)'), '"');
  assert.equal(capKey('LS(N1)'), '!');
  assert.equal(capKey('EXCL'), '!');
  assert.equal(capKey('LS(E)'), '⇧E');
  assert.equal(capKey('LS(LG(N4))'), '⇧⌘4');
  assert.equal(capKey('UNKNOWN_KEY'), 'UNKNOWN_KEY');
  assert.equal(capKey(), '');
});

test('bindings are described in plain words', () => {
  const layers = [{ label: 'Base' }, { label: 'NUM' }];
  assert.equal(describeBinding('&lt 1 LS(LG(N4))', null, layers), 'Tap Shift+GUI+4, hold for NUM');
  assert.equal(describeBinding('&mt LEFT_COMMAND ESC', null, layers), 'Tap Esc, hold LGUI');
  assert.equal(describeBinding('&mo 1', null, layers), 'Turns on NUM while held');
  assert.equal(describeBinding('&mo 7', null, layers), 'Turns on layer 7 while held');
  assert.equal(describeBinding('&kp BSPC', null, layers), 'Sends Backspace');
  assert.equal(describeBinding('&hm LSHFT A', { kind: 'hold-tap', hold: 'kp', tap: 'kp', name: 'hm' }, layers), 'Tap A, hold LShift');
  assert.equal(describeBinding('&kp', null, layers), '');
  assert.equal(describeBinding('', null, layers), '');
});
