import { confirmAction } from '/dialogs.mjs';
import { Component, h } from '/vendor/preact.module.js';

const enums = { flavor: ['hold-preferred', 'balanced', 'tap-preferred', 'tap-unless-interrupted'],
  'toggle-mode': ['flip', 'on', 'off'] };
const hints = { bindings: '&kp A &kp B', mods: '<(MOD_LSFT | MOD_RSFT)>', 'keep-mods': '<MOD_LSFT>',
  'usage-pages': '<HID_USAGE_KEY HID_USAGE_CONSUMER>', 'hold-trigger-key-positions': '<0 1 2>',
  'x-input-code': '<INPUT_REL_X>', 'y-input-code': '<INPUT_REL_Y>' };
const punctuation = {' ':'SPACE', '\n':'RET', '\t':'TAB', '.':'DOT', ',':'COMMA', '-':'MINUS', '_':'LS(MINUS)',
  '/':'FSLH', '?':'LS(FSLH)', ':':'LS(SEMI)', ';':'SEMI', '!':'LS(N1)', '@':'LS(N2)', '#':'LS(N3)',
  '$':'LS(N4)', '%':'LS(N5)', '^':'LS(N6)', '&':'LS(N7)', '*':'LS(N8)', '(':'LS(N9)', ')':'LS(N0)',
  '+':'LS(EQUAL)', '=':'EQUAL', '[':'LBKT', ']':'RBKT', '{':'LS(LBKT)', '}':'LS(RBKT)',
  '"':'LS(SQT)', "'":'SQT', '\\':'BSLH', '|':'LS(BSLH)', '`':'GRAVE', '~':'LS(GRAVE)',
  '<':'LS(COMMA)', '>':'LS(DOT)'};

function makeTextMacro(text) {
  return [...text.replace(/\r\n/g, '\n')].map(char => {
    if (/[A-Z]/.test(char)) return `&kp LS(${char})`;
    if (/[a-z]/.test(char)) return `&kp ${char.toUpperCase()}`;
    if (/\d/.test(char)) return `&kp N${char}`;
    return punctuation[char] ? `&kp ${punctuation[char]}` : '';
  });
}

const fresh = () => ({ kind: 'tap-dance', name: '', id: '', fields: {}, operation: 'create', text: '' });

export class BehaviorCatalog extends Component {
  state = fresh();

  open(item, mode) {
    this.setState(item ? { ...fresh(), kind: item.kind, name: mode === 'create' ? `${item.name} copy`.slice(0, 48) : item.name,
      id: mode === 'create' ? `${item.id.slice(0, 53)}_copy` : item.id, fields: item.fields, operation: mode } : fresh());
  }

  field(name, value) {
    this.setState(({ fields }) => ({ fields: { ...fields, [name]: value } }));
  }

  appendBinding(value) {
    const bindings = this.state.fields.bindings?.trim() || '';
    this.field('bindings', bindings.endsWith('>') ? `${bindings}, <${value}>` : `${bindings} ${value}`.trim());
  }

  fieldControl(name) {
    const { fields, kind } = this.state;
    if (this.props.model.booleans.includes(name)) {
      return h('label', { key: name, class: 'combo-release' },
        h('input', { type: 'checkbox', checked: fields[name] === true, onChange: e => this.field(name, e.target.checked) }), name);
    }
    const value = fields[name] || '';
    if (enums[name]) {
      return h('label', { key: name }, name, h('select', { 'aria-label': name, value: value.replace(/^"|"$/g, ''),
        onChange: event => this.field(name, event.target.value) }, h('option', { value: '' }, 'Source default'),
      ...enums[name].map(option => h('option', { key: option, value: option }, option))));
    }
    return h('label', { key: name }, name, h(['bindings', 'text'].includes(name) ? 'textarea' : 'input', { value, rows: 3,
      placeholder: name === 'bindings' && kind === 'hold-tap' ? '<&kp>, <&kp>' : hints[name],
      spellcheck: false, onInput: e => this.field(name, e.target.value) }));
  }

