import { confirmAction } from '/dialogs.mjs';
import { Component, h } from '/vendor/preact.module.js';

export function LayerTools({ layer, layers, conditionalOrder, busy, onLayer, onSensors }) {
  const current = layers[layer];
  return h('div', { class: 'layer-tools' },
    h('details', { class: 'behavior-details' }, h('summary', null, 'Layer settings'),
      h('form', { class: 'layer-tools-row', onSubmit: event => {
        event.preventDefault();
        onLayer('name', new FormData(event.currentTarget).get('name'));
      } }, h('label', null, 'Display name', h('input', { name: 'name', required: true, maxLength: 48,
        defaultValue: current.label, disabled: busy })), h('button', { disabled: busy }, 'Rename layer')),
      h('div', { class: 'actions' },
        h('button', { disabled: busy, onClick: () => onLayer('duplicate') }, 'Duplicate layer'),
        h('button', { disabled: busy || conditionalOrder || layer <= 1, onClick: () => onLayer('move', layer - 1) }, 'Move earlier'),
        h('button', { disabled: busy || conditionalOrder || layer === 0 || layer >= layers.length - 1,
          onClick: () => onLayer('move', layer + 1) }, 'Move later'),
        h('button', { disabled: busy || conditionalOrder || layer === 0, onClick: async () => {
          if (await confirmAction(`Delete ${current.label}? Direct layer references will fall back to the base layer.`)) onLayer('delete');
        } }, 'Delete layer')),
      !current.visualError && h('form', { class: 'layer-tools-row', onSubmit: async event => {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        const mode = data.get('conversion');
        if (mode !== 'clear' || await confirmAction(`Make all editable keys in ${current.label} transparent?`))
          onLayer('fill', { mode, binding: data.get('replacement').trim() });
      } }, h('label', null, 'Convert keys', h('select', { name: 'conversion', disabled: busy },
        h('option', { value: 'transparent-to-none' }, 'Transparent → No action'),
        h('option', { value: 'none-to-transparent' }, 'No action → Transparent'),
        h('option', { value: 'empty-to-transparent' }, 'Empty key press → Transparent'),
        h('option', { value: 'empty-to-none' }, 'Empty key press → No action'),
        h('option', { value: 'transparent-to-binding' }, 'Transparent → Replacement'),
        h('option', { value: 'none-to-binding' }, 'No action → Replacement'),
        h('option', { value: 'clear' }, 'Make all editable keys transparent'))),
      h('label', null, 'Replacement binding', h('input', { name: 'replacement', disabled: busy, defaultValue: '&kp SPACE' })),
      h('button', { disabled: busy }, 'Apply conversion'))),
    h(SensorEditor, { key: `${layer}/${JSON.stringify(current.sensors)}`, bindings: current.sensors, busy, onSensors }));
}

class SensorEditor extends Component {
  constructor(props) {
    super(props);
    this.state = { inputs: props.bindings || [] };
  }

  render({ bindings, busy, onSensors }, { inputs }) {
    return h('details', { class: 'behavior-details' }, h('summary', null, 'Rotary encoders'),
      bindings === null ? h('p', { class: 'hint' }, 'Edit the encoder expressions in Source.')
        : h('form', { class: 'layer-tools-grid', onSubmit: event => {
          event.preventDefault();
          onSensors(inputs.map(item => item.trim()));
        } }, h('p', { class: 'hint' }, 'List encoders in the order defined by the keyboard. For volume, use &inc_dec_kp C_VOL_UP C_VOL_DN.'),
        ...inputs.map((item, index) => h('div', { key: index, class: 'layer-tools-grid' },
          /^&inc_dec_kp(?:\s|$)/.test(item) && h('div', { class: 'combo-options' },
            ...['Clockwise', 'Counterclockwise'].map((label, direction) => h('label', { key: label }, `${label} ${index + 1}`,
              h('input', { value: item.split(' ')[direction + 1] || '', disabled: busy, required: true, onInput: event => {
                const fields = item.split(' ');
                fields[direction + 1] = event.target.value;
                this.setState({ inputs: inputs.map((value, k) => k === index ? fields.join(' ') : value) });
              } })))),
          h('div', { class: 'layer-tools-row' },
          h('label', null, `Encoder ${index + 1} binding`, h('input', { value: item, required: true, disabled: busy,
            placeholder: '&inc_dec_kp C_VOL_UP C_VOL_DN', onInput: event => this.setState({inputs: inputs.map((value, i) =>
              i === index ? event.target.value : value)}) })),
          h('button', { type: 'button', disabled: busy, 'aria-label': `Remove encoder ${index + 1}`,
            onClick: () => this.setState({inputs: inputs.filter((_, i) => i !== index)}) }, 'Remove')))),
        h('div', { class: 'actions' }, h('button', { type: 'button', disabled: busy || inputs.length >= 32,
          onClick: () => this.setState({inputs: [...inputs, '&inc_dec_kp C_VOL_UP C_VOL_DN']}) }, 'Add encoder'),
        h('button', { class: 'primary', disabled: busy }, 'Save encoders'))));
  }
}

