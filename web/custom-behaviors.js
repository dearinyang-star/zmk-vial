import { Component, h } from '/vendor/preact.module.js';
import { keycodeDescription } from '/zmk-keycodes.js';

export const behaviorNames = { macro: 'Macro', 'hold-tap': 'Hold-Tap', 'auto-shift': 'Auto Shift' };
export const behaviorTitle = (action) => action.typeName || behaviorNames[action.kind];
export const assignmentIncomplete = (action, values) => action?.kind === 'generic'
  ? Array.from({length: action.parameters}, (_, i) => values[`param${i}`]).some(value => !String(value ?? '').trim())
  : action?.kind === 'auto-shift' ? !values.key.trim()
    : action?.kind === 'hold-tap' && ['hold', 'tap'].some(slot => !String(values[slot]).trim());
const descriptions = {
  macro: 'Run a sequence of key presses',
  'hold-tap': 'Assign different actions to tap and hold',
  'auto-shift': 'Hold a key to send it with Shift',
};
const macroModes = { tap: 'Tap', press: 'Press', release: 'Release' };
const keyNames = {
  LCTRL: 'Left Ctrl', RCTRL: 'Right Ctrl', LSHFT: 'Left Shift', RSHFT: 'Right Shift',
  LALT: 'Left Alt', RALT: 'Right Alt', LGUI: 'Left Win / Command', RGUI: 'Right Win / Command',
  SPACE: 'Space', RET: 'Enter', BSPC: 'Backspace', DEL: 'Delete', ESC: 'Escape',
  LEFT: '←', DOWN: '↓', UP: '↑', RIGHT: '→',
};

export function keyName(code) {
  return keyNames[code] || code.replace(/^N([0-9])$/, '$1');
}

function selectField(label, name, choices, attrs = {}) {
  return h('label', null, label, h('select', { name, 'aria-label': label, ...attrs },
    ...choices.map(([value, title]) => h('option', { key: value, value }, title))));
}

function duration(label, name, value, min = 0) {
  return h('label', null, label, h('input', { name, type: 'number', min, max: 1000, value, required: true }));
}

export class KeyPicker extends Component {
  state = { group: 'Letters', query: '' };

  render({ groups, value, disabled, onPick, direct = true }, { group, query }) {
    const term = query.trim().toLowerCase();
    const keys = term
      ? [...new Set(Object.values(groups).flat())].filter((code) => [code, keyName(code), keycodeDescription(code)]
        .some((name) => name.toLowerCase().includes(term)))
      : groups[group];
    return h('div', { class: 'behavior-picker' },
      h('label', { class: 'behavior-search' }, 'Find a key',
        h('input', { type: 'search', value: query, disabled, placeholder: 'A, Ctrl, Enter…',
          onInput: (event) => this.setState({ query: event.target.value }) })),
      h('div', { class: 'groups', role: 'group', 'aria-label': 'Key groups' },
        ...Object.keys(groups).map((name) =>
          h('button', { key: name, type: 'button', 'aria-pressed': !term && name === group, disabled,
            onClick: () => this.setState({ group: name, query: '' }) }, name))),
      h('div', { class: 'behavior-palette', role: 'group', 'aria-label': 'Available keys' },
        ...keys.map((code) => h('button', { key: code, type: 'button', class: 'behavior-keycap',
          'aria-pressed': value === code, disabled, title: keycodeDescription(code) ? `${code} · ${keycodeDescription(code)}` : code,
          onClick: () => onPick(code) }, keyName(code))),
        keys.length === 0 && h('p', { class: 'hint' }, 'No matching keys.')),
      direct && h('details', { class: 'behavior-details' }, h('summary', null, 'Enter a ZMK keycode'),
        h('label', null, 'ZMK keycode', h('input', { value, disabled, spellcheck: false, placeholder: 'LC(C)',
          onInput: (event) => onPick(event.target.value) }))));
  }
}

function actionCard(title, content, className) {
  return h('div', { class: `behavior-trigger ${className}` },
    h('h3', null, title), content);
}

function shiftPreview(key) {
  const label = key ? keyName(key) : 'Choose a key';
  return h('div', { class: 'behavior-columns' },
    actionCard('Tap', h('span', { class: 'behavior-keycap' }, label), 'is-tap'),
    actionCard('Hold', h('div', { class: 'behavior-chord' },
      h('span', { class: 'behavior-keycap' }, 'Shift'), h('span', { 'aria-hidden': 'true' }, '+'),
      h('span', { class: 'behavior-keycap' }, label)), 'is-hold'));
}

export class CustomBehaviorEditor extends Component {
  state = { kind: 'macro', selected: 0, steps: [{ id: 0, mode: 'tap', key: '' }], nextId: 1 };

  updateStep(id, fields) {
    this.setState(({ steps }) => ({ steps: steps.map((step) => step.id === id ? { ...step, ...fields } : step) }));
  }

  addStep() {
    this.setState(({ steps, nextId }) => ({
      steps: [...steps, { id: nextId, mode: 'tap', key: '' }], selected: nextId, nextId: nextId + 1,
    }));
  }