  bindingSequence(kind, value) {
    const raw = value || '';
    if (/[/*#]/.test(raw)) return null;
    const cells = [...raw.matchAll(/<([^<>]*)>/g)];
    const list = cells.length ? cells.flatMap(match => match[1].trim().split(/\s+(?=&)/))
      : raw.trim() ? raw.trim().split(/\s+(?=&)/) : [];
    const update = (entries) => this.field('bindings', entries.map(item => `<${item}>`).join(', '));
    const swap = (index, next) => {
      const entries = list.slice();
      [entries[index], entries[next]] = [entries[next], entries[index]];
      update(entries);
    };
    return h('details', { class: 'behavior-details' }, h('summary', null, 'Edit action sequence'),
      ...list.map((binding, index) => h('div', { class: 'layer-tools-row', key: index },
        h('label', null, kind === 'hold-tap' ? ['Hold behavior', 'Tap behavior'][index] :
          kind === 'tap-dance' ? `${index + 1} tap${index ? 's' : ''}` : `Action ${index + 1}`,
          h('input', { value: binding, onInput: e => update(list.map((value, i) => i === index ? e.target.value : value)) })),
        h('button', { type: 'button', disabled: index === 0, 'aria-label': `Move action ${index + 1} earlier`,
          onClick: () => swap(index, index - 1) }, '↑'),
        h('button', { type: 'button', disabled: index >= list.length - 1, 'aria-label': `Move action ${index + 1} later`,
          onClick: () => swap(index, index + 1) }, '↓'),
        h('button', { type: 'button', 'aria-label': `Remove action ${index + 1}`, onClick: () => update(list.filter((_, i) => i !== index)) }, 'Remove'))),
      h('button', { type: 'button', disabled: kind === 'hold-tap' && list.length >= 2,
        onClick: () => update([...list, kind === 'hold-tap' ? '&kp' : '&kp A']) }, 'Add action'));
  }

  render({ model, busy, onSave, renderPositions }, { kind, name, id, fields, operation, text }) {
    if (!model?.schemas) return h('p', { class: 'hint' }, 'Select a keymap to edit behavior properties.');
    const schema = model.schemas[kind];
    const shown = schema[2].filter(field => operation !== 'override' || field !== 'bindings');
    const textMacro = makeTextMacro(text);
    return h('div', { class: 'combo-editor' }, h('section', { class: 'panel combo-library' },
      h('div', { class: 'section-top' }, h('h2', null, 'Behavior definitions'),
        h('button', { disabled: busy, onClick: () => this.open(null) }, 'New definition')),
      ...model.entries.map(item => h('div', { key: item.id, class: 'actions' },
        h('button', { disabled: busy, 'aria-pressed': operation === 'update' && id === item.id,
          onClick: () => this.open(item, 'update') }, `${item.name} (${item.uses})`),
        h('button', { disabled: busy, 'aria-label': `Duplicate ${item.name}`, onClick: () => this.open(item, 'create') }, 'Duplicate'))),
      h('label', null, 'Override a built-in behavior', h('select', { value: operation === 'override' ? id : '', disabled: busy,
        onChange: event => {
          const selected = event.target.value;
          if (selected) this.open({ id: selected, name: selected, kind: model.builtins[selected],
            fields: model.overrides[selected] || {} }, 'override');
          else this.open(null);
        } }, h('option', { value: '' }, 'Choose a behavior'), ...Object.keys(model.builtins).map(label =>
        h('option', { key: label, value: label }, `&${label}`))))),
    h('section', { class: 'panel combo-workspace' }, h('h2', null, operation === 'override' ? `Override &${id}` : schema[0]),
      h('form', { onSubmit: async event => {
        event.preventDefault();
        const saved = await onSave({ action: 'behavior-properties', operation, behavior: { id, name, kind, fields } });
        if (saved && operation !== 'override') this.open(saved.behaviorCatalog.entries.find(item => item.id === id), 'update');
      } }, h('fieldset', { class: 'combo-fields', disabled: busy },
        operation === 'create' && h('label', null, 'Behavior type', h('select', { value: kind, 'aria-label': 'Behavior type',
          onChange: e => this.setState({kind: e.target.value, fields: {}}) }, ...Object.entries(model.schemas).map(([key, schema]) =>
          h('option', { key, value: key }, schema[0])))),
        operation !== 'override' && h('div', { class: 'combo-options' },
          h('label', null, 'Display name', h('input', { value: name, required: true, maxLength: 48, onInput: e => this.setState({name: e.target.value}) })),
          h('label', null, 'Devicetree label', h('input', { value: id, required: true, maxLength: 63, readOnly: operation !== 'create',
            pattern: '[A-Za-z_][A-Za-z0-9_]*', onInput: e => this.setState({id: e.target.value}) }))),
        ...shown.map(field => this.fieldControl(field)),
        shown.includes('bindings') && this.bindingSequence(kind, fields.bindings),
        shown.includes('hold-trigger-key-positions') && renderPositions(fields['hold-trigger-key-positions'],
          positions => this.field('hold-trigger-key-positions', positions.length ? `<${positions.join(' ')}>` : '')),
        kind.startsWith('macro') && h('details', { class: 'behavior-details' }, h('summary', null, 'Macro shortcuts'),
          h('div', { class: 'groups' }, ...['macro_tap', 'macro_press', 'macro_release', 'macro_pause_for_release',
            'macro_wait_time 50', 'macro_tap_time 20', ...(kind === 'macro' ? [] : ['macro_param_1to1', 'macro_param_1to2']),
            ...(kind === 'macro-two-param' ? ['macro_param_2to1', 'macro_param_2to2'] : [])].map(command =>
            h('button', { key: command, type: 'button', onClick: () => this.appendBinding(`&${command}`) }, command))),
          h('label', null, 'Text to type (US layout)', h('textarea', { rows: 2, value: text, onInput: e => this.setState({text: e.target.value}) })),
          h('button', { type: 'button', disabled: !text || textMacro.includes(''),
            onClick: () => this.appendBinding(`&macro_tap ${textMacro.join(' ')}`) }, 'Append text'))),
      h('div', { class: 'actions' }, h('button', { class: 'primary', disabled: busy }, 'Save definition'),
        operation === 'update' && h('button', { type: 'button', disabled: busy, onClick: async () => {
          if (await confirmAction(`Delete ${name}?`) && await onSave({ action: 'behavior-properties', operation: 'remove', behavior: { id } })) this.open(null);
        } }, 'Delete definition')))));
  }
}
