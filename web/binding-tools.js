import { Component, h } from '/vendor/preact.module.js';
import { KeyPicker, keyName } from '/custom-behaviors.js';
import { hidKeycodes } from '/zmk-keycodes.js';

export const hidGroups = Object.fromEntries(Object.entries(hidKeycodes).map(([name, records]) =>
  [name, records.map(([code]) => code)]));
const descriptions = Object.fromEntries(Object.values(hidKeycodes).flat());
const keyAliases = {
  LANG1: '한영 한/영 한글 hangul hangeul korean',
  LANG2: '한자 hanja',
  C_VOL_UP: 'volume up raise volume', C_VOL_DN: 'volume down lower volume',
  C_MUTE: 'mute sound',
};
const matches = (value, query) => query.toLowerCase().trim().split(/\s+/)
  .every(part => value.toLowerCase().includes(part));
export const matchesKeycode = (code, query) =>
  matches([code, keyName(code), descriptions[code], keyAliases[code]].join(' '), query);
export const behaviorOptions = {
  '&trans': 'Transparent · use the binding on a lower layer', '&none': 'No action',
  '&mo 1': 'Momentary layer · active while held', '&tog 1': 'Toggle layer · switch on or off',
  '&lt 1 SPACE': 'Layer-Tap · hold for layer, tap for Space', '&mt LSHFT A': 'Mod-Tap · hold Shift, tap A',
  '&bt BT_SEL 0': 'Bluetooth · select profile 0', '&bt BT_CLR': 'Bluetooth · clear current pairing',
  '&out OUT_USB': 'Output · switch to USB', '&out OUT_BLE': 'Output · switch to Bluetooth',
  '&bootloader': 'Bootloader · enter firmware flashing mode', '&sys_reset': 'System reset · restart keyboard',
};
export const matchesBehavior = (binding, query) => matches(`${binding} ${behaviorOptions[binding]}`, query);

const commandGroups = {
  bt: ['Bluetooth', 'BT_SEL BT_CLR BT_CLR_ALL BT_NXT BT_PRV BT_DISC'],
  out: ['Output', 'OUT_BLE OUT_USB OUT_TOG OUT_NONE'],
  ext_power: ['External power', 'EP_ON EP_OFF EP_TOG'],
  bl: ['Backlight', 'BL_ON BL_OFF BL_TOG BL_INC BL_DEC BL_CYCLE BL_SET'],
  rgb_ug: ['RGB underglow', 'RGB_TOG RGB_ON RGB_OFF RGB_HUI RGB_HUD RGB_SAI RGB_SAD RGB_BRI RGB_BRD RGB_SPI RGB_SPD RGB_EFF RGB_EFR RGB_COLOR_HSB'],
  mkp: ['Mouse button', 'LCLK RCLK MCLK MB4 MB5'],
  mmv: ['Mouse movement', 'MOVE_UP MOVE_DOWN MOVE_LEFT MOVE_RIGHT'],
  msc: ['Mouse scroll', 'SCRL_UP SCRL_DOWN SCRL_LEFT SCRL_RIGHT'],
  kp: ['Key press', ''], kt: ['Toggle key', ''], sk: ['Sticky key', ''],
  mo: ['Momentary layer', ''], lt: ['Layer-tap', ''], tog: ['Toggle layer', ''], to: ['Switch layer', ''], sl: ['Sticky layer', ''],
  mt: ['Mod-Tap', ''], trans: ['Transparent', ''], none: ['No action', ''], caps_word: ['Caps Word', ''],
  key_repeat: ['Repeat key', ''], gresc: ['Grave Escape', ''], sys_reset: ['Reset', ''], soft_off: ['Soft Off', ''],
  bootloader: ['Bootloader', ''], studio_unlock: ['ZMK Studio unlock', ''],
};
const mods = { LC:'Left Ctrl', RC:'Right Ctrl', LS:'Left Shift', RS:'Right Shift', LA:'Left Alt', RA:'Right Alt',
  LG:'Left GUI', RG:'Right GUI' };
const keyActions = ['kp', 'kt', 'sk', 'lt', 'mt'];
const layerActions = ['mo', 'lt', 'tog', 'to', 'sl'];
const holdCodes = ['LCTRL', 'RCTRL', 'LSHFT', 'RSHFT', 'LALT', 'RALT', 'LGUI', 'RGUI'];

export class BindingTools extends Component {
  constructor(props) {
    super(props);
    const [ref, first, second] = (props.savedBinding || '').split(' ');
    const savedKind = ref.slice(1);
    const supported = keyActions.includes(savedKind) || layerActions.includes(savedKind);
    const kind = supported && (props.allowLayerActions !== false || !layerActions.includes(savedKind)) ? savedKind : 'kp';
    const layered = layerActions.includes(kind);
    const key = ['mt', 'lt'].includes(kind) ? second : keyActions.includes(savedKind) ? first : '';
    this.state = { kind, key: key || '', layer: layered && /^\d+$/.test(first) ? first : '0',
      modifiers: [], hold: kind === 'mt' ? first || 'LSHFT' : 'LSHFT', command: '', number: '0', color: '#ff0000' };
  }

