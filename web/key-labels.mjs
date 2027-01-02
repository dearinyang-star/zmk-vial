// 키코드와 바인딩을 키캡 표기와 쉬운 설명으로 바꾸는 도우미
import { keycodeDescription } from './zmk-keycodes.js';

const labels = {
  LCTRL: 'LCtrl', RCTRL: 'RCtrl', LSHFT: 'LShift', RSHFT: 'RShift', LALT: 'LAlt', RALT: 'RAlt', LGUI: 'LGUI', RGUI: 'RGUI',
  SPACE: 'Space', BSPC: '⌫', RET: '↵', ESC: 'Esc', TAB: 'Tab', CAPS: 'Caps', DEL: 'Del', INS: 'Ins',
  HOME: 'Home', END: 'End', PG_UP: 'PgUp', PG_DN: 'PgDn', LEFT: '←', DOWN: '↓', UP: '↑', RIGHT: '→',
  PSCRN: 'PrtSc', SLCK: 'ScrLk', PAUSE_BREAK: 'Pause',
  MINUS: '-', EQUAL: '=', LBKT: '[', RBKT: ']', BSLH: '\\', SEMI: ';', SQT: "'", GRAVE: '`', COMMA: ',', DOT: '.', FSLH: '/',
  C_VOL_UP: 'Vol+', C_VOL_DN: 'Vol−', C_MUTE: 'Mute', C_PP: 'Play', C_NEXT: 'Next', C_PREV: 'Prev',
  ...Object.fromEntries([...'1234567890'].map((digit) => [`N${digit}`, digit])),
};
const spoken = { '⌫': 'Backspace', '↵': 'Enter', '←': 'Left', '↓': 'Down', '↑': 'Up', '→': 'Right' };
// ZMK gives one key several names, such as RET and ENTER. The HID description is shared by all of them.
const byDescription = Object.fromEntries(Object.entries(labels)
  .map(([code, label]) => [keycodeDescription(code), label]).filter(([description]) => description));
const symbols = Object.fromEntries(Object.entries({
  '!': 'EXCLAMATION EXCL', '@': 'AT_SIGN AT', '#': 'HASH POUND', $: 'DOLLAR DLLR', '%': 'PERCENT PRCNT', '^': 'CARET',
  '&': 'AMPERSAND AMPS', '*': 'ASTERISK ASTRK STAR', '(': 'LEFT_PARENTHESIS LPAR', ')': 'RIGHT_PARENTHESIS RPAR',
  _: 'UNDERSCORE UNDER', '+': 'PLUS', '{': 'LEFT_BRACE LBRC', '}': 'RIGHT_BRACE RBRC', '|': 'PIPE', ':': 'COLON',
  '"': 'DOUBLE_QUOTES DQT', '~': 'TILDE', '<': 'LESS_THAN LT', '>': 'GREATER_THAN GT', '?': 'QUESTION QMARK',
}).flatMap(([symbol, codes]) => codes.split(' ').map((code) => [code, symbol])));
const shifted = Object.fromEntries([...'1234567890-=[]\\;\'`,./'].map((key, index) => [key, '!@#$%^&*()_+{}|:"~<>?'[index]]));
const modifiers = { S: ['⇧', 'Shift'], C: ['⌃', 'Ctrl'], A: ['⌥', 'Alt'], G: ['⌘', 'GUI'] };

export function capKey(code = '') {
  const [, modifier, inner] = code.match(/^[LR]([SCAG])\((.+)\)$/) || [];
  if (modifier) {
    const key = capKey(inner);
    return modifier === 'S' && shifted[key] || modifiers[modifier][0] + key;
  }
  return labels[code] || symbols[code] || byDescription[keycodeDescription(code)] || code;
}

function spokenKey(code = '') {
  const [, modifier, inner] = code.match(/^[LR]([SCAG])\((.+)\)$/) || [];
  if (modifier) return `${modifiers[modifier][1]}+${spokenKey(inner)}`;
  const label = capKey(code);
  return spoken[label] || label;
}

export function describeBinding(binding, custom, layers = []) {
  const [ref, first, second] = binding.trim().split(/\s+/);
  const layer = layers[first]?.label || `layer ${first}`;
  if (custom) {
    if (custom.kind === 'hold-tap' && custom.tap === 'kp' && custom.hold === 'kp' && first && second) {
      return `Tap ${spokenKey(second)}, hold ${spokenKey(first)}`;
    }
    return custom.name;
  }
  if (ref === '&trans') return 'Uses the key from a lower layer';
  if (ref === '&none') return 'Does nothing';
  if (!first) return '';
  if (ref === '&kp') return `Sends ${spokenKey(first)}`;
  if (ref === '&mo') return `Turns on ${layer} while held`;
  if (ref === '&to') return `Switches to ${layer}`;
  if (ref === '&tog') return `Turns ${layer} on or off`;
  if (ref === '&sl') return `Uses ${layer} for the next key`;
  if (ref === '&lt' && second) return `Tap ${spokenKey(second)}, hold for ${layer}`;
  if (ref === '&mt' && second) return `Tap ${spokenKey(second)}, hold ${spokenKey(first)}`;
  return '';
}