  moveStep(delta) {
    this.setState(({ steps, selected }) => {
      const index = steps.findIndex((step) => step.id === selected);
      const reordered = [...steps];
      const [step] = reordered.splice(index, 1);
      reordered.splice(index + delta, 0, step);
      return { steps: reordered };
    });
  }

  removeStep() {
    this.setState(({ steps, selected }) => {
      const index = steps.findIndex((step) => step.id === selected);
      const remaining = steps.filter((step) => step.id !== selected);
      return { steps: remaining, selected: remaining[Math.min(index, remaining.length - 1)].id };
    });
  }

  async create(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const { kind, steps } = this.state;
    const spec = { kind, name: values.get('name') };
    if (kind === 'macro') {
      spec.steps = steps.map(({ mode, key }) => ({ mode, key }));
      spec.tapMs = Number(values.get('tapMs'));
      spec.waitMs = Number(values.get('waitMs'));
    } else {
      spec.term = Number(values.get('term'));
      spec.hold = values.get('hold');
      spec.tap = values.get('tap');
      spec.flavor = values.get('flavor');
    }
    if (await this.props.onCreate(spec)) {
      form.reset();
      this.setState({ kind: 'macro', selected: 0, steps: [{ id: 0, mode: 'tap', key: '' }], nextId: 1 });
    }
  }

  macroEditor(groups, steps, selected, disabled) {
    const index = steps.findIndex((step) => step.id === selected);
    const step = steps[index];
    return h('div', { class: 'behavior-fields' },
      h('div', { class: 'behavior-sequence' },
        h('div', { class: 'behavior-section-top' }, h('h3', null, 'Macro sequence'),
          h('button', { type: 'button', disabled: steps.length >= 24, onClick: () => this.addStep() }, '+ Add step')),
        h('div', { class: 'behavior-steps', role: 'group', 'aria-label': 'Macro steps' },
          ...steps.map(({ id, mode, key }, position) =>
            h('button', { key: id, type: 'button', class: 'behavior-step', 'data-mode': mode,
              'aria-pressed': selected === id, onClick: () => this.setState({ selected: id }) },
            h('span', null, `${position + 1} · ${macroModes[mode]}`),
            h('strong', null, key ? keyName(key) : 'Choose a key')))),
        h('div', { class: 'behavior-step-tools' },
          h('div', { class: 'segmented', role: 'group', 'aria-label': `Action for step ${index + 1}` },
            ...Object.entries(macroModes).map(([mode, name]) => h('button', { key: mode,
              type: 'button', 'aria-pressed': step.mode === mode, onClick: () => this.updateStep(selected, { mode }) }, name))),
          h('div', { class: 'behavior-order', role: 'group', 'aria-label': 'Step order' },
            h('button', { type: 'button', disabled: index === 0, 'aria-label': 'Move step earlier',
              title: 'Move step earlier', onClick: () => this.moveStep(-1) }, '←'),
            h('button', { type: 'button', disabled: index === steps.length - 1, 'aria-label': 'Move step later',
              title: 'Move step later', onClick: () => this.moveStep(1) }, '→'),
            h('button', { type: 'button', disabled: steps.length === 1, 'aria-label': 'Remove selected step',
              onClick: () => this.removeStep() }, 'Remove')))),
      h(KeyPicker, { groups, value: step.key, disabled, onPick: (key) => this.updateStep(selected, { key }) }),
      h('details', { class: 'behavior-details' }, h('summary', null, 'Timing'),
        h('div', { class: 'behavior-columns' },
          duration('Delay between actions (ms)', 'waitMs', 15), duration('Tap duration (ms)', 'tapMs', 30))));
  }

