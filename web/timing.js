import { h } from '/vendor/preact.module.js';

const durations = [
  ['tapping-term-ms', 'Tapping term (ms)', 1, 'Time before a press counts as a hold.'],
  ['quick-tap-ms', 'Quick tap (ms)', -1, 'Repeat a tap within this window. −1 disables it.'],
  ['require-prior-idle-ms', 'Prior idle (ms)', -1, 'Recent typing within this window forces a tap. −1 disables it.'],
];
const flavors = {
  'hold-preferred': 'Prefer hold', balanced: 'Balanced', 'tap-preferred': 'Prefer tap',
  'tap-unless-interrupted': 'Hold only when interrupted',
};
const durationNames = new Set(durations.map(([name]) => name));

export function commonTimingDefaults(supported) {
  const [first, ...others] = Object.values(supported);
  return Object.fromEntries(Object.entries(first || {}).filter(([name, value]) =>
    others.every((settings) => settings[name] === value)));
}

export function baseBinding(timing, binding) {
  const label = binding.split(' ', 1)[0].slice(1);
  const entry = timing?.keys?.[label];
  return entry ? `&${entry.base}${binding.slice(label.length + 1)}` : binding;
}

export function TimingProperties({ values, defaults, sourceDefaults, busy, onSave, batch, onReset }) {
  const perKey = Boolean(defaults);
  const inherit = batch ? 'Keep current values' : perKey ? 'Inherit default' : 'Use source setting';
  const inheritedFlavor = defaults?.flavor ? ` (${flavors[defaults.flavor]})` : '';
  const inheritedRetroTap = defaults?.['retro-tap'] === undefined
    ? '' : ` (${defaults['retro-tap'] ? 'On' : 'Off'})`;
  const fields = [...durationNames, 'flavor', 'retro-tap'];
  const initial = Object.fromEntries(fields.map((name) => {
    const value = values[name] ?? sourceDefaults?.[name];
    return [name, typeof value === 'boolean' ? (value ? 'on' : 'off') : String(value ?? '')];
  }));
  const scope = batch ? 'batch-timing' : perKey ? 'key-timing' : 'default-timing';
  const field = (name, label, hint, control) => {
    const id = `${scope}-${name}`;
    return h('div', { class: 'timing-field', key: name },
      h('label', { for: id }, label),
      control({ id, name, 'aria-describedby': `${id}-hint` }),
      h('small', { class: 'hint', id: `${id}-hint` }, hint));
  };
  const option = (name, value, label) => h('option', { key: value, value, selected: initial[name] === value }, label);
  return h('form', { class: 'timing-form', onSubmit: async (event) => {
    event.preventDefault();
    const element = event.currentTarget;
    const selected = {};
    for (const [name, value] of new FormData(element)) {
      if (!value || (!Object.hasOwn(values, name) && value === initial[name])) continue;
      selected[name] = durationNames.has(name) ? Number(value) : name === 'retro-tap' ? value === 'on' : value;
    }
    if (await onSave(selected) && element.isConnected) {
      for (const name of fields) element.elements.namedItem(name).value = initial[name];
    }
  } },
  h('fieldset', { disabled: busy, class: 'timing-fields' },
    ...durations.map(([name, label, min, hint]) => field(name, label, hint, (attrs) =>
      h('input', { ...attrs, type: 'number', step: 1, min, max: 60000, defaultValue: initial[name],
        placeholder: batch ? inherit : perKey ? (defaults[name] ?? inherit) : (sourceDefaults?.[name] ?? 'Varies by behavior') }))),
    field('flavor', 'Interrupt style', 'How another key press affects the tap or hold decision.', (attrs) => h('select', attrs,
      option('flavor', '', batch ? inherit : perKey ? `${inherit}${inheritedFlavor}` : 'Use behavior defaults'),
      ...Object.entries(flavors).map(([value, label]) => option('flavor', value, label)))),
    field('retro-tap', 'Retro tap', 'Send the tap when released if no other key was pressed.', (attrs) => h('select', attrs,
      option('retro-tap', '', `${inherit}${inheritedRetroTap}`),
      option('retro-tap', 'on', 'On'), option('retro-tap', 'off', 'Off')))),
  h('div', { class: 'timing-actions' },
    h('button', { class: 'primary', disabled: busy }, batch ? 'Apply options to selection' : perKey ? 'Save key properties' : 'Save defaults'),
    h('button', { type: 'button', disabled: busy || (batch ? !onReset : !Object.keys(values).length),
      onClick: batch ? onReset : () => onSave({}) },
      batch ? 'Use defaults for selected keys' : perKey ? 'Use defaults for this key' : 'Restore source settings')));
}
