import { confirmAction } from '/dialogs.mjs';
import { Component, h } from '/vendor/preact.module.js';
import { BehaviorAssignment, KeyPicker, assignmentIncomplete, behaviorTitle, initialAssignment } from '/custom-behaviors.js';
import { BindingTools } from '/binding-tools.js';

const emptyCombo = () => ({name: '', binding: '', positions: [], layers: [], timeout: 50, idle: -1, slowRelease: false});
const validName = /^[A-Za-z][A-Za-z0-9_-]{0,62}$/;
const toggle = (items, value) => items.includes(value) ? items.filter(item => item !== value) : [...items, value];

export class ComboEditor extends Component {
  state = { previous: null, draft: emptyCombo(), previewLayer: 0, assignment: null };

  update(field, value) {
    this.setState(({draft, assignment}) => ({ draft: { ...draft, [field]: value },
      assignment: field === 'binding' ? null : assignment }));
  }

  open(item) {
    this.setState({ previous: item?.name ?? null, draft: item || emptyCombo(), previewLayer: item?.layers[0] ?? 0,
      assignment: null });
  }

  async choose(item) {
    const { previous, draft, assignment } = this.state;
    if (item?.name === previous) return;
    const saved = this.props.model.items.find(combo => combo.name === previous) || emptyCombo();
    const pending = assignment || Object.keys(emptyCombo()).some(field =>
      JSON.stringify(draft[field]) !== JSON.stringify(saved[field]));
    if (!pending || await confirmAction('Discard the unsaved combo changes?')) this.open(item);
  }

  async submit(event) {
    event.preventDefault();
    const { previous, draft, assignment } = this.state;
    if (this.nameError(draft.name, previous) || !draft.name.trim()) return;
    const spec = { action: 'save-combo', previous, combo: { ...draft, name: draft.name.trim(),
      binding: draft.binding.trim(), timeout: Number(draft.timeout), idle: Number(draft.idle) } };
    const action = this.props.actions.find(({id}) => id === assignment?.id);
    if (action) {
      spec.behavior = action.id;
      spec.values = Object.fromEntries(Object.entries(assignment.values).map(([slot, value]) =>
        [slot, ['mo', 'tog'].includes(action[slot]) ? Number(value) : value]));
    }
    const saved = await this.props.onSave(spec);
    const item = saved?.combos.items.find(({ name }) => name === spec.combo.name);
    if (item?.editable) this.open(item);
  }

  nameError(name, previous) {
    const value = name.trim();
    if (name && !validName.test(value)) return 'Start with a letter and use only letters, numbers, underscores or hyphens.';
    if (value !== previous && this.props.model.items.some(item => item.name === value)) return 'This name is already in use.';
    return '';
  }

  async remove() {
    const { previous } = this.state;
    if (!await confirmAction(`Delete ${previous}?`)) return;
    if (await this.props.onSave({ action: 'remove-combo', previous })) this.open(null);
  }

  resultPicker(action, busy) {
    const { layers, actions, groups } = this.props;
    const { draft, assignment } = this.state;
    return h('section', { class: 'combo-result' }, h('h3', null, 'Result'),
      actions.length > 0 && h('label', null, 'Custom behavior', h('select', { value: action?.id || '', 'aria-label': 'Custom behavior',
        onChange: (event) => {
          const chosen = actions.find(({id}) => id === event.target.value);
          this.setState({assignment: initialAssignment(chosen, draft.binding, layers.length)});
        } }, h('option', {value: ''}, 'Keycode or ZMK binding'),
        ...actions.map(item => h('option', {value: item.id, key: item.id}, `${item.name} · ${behaviorTitle(item)}`)))),
      action ? h(BehaviorAssignment, { key: action.id, action, values: assignment.values, layers, groups, busy,
        onInput: (slot, value) => this.setState({ assignment: { ...assignment, values: { ...assignment.values, [slot]: value } } }) })
        : h('div', {class: 'combo-result'},
          h('p', { class: 'hint', 'aria-live': 'polite' }, draft.binding.trim()
            ? h('span', null, 'Selected output ', h('code', null, draft.binding)) : 'Choose the key to send when the combo triggers.'),
          h(KeyPicker, { groups, value: draft.binding.startsWith('&kp ') ? draft.binding.slice(4) : '', direct: false,
            disabled: busy, onPick: (code) => this.update('binding', `&kp ${code}`) }),
          h('details', { class: 'behavior-details' }, h('summary', null, 'Edit ZMK binding'),
            h('label', null, 'Result binding', h('input', { value: draft.binding, spellcheck: false,
              placeholder: '&kp ESC', onInput: (event) => this.update('binding', event.target.value) }))),
          h(BindingTools, { groups, layers, busy, onPick: binding => this.update('binding', binding) })));
  }