  render({ actions, groups, busy, canCreate, canAssign, onAssign }, { kind, steps, selected }) {
    const disabled = busy || !canCreate;
    return h('div', { class: 'custom-behaviors' },
      h('section', { class: 'panel behavior-workspace' },
        h('h2', null, 'Create a custom behavior'),
        !canCreate && h('p', { class: 'hint' }, 'Apply your source changes before creating a behavior.'),
        h('form', { onSubmit: (event) => this.create(event) },
          h('fieldset', { class: 'behavior-fields', disabled },
            h('div', { class: 'behavior-types', role: 'group', 'aria-label': 'Behavior type' },
              ...Object.entries(behaviorNames).map(([id, name]) =>
                h('button', { key: id, type: 'button', 'aria-pressed': kind === id,
                  onClick: () => this.setState({ kind: id }) },
                h('strong', null, name), h('span', null, descriptions[id])))),
            h('label', { class: 'behavior-name' }, 'Name', h('input', { name: 'name', required: true, maxLength: 48,
              placeholder: 'For example, Save shortcut' })),
            kind === 'macro' ? this.macroEditor(groups, steps, selected, disabled)
              : h('div', { class: 'behavior-fields', key: kind },
                kind === 'auto-shift' ? shiftPreview('A')
                  : h('div', { class: 'behavior-columns' },
                    actionCard('Tap', selectField('Tap action', 'tap',
                      [['kp', 'Send a key'], ['tog', 'Toggle a layer']]), 'is-tap'),
                    actionCard('Hold', selectField('Hold action', 'hold',
                      [['kp', 'Send a key'], ['mo', 'Activate a layer while held']]), 'is-hold')),
                h('div', { class: 'behavior-columns' },
                  duration('Hold threshold (ms)', 'term', 200, 1),
                  kind === 'hold-tap' && selectField('If another key interrupts', 'flavor', [
                    ['tap-preferred', 'Prefer the tap'], ['balanced', 'Balanced'],
                    ['hold-preferred', 'Prefer the hold'], ['tap-unless-interrupted', 'Hold only when interrupted'],
                  ]))),
            h('div', { class: 'behavior-footer' },
              kind === 'macro' && steps.some((step) => !step.key.trim())
                && h('span', { class: 'hint' }, 'Choose a key for each step.'),
              h('button', { type: 'submit', class: 'primary',
                disabled: kind === 'macro' && steps.some((step) => !step.key.trim()) }, 'Create behavior'))))),
      h('section', { class: 'panel behavior-library' },
        h('h2', null, 'Saved custom behaviors'),
        actions.length ? h('div', { class: 'behavior-list' }, ...actions.map((action) =>
          h('div', { key: action.id, class: 'behavior-entry' },
            h('div', null, h('strong', null, action.name),
              h('small', null, canAssign ? behaviorTitle(action) : `&${action.id}`)),
            h('button', { type: 'button', disabled: disabled || !canAssign,
              'aria-label': `Assign ${action.name} to a key`, onClick: () => onAssign(action.id) }, 'Assign to a key'))))
          : h('p', { class: 'hint' }, 'Create a behavior to start assigning it to keys.'),
        actions.length > 0 && !canAssign && h('p', { class: 'hint' }, 'This file’s layers are defined through preprocessing. Use Source to bind these behaviors.')));
  }
}

export function initialAssignment(action, binding, layerCount) {
  if (!action) return null;
  const [reference, first, second] = binding.split(' ');
  const same = reference === `&${action.id}`;
  if (action.kind === 'generic') {
    const args = same ? binding.split(' ').slice(1) : [];
    return { id: action.id, values: Object.fromEntries(Array.from({length: action.parameters}, (_, i) =>
      [`param${i}`, args[i] || ''])) };
  }
  const base = reference === '&kp' ? first : '';
  return { id: action.id, values: {
    key: (same ? second : base) || '',
    hold: (same ? first : action.hold === 'mo' ? Math.min(1, layerCount - 1) : 'LSHFT') ?? '',
    tap: (same ? second : action.tap === 'tog' ? Math.min(1, layerCount - 1) : base) ?? '',
  } };
}

export class BehaviorAssignment extends Component {
  state = { slot: 'tap' };

  render({ action, values, layers, groups, busy, onInput, keepTap }, { slot }) {
    if (action.kind === 'macro') return null;
    if (action.kind === 'generic') return h('div', {class: 'behavior-fields'},
      ...Array.from({length: action.parameters}, (_, index) => h('label', {key: index}, `Parameter ${index + 1}`,
        h('input', {value: values[`param${index}`], disabled: busy, required: true, spellcheck: false,
          onInput: event => onInput(`param${index}`, event.target.value)}))));
    if (action.kind === 'auto-shift') {
      if (keepTap) return h('p', { class: 'hint' }, 'Each key keeps its tap and sends it with Shift when held.');
      return h('div', { class: 'behavior-fields' }, shiftPreview(values.key),
        h(KeyPicker, { groups, value: values.key, disabled: busy, onPick: (key) => onInput('key', key) }));
    }

    const editing = keepTap ? 'hold' : slot;
    const label = editing === 'tap' ? 'Tap' : 'Hold';
    return h('div', { class: 'behavior-fields' },
      h('div', { class: 'behavior-columns', role: 'group', 'aria-label': 'Tap and hold actions' },
        ...['tap', 'hold'].map((id) => h('button', { key: id, type: 'button', class: `behavior-trigger is-${id}`,
          'aria-pressed': id === editing, disabled: busy || (keepTap && id === 'tap'), onClick: () => this.setState({ slot: id }) },
        h('strong', null, id === 'tap' ? 'Tap' : 'Hold'),
        h('span', null, keepTap && id === 'tap' ? 'Keep each tap keycode' : action[id] === 'kp' ? (values[id] ? keyName(values[id]) : 'Choose a key')
          : `Layer: ${layers[values[id]]?.label || values[id]}`)))),
      action[editing] === 'kp'
        ? h(KeyPicker, { key: editing, groups, value: values[editing], disabled: busy, onPick: (key) => onInput(editing, key) })
        : selectField(`${label} layer`, editing, layers.map((layer, index) => [index, layer.label]), {
          value: values[editing], disabled: busy, onChange: (event) => onInput(editing, event.target.value),
        }));
  }
}