export class ConditionalEditor extends Component {
  state = { name: '', inputs: [], target: 0, previous: null, filter: '' };

  open(entry, duplicate = false) {
    this.setState(entry ? { name: duplicate ? `${entry.name}_copy` : entry.name, inputs: entry.inputs,
      target: entry.target, previous: duplicate ? null : entry.name }
      : { name: '', inputs: [], target: 0, previous: null });
  }

  render({ rules, layers, busy, onSave }, { name, inputs, target, previous, filter }) {
    return h('section', { class: 'panel layer-tools-grid' }, h('div', { class: 'section-top' },
      h('h2', null, 'Conditional layers'), h('button', { disabled: busy, onClick: () => this.open(null) }, 'New rule')),
    layers.length < 2 && h('p', { class: 'hint' }, 'Add another layer before creating a rule.'),
    h('label', null, 'Filter by target layer', h('select', { value: filter, onChange: e => this.setState({filter: e.target.value}) },
      h('option', { value: '' }, 'All layers'), ...layers.map(({ label }, index) => h('option', { key: index, value: index }, label)))),
    ...rules.filter(rule => !filter || String(rule.target) === filter).map(rule => h('div', { key: rule.name, class: 'actions' },
      h('button', { disabled: busy || !rule.editable, onClick: () => this.open(rule) }, rule.name),
      rule.editable ? h('button', { disabled: busy, onClick: () => this.open(rule, true) }, 'Duplicate')
        : h('span', { class: 'hint' }, 'Edit in Source'))),
    h('form', { class: 'layer-tools-grid', onSubmit: async event => {
      event.preventDefault();
      const next = await onSave({ action: 'save-conditional', previous, rule: { name, inputs, target } });
      if (next) this.open(next.conditionalLayers.find(rule => rule.name === name));
    } },
    h('label', null, 'Rule name', h('input', { required: true, value: name, disabled: busy, maxLength: 40,
      placeholder: 'adjust_layer', onInput: e => this.setState({name: e.target.value}) })),
    h('label', null, 'Target layer', h('select', { value: target, disabled: busy,
      onChange: e => this.setState({target: Number(e.target.value)}) },
    h('option', { value: 0 }, 'Choose a layer'), ...layers.slice(1).map(({ label }, i) => h('option', { key: i, value: i+1 }, label)))),
    h('div', { class: 'groups', role: 'group', 'aria-label': 'Required active layers' },
      ...layers.map(({ label }, i) => h('button', { key: i, type: 'button', disabled: busy || i === target,
        'aria-pressed': inputs.includes(i), onClick: () => this.setState({inputs: inputs.includes(i)
          ? inputs.filter(value => value !== i) : [...inputs, i]}) }, label))),
    h('div', { class: 'actions' }, h('button', { class: 'primary', disabled: busy || !target || !inputs.length || inputs.includes(target) }, 'Save rule'),
      previous && h('button', { type: 'button', disabled: busy, onClick: async () => {
        if (await confirmAction(`Delete ${previous}?`) && await onSave({ action: 'remove-conditional', previous })) this.open(null);
      } }, 'Delete rule'))));
  }
}