  render({ groups, layers, busy, onPick, allowLayerActions = true }, { kind, key, layer, modifiers, hold, command, number, color }) {
    const [label, options] = commandGroups[kind];
    const commands = options ? options.split(' ') : [];
    const needsNumber = ['BT_SEL', 'BT_DISC', 'BL_SET'].includes(command);
    const effective = modifiers.reduceRight((value, modifier) => `${modifier}(${value})`, key);
    const rgb = command === 'RGB_COLOR_HSB' ? hsb(color) : '';
    const args = [layerActions.includes(kind) && layer, kind === 'mt' && hold, keyActions.includes(kind) && effective,
      command && (rgb || command), needsNumber && number].filter(part => part !== false && part !== '');
    return h('details', { class: 'behavior-details' }, h('summary', null, 'Compose a ZMK binding'),
      h('div', { class: 'layer-tools-grid' }, h('label', null, 'Behavior', h('select', { 'aria-label': 'Compose behavior', value: kind, disabled: busy,
        onChange: e => this.setState({kind: e.target.value, command: commandGroups[e.target.value][1].split(' ')[0], number: '0'}) },
      ...Object.entries(commandGroups).filter(([key]) => allowLayerActions || !layerActions.includes(key))
        .map(([key, [name]]) => h('option', { key, value: key }, name)))),
      layerActions.includes(kind) && h('label', null, 'Target layer', h('select', { value: layer, disabled: busy,
        onChange: e => this.setState({layer:e.target.value}) }, ...layers.map((item, index) => h('option', { key:index, value:index }, item.label)))),
      kind === 'mt' && h('div', null,
        h('label', null, 'Hold keycode', h('input', { value: hold, disabled: busy, onInput: e => this.setState({hold:e.target.value}) })),
        h('div', { class: 'groups', role: 'group', 'aria-label': 'Hold modifier' },
          ...Object.values(mods).map((name, index) => h('button', { key: holdCodes[index], type: 'button',
            disabled: busy, 'aria-pressed': hold === holdCodes[index],
            onClick: () => this.setState({ hold: holdCodes[index] }) }, name)))),
      keyActions.includes(kind) && h('div', null,
        kind === 'mt' && h('p', { class: 'hint' }, 'Tap keycode and modifiers'),
        h('div', { class: 'groups', role: 'group', 'aria-label': kind === 'mt' ? 'Tap modifiers' : 'Modifier keys' }, ...Object.entries(mods).map(([code, name]) =>
          h('button', { key:code, type:'button', disabled:busy, 'aria-pressed': modifiers.includes(code), onClick: () =>
            this.setState({modifiers: modifiers.includes(code) ? modifiers.filter(modifier => modifier !== code) : [...modifiers, code]}) }, name))),
        h(KeyPicker, { groups, value:key, disabled:busy, onPick:value => this.setState({key:value}) })),
      commands.length > 0 && h('label', null, `${label} command`, h('select', { value:command, disabled: busy,
        onChange: e => this.setState({command:e.target.value}) }, ...commands.map(value => h('option', { key:value, value }, value)))),
      needsNumber && h('label', null, command === 'BL_SET' ? 'Brightness' : 'Bluetooth profile', h('input', { type:'number',
        min:0, max:command === 'BL_SET' ? 100 : 4, value:number, disabled:busy, onInput:e => this.setState({number:e.target.value}) })),
      rgb && h('label', null, 'RGB color', h('input', { type:'color', value:color, disabled:busy, onInput:e => this.setState({color:e.target.value}) })),
      h('button', { type:'button', disabled: busy || (keyActions.includes(kind) && !key.trim()) ||
        (kind === 'mt' && !hold.trim()) ||
        (needsNumber && (!/^\d+$/.test(number) || Number(number) > (command === 'BL_SET' ? 100 : 4))),
        onClick: () => onPick([`&${kind}`, ...args].join(' ')) }, 'Use this binding')));
  }
}

function hsb(color) {
  const [r, g, b] = color.slice(1).match(/../g).map(value => parseInt(value, 16) / 255);
  const max = Math.max(r, g, b), delta = max - Math.min(r, g, b);
  const hue = !delta ? 0 : max === r ? (g - b) / delta : max === g ? 2 + (b - r) / delta : 4 + (r - g) / delta;
  return `RGB_COLOR_HSB(${Math.round((360 + hue * 60) % 360) % 360},${Math.round(max ? delta/max*100 : 0)},${Math.round(max*100)})`;
}