  render({ visible, model, layers, actions, busy, renderKeyboard, error }, { previous, draft, previewLayer, assignment }) {
    if (!visible) return null;
    if (model.error) return h('p', { class: 'hint' }, model.error);
    if (!layers.length) return h('p', { class: 'hint' }, 'Open a keymap with visual layers to edit its combos.');
    const action = actions.find(({id}) => id === assignment?.id);
    const incomplete = assignmentIncomplete(action, assignment?.values);
    const nameError = this.nameError(draft.name, previous);
    const keyCount = Math.min(...(draft.layers.length ? draft.layers.map(index => layers[index]) : layers).map(layer => layer.keys.length));
    const unavailable = draft.positions.some(index => index >= keyCount);
    return h('div', { class: 'combo-editor' },
      h('section', { class: 'panel combo-library' },
        h('div', {class: 'section-top'}, h('h2', null, 'Combos'),
          h('button', {type: 'button', disabled: busy, onClick: () => this.choose(null)}, 'New combo')),
        model.items.length === 0 && h('p', {class: 'hint'}, 'No combos in this keymap.'),
        ...model.items.map(item => h('button', { type: 'button', class: 'combo-entry', key: item.name,
          disabled: busy || !item.editable, 'aria-pressed': previous === item.name, onClick: () => this.choose(item) },
          h('strong', null, item.name), h('small', null, item.editable
            ? `Keys ${item.positions.map(index => index + 1).join(', ')} → ${item.binding}` : 'Edit this definition in Source'),
          item.editable && h('small', null, item.layers.length ? item.layers.map(index => layers[index].label).join(', ') : 'All layers')))),
      h('section', { class: 'panel combo-workspace' },
        h('h2', null, previous ? 'Edit combo' : 'Create combo'),
        h('form', {onSubmit: (event) => this.submit(event)},
          h('fieldset', { disabled: busy, class: 'combo-fields' },
            h('label', null, 'Combo name', h('input', {name: 'combo-name', value: draft.name, required: true,
              maxLength: 63, placeholder: 'combo_escape', spellcheck: false,
              'aria-invalid': !!nameError, 'aria-describedby': 'combo-name-help',
              onInput: (event) => this.update('name', event.target.value) })),
            h('p', { id: 'combo-name-help', class: nameError ? 'field-error' : 'hint', 'aria-live': 'polite' },
              nameError || 'Use a ZMK name such as combo_tab. Spaces are unavailable.'),
            h('div', { class: 'section-top combo-key-header' }, h('div', null, h('h3', null, 'Trigger keys'),
              h('p', {class: 'hint', role: 'status'}, unavailable ? 'A selected position is unavailable on one of the target layers.'
                : `${draft.positions.length} selected. Choose at least two.`)),
            h('label', null, 'Preview layer', h('select', { value: previewLayer, 'aria-label': 'Preview layer',
              onChange: (event) => this.setState({previewLayer: Number(event.target.value)}) },
              ...layers.map(({label}, index) => h('option', {value: index, key: index}, label))))),
            renderKeyboard(layers[previewLayer].keys, draft.positions,
              (index) => this.update('positions', toggle(draft.positions, index))),
            this.resultPicker(action, busy),
            h('div', { class: 'combo-options' },
              h('label', null, 'Timeout (ms)', h('input', {type: 'number', required: true, min: 1, max: 60000,
                value: draft.timeout, onInput: (event) => this.update('timeout', event.target.value)})),
              h('label', null, 'Prior idle (ms)', h('input', {type: 'number', required: true, min: -1, max: 60000,
                value: draft.idle, onInput: (event) => this.update('idle', event.target.value)}))),
            h('label', {class: 'combo-release'}, h('input', {type: 'checkbox', checked: draft.slowRelease,
              onChange: (event) => this.update('slowRelease', event.target.checked)}), 'Release after all trigger keys are released'),
            h('div', { class: 'combo-layer-scope' }, h('h3', null, 'Active layers'),
              h('div', { class: 'groups', role: 'group', 'aria-label': 'Active layers' },
                h('button', {type: 'button', 'aria-pressed': !draft.layers.length, onClick: () => this.update('layers', [])}, 'All layers'),
                ...layers.map(({label}, index) => h('button', {type: 'button', key: index, 'aria-pressed': draft.layers.includes(index),
                  onClick: () => this.update('layers', toggle(draft.layers, index))}, label))))),
          error && h('p', { class: 'field-error', role: 'alert' }, error),
          h('div', {class: 'combo-actions'},
            h('button', {class: 'primary', disabled: busy || unavailable || incomplete || draft.positions.length < 2
              || !draft.name.trim() || !!nameError || (!action && !draft.binding.trim())}, 'Save combo'),
            previous && h('button', {type: 'button', disabled: busy, onClick: () => this.setState({ previous: null,
              draft: { ...draft, name: `${draft.name.slice(0, 56)}_copy` } }) }, 'Duplicate combo'),
            previous && h('button', {type: 'button', disabled: busy, onClick: () => this.remove()}, 'Delete combo')))));
  }
}
