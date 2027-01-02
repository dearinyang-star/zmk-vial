import { askLayerName, confirmAction } from '/dialogs.mjs';
import { createTransport } from '/desktop-transport.mjs';
import { Component, h, render } from '/vendor/preact.module.js';
import { layouts } from '/layout-catalog.mjs';
import { BehaviorAssignment, CustomBehaviorEditor, assignmentIncomplete, behaviorTitle, initialAssignment } from '/custom-behaviors.js';
import { chooseLayout, matchingLayouts, positionKeys } from '/keyboard-layout.mjs';
import { baseBinding, commonTimingDefaults, TimingProperties } from '/timing.js';
import { capKey, describeBinding } from '/key-labels.mjs';
import { keycodeDescription } from '/zmk-keycodes.js';
import { ComboEditor } from '/combos.js';
import { ConditionalEditor, LayerTools } from '/layers.js';
import { BehaviorCatalog } from '/behavior-catalog.js';
import { BindingTools, behaviorOptions, hidGroups, matchesBehavior, matchesKeycode } from '/binding-tools.js';

const endpoint = '/api/projects';
const buildEnvironmentPath = '/api/desktop/build-environment';
const maxSourceBytes = 1024 * 1024;
const el = h;
const stripFile = (path = '') => path.split('/').pop().replace(/\.keymap$/, '');
const busyBuild = (job) => job?.state === 'running' || job?.state === 'queued';
const targetSide = { left: 'Left half', right: 'Right half' };
const keycodes = {
  Letters: [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'],
  Numbers: [...'1234567890'].map((digit) => 'N' + digit),
  Navigation: ['LEFT', 'DOWN', 'UP', 'RIGHT', 'HOME', 'END', 'PG_UP', 'PG_DN'],
  Editing: ['SPACE', 'RET', 'BSPC', 'DEL', 'TAB', 'ESC', 'CAPS', 'INS', 'SEMI', 'COMMA', 'DOT', 'FSLH'],
  Modifiers: ['LSHFT', 'LCTRL', 'LALT', 'LGUI', 'RSHFT', 'RCTRL', 'RALT', 'RGUI'],
  Function: Array.from({ length: 12 }, (_, index) => 'F' + (index + 1)),
  Media: ['C_VOL_UP', 'C_VOL_DN', 'C_MUTE', 'C_PP', 'C_NEXT', 'C_PREV'],
  ...hidGroups,
};
const behaviors = Object.keys(behaviorOptions);
const keyboardRows = { QWERTY: ['QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM'],
  Dvorak: ["',.PYFGCRL", 'AOEUIDHTN', ';QJKXBMWVZ'], Colemak: ['QWFPGJLUY;', 'ARSTDHNEIO', 'ZXCVBKM'],
  'Colemak-DH': ['QWFPBJLUY;', 'ARSTGMNEIO', 'ZXCDVKH'] };

const platform = createTransport({ invoke: globalThis.__TAURI__?.core?.invoke });

function importNotice({ skippedLinks = [] }) {
  if (!skippedLinks.length) return '';
  const more = skippedLinks.length > 3 ? ` and ${skippedLinks.length - 3} more` : '';
  return `Project imported without broken links: ${skippedLinks.slice(0, 3).join(', ')}${more}.`;
}
const { request } = platform;

function displayBinding(binding, custom, layers) {
  const [ref, first, second] = binding.split(' ');
  if (ref === '&trans') return ['▽'];
  if (ref === '&none') return ['—'];
  if (ref === '&kp') return [capKey(first)];
  if (['&mo', '&to', '&tog', '&sl', '&lt'].includes(ref)) {
    const layer = layers[first]?.label || first;
    return ref === '&lt' ? [capKey(second), `LT ${first}`] : [layer, `${ref.slice(1).toUpperCase()} ${first}`];
  }
  if (ref === '&bt') return [first === 'BT_SEL' ? second : first?.replace(/^BT_/, ''), 'BT'];
  if (ref === '&mmv' || ref === '&msc') {
    const direction = first?.match(/_(UP|DOWN|LEFT|RIGHT)$/)?.[1];
    return [direction ? capKey(direction) : first, ref === '&mmv' ? 'Mouse' : 'Scroll'];
  }
  if (ref === '&mt') return [capKey(second), capKey(first)];
  if (custom?.kind === 'hold-tap' && custom.tap === 'kp') return [capKey(second), custom.hold === 'kp' ? capKey(first) : custom.name];
  if (custom?.kind === 'auto-shift') return [capKey(second), custom.name];
  return [custom?.name || first || ref, first && !custom ? ref.slice(1).toUpperCase() : ''];
}

function suggestedTargets(project, file) {
  const name = stripFile(file).replace(/[_-](left|right)$/, '');
  const split = project.targets.filter((target) => target.side);
  const keyboard = split.find((target) => target.keyboard === name)?.keyboard || split[0]?.keyboard;
  if (keyboard) return ['left', 'right'].map((side) =>
    split.find((target) => target.keyboard === keyboard && target.side === side)?.id).filter(Boolean);
  return project.targets.filter((target) => target.keyboard !== 'settings_reset').slice(0, 1).map((target) => target.id);
}

function filePath(project, file = '') {
  return `${endpoint}/${project.id}/keymap${file ? '?file=' + encodeURIComponent(file) : ''}`;
}

function projectOrigin(project) {
  if (project.kind === 'local') return platform.desktop ? 'Local folder' : `Mounted folder · ${project.location || '.'}`;
  if (project.kind === 'github') return project.location || 'GitHub';
  return { demo: 'Demo', clipboard: 'Pasted keymap', file: 'Local file' }[project.origin] || 'Standalone keymap';
}

function projectLabel(project, projects) {
  const origin = projectOrigin(project);
  const sameName = projects.filter(item => item.name === project.name);
  if (sameName.length === 1) return project.name;
  const copies = sameName.filter(item => projectOrigin(item) === origin);
  return `${project.name} · ${origin}${copies.length > 1 ? ` · Copy ${project.id.slice(0, 6)}` : ''}`;
}

function hasTapKeycode(binding, custom) {
  const [reference, ...args] = binding.split(' ');
  const action = custom.find(item => `&${item.id}` === reference);
  return reference === '&kp' && args.length === 1 || args.length === 2 &&
    (['&mt', '&lt'].includes(reference) || action?.kind === 'auto-shift' || action?.kind === 'hold-tap' && action.tap === 'kp');
}

function layoutView(layout, keycap) {
  const { width, height, keys } = positionKeys(layout.keys);
  return el('div', { class: 'physical', role: 'group', 'aria-label': layout.name,
    style: { width: `min(100%, ${width * 58}px)`, aspectRatio: `${width} / ${height}` } },
  ...keys.map(({ x, y, w, h, angle }, index) => keycap(index, {
    left: `calc(${x / width * 100}% + 1px)`, top: `calc(${y / height * 100}% + 1px)`,
    width: `calc(${w / width * 100}% - 2px)`, height: `calc(${h / height * 100}% - 2px)`,
    transform: `rotate(${angle}deg)`,
  })));
}

function previewLayout(layout) {
  return layoutView(layout, (index, style) => el('span', { class: 'keycap preview-key', key: index, style }, index + 1));
}

function progressView(title, steps = [], startedAt) {
  const seconds = Math.max(0, Math.round(Date.now() / 1000 - startedAt));
  const elapsed = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
  return el('section', { class: 'progress', 'aria-label': title, 'aria-live': 'off' },
    el('div', { class: 'progress-title' }, el('strong', null, title),
      startedAt > 0 && el('span', { 'aria-label': 'Elapsed time' }, elapsed)),
    el('ol', null, ...steps.map(({ label, state, detail, percent }) => el('li', { key: label, class: `step ${state}`,
      'aria-current': state === 'active' ? 'step' : undefined },
    el('span', { class: 'step-mark', 'aria-hidden': 'true' }, { done: '✓', failed: '!' }[state]),
    el('span', { class: 'step-label' }, label),
    state === 'active' && el('small', null, detail),
    state === 'active' && el('div', { class: `bar${percent === undefined ? ' waiting' : ''}`, role: 'progressbar',
      'aria-label': label, 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': percent },
    el('div', { style: percent === undefined ? undefined : { width: `${percent}%` } }))))));
}

class App extends Component {
  state = {
    ready: false, projects: [], mountedProjects: [], project: null, file: '', model: null, draft: '', sourceCheck: null, layer: 0, selectedKey: null,
    binding: '', sourceKind: 'github', location: '', ref: '', busy: false, importOpen: false,
    tab: 'keys', behaviorTab: 'behaviors', filter: '', group: 'Letters', jobs: [], jobId: '', log: '', logsOpen: false,
    targets: [], manual: [], refresh: false, newFile: false, createName: '', keyCount: 42,
    layoutChoice: 'auto', catalogOpen: false, catalogLayout: 'corne42', resetBoard: null,
    assignment: null, pendingBehavior: null, quickAssign: false, quickLayout: 'QWERTY', importText: '',
    bulkMode: false, bulkKeys: [], keepTap: false, replaceTap: false, showCombos: false,
    buildBackend: 'native', buildEnvironment: null, checkingEnvironment: false, nativeBuilds: true,
  };
  linkedFiles = new Map();
  undoHistory = new Map();
  quickQueue = [];
  quickRunning = false;
  followLog = true;
  protectSource = (event) => {
    if (this.changed() || this.hasBindingDraft()) {
      event.preventDefault();
      event.returnValue = '';
    }
  };
  undoShortcut = (event) => {
    if (event.defaultPrevented || event.repeat || event.shiftKey || event.altKey ||
      !(event.metaKey || event.ctrlKey) || event.key.toLowerCase() !== 'z' || this.state.tab !== 'keys' ||
      event.target?.closest?.('input, textarea, select, [contenteditable]')) return;
    const { project, file, model } = this.state;
    if (!project || !file || this.working || this.undoHistory.get(filePath(project, file))?.at(-1)?.revision !== model?.revision) return;
    event.preventDefault();
    this.run(() => this.undoSource());
  };

  async componentDidMount() {
    window.addEventListener('beforeunload', this.protectSource);
    window.addEventListener('keydown', this.undoShortcut);
    await this.run(async () => {
      const { projects, localMounted, workspaceMounted, mountedProjects = [] } = await request(endpoint);
      this.setState({ projects, localMounted, workspaceMounted, mountedProjects });
      const saved = localStorage.getItem('zmk-project');
      if (projects.some(({ id }) => id === saved)) await this.openProject(saved);
    });
    this.setState({ ready: true });
    if (platform.desktop) this.checkBuildEnvironment();
    this.timer = setInterval(() => {
      this.poll();
      if (this.state.buildEnvironment?.state === 'installing') {
        this.checkBuildEnvironment(true);
      }
    }, 1800);
  }

  componentDidUpdate(_, previous) {
    const unsaved = Boolean(this.changed() || this.hasBindingDraft());
    if (platform.desktop && unsaved !== this.reportedUnsaved) {
      this.reportedUnsaved = unsaved;
      platform.run('desktop_unsaved', { unsaved }).catch((error) => this.setState({ error: error.message }));
    }
    if (platform.desktop && this.state.tab === 'build' && previous.tab !== 'build' && this.state.project?.hasManifest) {
      this.checkBuildEnvironment();
    }
    if (this.logView && this.followLog && previous.log !== this.state.log) this.logView.scrollTop = this.logView.scrollHeight;
  }

  componentWillUnmount() {
    window.removeEventListener('beforeunload', this.protectSource);
    window.removeEventListener('keydown', this.undoShortcut);
    clearInterval(this.timer);
  }

  async run(action, errorScope = '') {
    if (this.working) return;
    this.working = true;
    this.setState({ busy: true, error: '', errorScope: '', notice: '' });
    try {
      return await action();
    } catch (error) {
      this.setState({ error: error.message, errorScope });
    } finally {
      this.working = false;
      this.setState({ busy: false });
    }
  }

  async poll(force = false) {
    const { project, jobs, jobId, logsOpen } = this.state;
    if (!project || this.polling || this.working || (!jobs.some(busyBuild) && !force)) return;
    this.polling = true;
    try {
      const next = jobs.some(busyBuild) ? await request(`${endpoint}/${project.id}/builds`) : jobs;
      const log = logsOpen && jobId ? await request(`/api/builds/${jobId}/log`) : null;
      if (!this.working && this.state.project?.id === project.id && this.state.jobId === jobId) {
        this.setState({ jobs: next, ...(log ? { log: log.log } : {}) });
      }
    } catch (error) {
      this.setState({ error: error.message });
    } finally {
      this.polling = false;
    }
  }

  changed() {
    return this.state.model && this.state.draft !== this.state.model.source;
  }

  keyGroups() {
    return { ...keycodes, ...Object.fromEntries(Object.entries(this.state.model?.localeKeys || {})
      .map(([locale, codes]) => [`Locale ${locale}`, codes])) };
  }

  async openStandalone(name, source, origin, link) {
    const project = await request(endpoint, 'POST', { kind: 'standalone', name, source, origin });
    await this.openProject(project.id);
    if (link !== undefined) this.linkedFiles.set(`${project.id}/${name}`, link);
    this.setState(state => ({ projects: [...state.projects, project], importText: '' }));
  }

  async openLocalFile() {
    if (platform.desktop) {
      const file = await platform.run('desktop_open_keymap');
      if (file) await this.openStandalone(file.name, file.source, 'file', file.link);
      return;
    }
    try {
      const [handle] = await window.showOpenFilePicker({ types: [{ description: 'ZMK keymap', accept: {'text/plain':['.keymap']} }] });
      const file = await handle.getFile();
      if (file.size > maxSourceBytes) throw new Error('Choose a keymap under 1 MiB.');
      const source = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
      await this.openStandalone(file.name, source, 'file', { handle, stamp: file.lastModified, size: file.size });
    } catch (error) {
      if (error.name !== 'AbortError') throw error;
    }
  }

  async writeLocalFile() {
    const { project, file, draft } = this.state;
    const id = `${project.id}/${file}`;
    if (platform.desktop) {
      const result = await request(`${endpoint}/${project.id}/keymap/validate?file=${encodeURIComponent(file)}`, 'POST', { source: draft });
      this.setState({ sourceCheck: result });
      if (result.diagnostics.length || (result.warnings.length &&
        !await confirmAction(`${result.warnings.join('\n')}\n\nSave this keymap anyway?`))) return;
      const name = stripFile(file) + '.keymap';
      const saved = await platform.run('desktop_save_keymap', { name, source: draft, linkId: this.linkedFiles.get(id) });
      if (saved) this.linkedFiles.set(id, saved.link);
      this.setState({ notice: saved ? `Local keymap saved as ${saved.name}.` : 'Save canceled.' });
      return;
    }
    try {
      const linked = this.linkedFiles.get(id);
      const handle = linked?.handle || await window.showSaveFilePicker({ suggestedName: file.split('/').pop(),
        types: [{ description: 'ZMK keymap', accept: {'text/plain':['.keymap']} }] });
      const result = await request(`${endpoint}/${project.id}/keymap/validate?file=${encodeURIComponent(file)}`, 'POST', { source: draft });
      if (result.diagnostics.length) {
        this.setState({ sourceCheck: result });
        return;
      }
      if (linked) {
        const existing = await handle.getFile();
        if (linked.stamp !== existing.lastModified || linked.size !== existing.size) {
          throw new Error('The local keymap changed outside the app. Open it again before saving.');
        }
      }
      const writer = await handle.createWritable();
      try {
        await writer.write(draft);
        await writer.close();
      } catch (error) {
        await writer.abort().catch(() => {});
        throw error;
      }
      const saved = await handle.getFile();
      this.linkedFiles.set(id, { handle, stamp: saved.lastModified, size: saved.size });
      this.setState({ notice: 'Local file saved.' });
    } catch (error) {
      if (error.name !== 'AbortError') throw error;
    }
  }

  formatSource(columns, physical) {
    const { model, project, file, layoutChoice } = this.state;
    const count = model.layers[0]?.keys.length;
    const layout = count && chooseLayout(file, project.keyboards, count, layoutChoice, model.physicalLayouts);
    const rowEnds = physical && layout && model.layers.every(layer => layer.keys.length === count)
      ? layout.keys.flatMap(([x, y], index, all) => index > 0 &&
        (Math.abs(y - all[index - 1][1]) > 0.7 || (x + 0.8 < all[index - 1][0] && y > all[index - 1][1])) ? [index] : []) : [];
    return this.save({ action: 'format-source', preview: true, columns, ...(rowEnds.length ? { rowEnds } : {}) })
      .then(next => this.setState({ draft: next.source, sourceCheck: null, notice: 'Review the formatted source, then apply to save it.' }));
  }

  async canLeave() {
    return (!this.changed() || await confirmAction('Discard unsaved source changes?')) && this.canDiscardBinding();
  }

  hasBindingDraft() {
    const { model, layer, selectedKey, bulkMode, bulkKeys, binding, assignment } = this.state;
    if (bulkMode) return bulkKeys.length > 0 && Boolean(assignment || binding.trim());
    const current = model?.layers[layer]?.keys[selectedKey];
    if (current === undefined) return false;
    const saved = baseBinding(model.timing, current);
    const action = model.customBehaviors?.find(({ id }) => id === assignment?.id);
    if (!action) return binding.trim() !== saved;
    const baseline = initialAssignment(action, saved, model.layers.length);
    return saved.split(' ', 1)[0] !== `&${action.id}` ||
      Object.entries(assignment.values).some(([slot, value]) => String(value) !== String(baseline.values[slot]));
  }

  async canDiscardBinding() {
    return !this.hasBindingDraft() || await confirmAction('Discard the unapplied binding changes?');
  }

  async openProject(id) {
    const [project, jobs] = await Promise.all([
      request(`${endpoint}/${id}`), request(`${endpoint}/${id}/builds`),
    ]);
    const preferred = localStorage.getItem(`zmk-keymap-${id}`);
    const file = project.keymaps.includes(preferred) ? preferred
      : project.keymaps.find((name) => name.split('/').length <= 2) || project.keymaps[0] || '';
    const model = file ? await request(filePath(project, file)) : null;
    localStorage.setItem('zmk-project', id);
    this.setState({
      project, file, model, draft: model?.source || '', sourceCheck: null, layer: 0, selectedKey: null, binding: '',
      assignment: null, pendingBehavior: null,
      bulkMode: false, bulkKeys: [], keepTap: false,
      importOpen: false, catalogOpen: false, layoutChoice: 'auto',
      newFile: false, targets: suggestedTargets(project, file), manual: [], refresh: false, resetBoard: null,
      jobs, jobId: jobs[0]?.id || '', logsOpen: false, log: '', tab: 'keys', notice: '',
    });
  }

  async importProject(kind, location, ref = '') {
    const project = await request(endpoint, 'POST', { kind, location, ref });
    await this.openProject(project.id);
    this.setState(({ projects }) => ({ projects: [...projects, project], location: '', ref: '', notice: importNotice(project) }));
  }

  async openBuildImport() {
    if (await this.canLeave()) {
      this.setState({ importOpen: true, catalogOpen: false, sourceKind: this.state.localMounted ? 'local' : 'github',
        location: '', draft: this.state.model?.source || '', sourceCheck: null });
    }
  }

  mountedProjectPicker() {
    const { mountedProjects, busy } = this.state;
    if (!mountedProjects.length) return null;
    return el('section', { class: 'build-route' },
      el('h3', null, 'Ready-to-import folders'),
      el('div', { class: 'actions' }, ...mountedProjects.map(item => el('button', { type: 'button', key: item.location,
        disabled: busy, onClick: async () => { if (await this.canLeave()) this.run(() => this.importProject('local', item.location)); } },
      `Open ${item.name} · ${item.location}`))));
  }

  async openFile(file) {
    const { project } = this.state;
    const model = await request(filePath(project, file));
    localStorage.setItem(`zmk-keymap-${project.id}`, file);
    this.setState({ file, model, draft: model.source, sourceCheck: null, layer: 0, selectedKey: null, binding: '',
      assignment: null, pendingBehavior: null,
      bulkMode: false, bulkKeys: [], keepTap: false,
      layoutChoice: 'auto', targets: suggestedTargets(project, file), notice: '' });
  }

  async save(fields) {
    const { project, file, model, layer, selectedKey } = this.state;
    const location = filePath(project, file);
    const payload = { revision: model.revision, ...fields };
    let next;
    try {
      next = await request(location, 'PUT', payload);
    } catch (error) {
      if (!error.warnings) throw error;
      if (fields.action === undefined) this.setState({ sourceCheck: { diagnostics: [], warnings: error.warnings } });
      if (!await confirmAction(`${error.warnings.join('\n')}\n\nSave with these warnings?`)) return;
      next = await request(location, 'PUT', { ...payload, acceptWarnings: true });
    }
    if (fields.preview) return next;
    if (model.revision !== next.revision && fields.action !== 'restore-source') {
      const history = this.undoHistory.get(location) || [];
      this.undoHistory.set(location, [...history.slice(-19), { source: model.source, revision: next.revision }]);
    }
    const nextLayer = fields.action === 'layer' || fields.operation === 'duplicate' ? next.layers.length - 1
      : fields.operation === 'move' ? fields.value : Math.min(layer, next.layers.length - 1);
    const keyEdit = ['binding', 'assign-behavior', 'key-timing'].includes(fields.action);
    const savedBinding = next.layers[nextLayer]?.keys[selectedKey];
    const nextBinding = keyEdit && savedBinding !== undefined ? baseBinding(next.timing, savedBinding) : '';
    const savedAction = fields.action === 'assign-behavior'
      ? next.customBehaviors.find(({ id }) => id === fields.behavior) : null;
    const bulkEdit = fields.action?.startsWith('bulk-');
    const timingEdit = fields.action === 'bulk-key-timing';
    this.setState({ model: next, draft: next.source, layer: Math.max(0, nextLayer),
      selectedKey: keyEdit && savedBinding !== undefined ? selectedKey : null,
      bulkKeys: bulkEdit ? this.state.bulkKeys : [], keepTap: timingEdit ? this.state.keepTap : false,
      replaceTap: false,
      binding: timingEdit ? this.state.binding : nextBinding,
      assignment: savedAction ? initialAssignment(savedAction, nextBinding, next.layers.length)
        : keyEdit || timingEdit ? this.state.assignment : null, pendingBehavior: null,
      notice: bulkEdit ? `Saved changes to ${fields.keys.length} selected keys.` : 'Keymap saved.' });
    return next;
  }

  async undoSource() {
    const { project, file, model } = this.state;
    const location = filePath(project, file);
    const history = this.undoHistory.get(location);
    const last = history?.at(-1);
    if (!last || !await this.canLeave()) return;
    if (last.revision !== model.revision) throw new Error('The keymap changed since your last edit. Reload the current file before editing.');
    const next = await this.save({ action: 'restore-source', source: last.source });
    history.pop();
    if (history.length && history.at(-1).revision !== next.revision) this.undoHistory.delete(location);
    this.setState({ notice: 'Last keymap change undone.', sourceCheck: null, quickAssign: false });
  }

  async selectKey(index, binding) {
    const { model, pendingBehavior, selectedKey, bulkMode } = this.state;
    if ((!bulkMode && selectedKey === index) || !await this.canDiscardBinding()) return;
    binding = baseBinding(model.timing, binding);
    const id = pendingBehavior || binding.split(' ')[0].slice(1);
    const action = model.customBehaviors?.find((item) => item.id === id);
    this.setState({ selectedKey: index, binding, notice: '', pendingBehavior: null,
      ...(this.state.errorScope === 'binding' ? { error: '', errorScope: '' } : {}),
      bulkMode: false, bulkKeys: [], keepTap: false,
      assignment: initialAssignment(action, binding, model.layers.length) }, () => {
      if (!this.state.quickAssign && matchMedia('(max-width: 880px)').matches) {
        document.querySelector('.binding-panel form')?.scrollIntoView({ block: 'nearest' });
      }
    });
  }

  async toggleKeySelection(index) {
    if (!this.state.bulkMode && !await this.canDiscardBinding()) return;
    this.setState(({ bulkMode, bulkKeys, selectedKey, pendingBehavior, model }) => {
      const keys = bulkMode ? bulkKeys : selectedKey === null ? [] : [selectedKey];
      const next = keys.includes(index) ? keys.filter(key => key !== index) : [...keys, index];
      if (bulkMode) return { bulkKeys: next };
      const action = model.customBehaviors?.find(({ id }) => id === pendingBehavior);
      return { bulkMode: true, bulkKeys: next, selectedKey: null, quickAssign: false,
        binding: '', keepTap: false, replaceTap: false, pendingBehavior: null,
        assignment: initialAssignment(action, '', model.layers.length) };
    });
  }

  quickBinding(value) {
    const { selectedKey, layer, project, file } = this.state;
    if (selectedKey === null || this.changed() || (!this.quickRunning && this.working)) return;
    this.quickQueue.push(value);
    if (this.quickRunning) return;
    this.quickRunning = true;
    this.keyboardRoot?.focus();
    this.run(async () => {
      let position = selectedKey;
      try {
        while (this.quickQueue.length && this.state.tab === 'keys' && this.state.quickAssign &&
          this.state.file === file && this.state.project.id === project.id && this.state.layer === layer) {
          const next = await this.save({ action: 'binding', layer, key: position, binding: this.quickQueue.shift() });
          if (!next || !this.state.quickAssign) break;
          const updated = next.layers[layer];
          position = updated.keys.findIndex((_, index) => index > position && !updated.protectedKeys?.[index]);
          if (position < 0) {
            this.setState({ selectedKey: null, binding: '', assignment: null });
            break;
          }
          await this.selectKey(position, next.layers[layer].keys[position]);
        }
      } finally {
        this.quickQueue.length = 0;
        this.quickRunning = false;
      }
    });
  }

  quickKey(event) {
    if (!this.state.quickAssign || (event.target !== this.keyboardRoot && !event.target.matches('.keycap')) ||
      event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.code === 'Escape') {
      event.preventDefault();
      this.quickQueue.length = 0;
      this.setState({ quickAssign: false, notice: 'Quick assign stopped. Use Undo to revert a saved change.' });
      return;
    }
    if (event.target.matches('[data-source-key]')) return;
    const physical = [keyboardRows.QWERTY[0], keyboardRows.QWERTY[1] + ';', keyboardRows.QWERTY[2] + ',./'];
    const positions = keyboardRows[this.state.quickLayout];
    const letter = /^Key[A-Z]$/.test(event.code) ? event.code.slice(3) : ({Semicolon:';',Comma:',',Period:'.',Slash:'/'})[event.code];
    const row = letter ? physical.findIndex(keys => keys.includes(letter)) : -1;
    const mapped = row < 0 ? undefined : positions[row][physical[row].indexOf(letter)] || letter;
    const code = ({ ';':'SEMI', ',':'COMMA', '.':'DOT', '/':'FSLH', "'":'SQT' })[mapped] || mapped ||
      (/^Digit[0-9]$/.test(event.code) ? `N${event.code.slice(-1)}` :
        /^F([1-9]|1[0-2])$/.test(event.code) ? event.code :
        ({Space:'SPACE',Enter:'RET',Backspace:'BSPC',Delete:'DEL',ArrowUp:'UP',ArrowDown:'DOWN',
          ArrowLeft:'LEFT',ArrowRight:'RIGHT',Home:'HOME',End:'END',PageUp:'PG_UP',PageDown:'PG_DN',
          Minus:'MINUS',Equal:'EQUAL',BracketLeft:'LBKT',BracketRight:'RBKT',Backslash:'BSLH',
          Backquote:'GRAVE',Quote:'SQT'})[event.code]);
    if (code && this.state.selectedKey !== null) {
      event.preventDefault();
      this.quickBinding(`&kp ${event.shiftKey ? `LS(${code})` : code}`);
    }
  }

  customBehaviorWorkspace() {
    const { behaviorTab } = this.state;
    return el('div', null,
      el('nav', { class: 'segmented behavior-nav', 'aria-label': 'Custom behavior editors' },
        ...[['behaviors', 'Behaviors'], ['definitions', 'Definitions'], ['combos', 'Combos'], ['conditional', 'Conditional layers']].map(([id, name]) =>
          el('button', { type: 'button', key: id, 'aria-pressed': behaviorTab === id,
            onClick: () => this.setState({ behaviorTab: id }) }, name))),
      behaviorTab === 'combos' ? null : behaviorTab === 'conditional' ? this.conditionalEditor()
        : behaviorTab === 'definitions' ? this.definitionEditor() : this.behaviorEditor());
  }

  definitionEditor() {
    const { model, busy, file } = this.state;
    return el(BehaviorCatalog, { key: file, model: model?.behaviorCatalog, busy: busy || this.changed(),
      onSave: (fields) => this.run(() => this.save(fields)),
      renderPositions: (value, onPick) => {
        const keys = model?.layers[0]?.keys;
        if (!keys || (value && !/^<\s*\d+(?:\s+\d+)*\s*>$/.test(value))) return null;
        const positions = value ? value.slice(1, -1).trim().split(/\s+/).map(Number) : [];
        return el('details', { class: 'behavior-details' }, el('summary', null, 'Pick hold trigger positions'),
          this.keyboard(keys, { positions, onKey: index => onPick(positions.includes(index)
            ? positions.filter(value => value !== index) : [...positions, index].sort((a, b) => a - b)) }));
      } });
  }

  conditionalEditor() {
    const { model, busy, file } = this.state;
    if (!model?.layers.length) return el('p', { class: 'hint' }, 'Open a keymap with visual layers to edit layer rules.');
    if (model.conditionalOrder) return el('p', { class: 'hint' }, 'Layer numbers depend on preprocessing. Edit layer rules in Source.');
    return el(ConditionalEditor, { key: file, rules: model.conditionalLayers || [], layers: model.layers,
      busy: busy || this.changed(), onSave: (fields) => this.run(() => this.save(fields)) });
  }

  behaviorEditor() {
    const { model, busy, project, file } = this.state;
    if (!model) return el('p', { class: 'hint' }, 'Create or select a keymap to make custom behaviors.');
    return el(CustomBehaviorEditor, {
      key: `${project.id}/${file}`, actions: model.customBehaviors || [], groups: this.keyGroups(), busy,
      canCreate: !this.changed(), canAssign: model.layers.length > 0,
      onCreate: (behavior) => this.run(async () => {
        await this.save({ action: 'custom-behavior', behavior });
        this.setState({ notice: `${behavior.name.trim()} created. Choose Assign to a key to use it.` });
        return true;
      }),
      onAssign: (id) => this.setState({ tab: 'keys', selectedKey: null, binding: '',
        assignment: null, pendingBehavior: id, bulkMode: false, bulkKeys: [], keepTap: false,
        notice: 'Pick a key, then apply the behavior to save it.' }),
    });
  }

  async validateSource(source) {
    const { project, file } = this.state;
    this.setState({ sourceCheck: null });
    const result = await request(
      `${endpoint}/${project.id}/keymap/validate?file=${encodeURIComponent(file)}`, 'POST', { source });
    this.setState({ sourceCheck: result });
  }

  async loadSource(file) {
    if (file.size > maxSourceBytes) throw new Error('Choose a keymap under 1 MiB.');
    let draft;
    try {
      draft = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
    } catch {
      throw new Error('The keymap must be a readable UTF-8 file.');
    }
    this.setState({ draft, sourceCheck: null, notice: '' });
    await this.validateSource(draft);
  }

  async applySource() {
    let saved;
    try {
      saved = await this.save({ source: this.state.draft });
    } catch (error) {
      if (!error.diagnostics) throw error;
      this.setState({ sourceCheck: { diagnostics: error.diagnostics } });
      return;
    }
    if (saved) {
      const warnings = saved.validationWarnings || [];
      this.setState({ sourceCheck: { diagnostics: [], warnings },
        notice: warnings.length ? 'Keymap applied with warnings.' : 'Syntax checked. Keymap applied.' });
    }
  }

  goToDiagnostic({ line, column }) {
    const field = this.sourceField;
    const lines = field.value.split('\n');
    const offset = lines.slice(0, line - 1).reduce((sum, text) => sum + text.length + 1, 0) + column - 1;
    field.focus();
    field.setSelectionRange(offset, offset);
    field.scrollTop = Math.max(0, (line - 3) * parseFloat(getComputedStyle(field).lineHeight));
  }

  openSourceAt(line) {
    const saved = !this.changed();
    this.setState({ tab: 'source' }, () => {
      if (saved && line && this.sourceField) this.goToDiagnostic({ line, column: 1 });
    });
  }

  async createKeymap() {
    const { project, createName, keyCount } = this.state;
    const keys = Array.from({ length: Number(keyCount) }, () => '&none');
    const lines = [];
    for (let index = 0; index < keys.length; index += 12) {
      lines.push('                ' + keys.slice(index, index + 12).join(' '));
    }
    const source = ['#include <behaviors.dtsi>', '#include <dt-bindings/zmk/keys.h>', '', '/ {',
      '    keymap {', '        compatible = "zmk,keymap";', '        default_layer {',
      '            bindings = <', ...lines, '            >;', '        };', '    };', '};', ''].join('\n');
    const model = await request(filePath(project), 'POST', { name: createName, source });
    const file = model.file;
    this.setState({ project: { ...project, keymaps: [...project.keymaps, file].sort() }, model, file,
      draft: model.source, sourceCheck: null, newFile: false, layer: 0, selectedKey: null, tab: 'keys',
      bulkMode: false, bulkKeys: [], keepTap: false,
      layoutChoice: 'auto', assignment: null, pendingBehavior: null,
      targets: suggestedTargets(project, file), notice: 'Keymap created.' });
    localStorage.setItem(`zmk-keymap-${project.id}`, file);
  }

  async build() {
    const { project, file, model, targets, manual, jobs, refresh, buildBackend } = this.state;
    const job = await request(`${endpoint}/${project.id}/builds`, 'POST', {
      file, revision: model?.revision, targets, manual, refresh, ...(platform.desktop ? { backend: buildBackend } : {}),
    });
    this.followLog = true;
    this.setState({ jobs: [job, ...jobs].slice(0, 20), jobId: job.id, log: '', logsOpen: true, tab: 'build',
      refresh: false }, () => this.resultsView?.scrollIntoView({ block: 'nearest' }));
  }

  async addResetTarget(board) {
    const { project } = this.state;
    const next = await request(`${endpoint}/${project.id}/reset-target`, 'POST', { board });
    this.setState({
      project: next.project,
      resetBoard: board,
      notice: next.added ? `Reset target saved to ${next.project.buildFile}. Select it when you need to build it.` : 'A reset target already exists for this board.',
    });
  }

  async addManualTarget(form) {
    const { project, manual } = this.state;
    const data = new FormData(form);
    const target = Object.fromEntries(['board', 'shield', 'snippet', 'cmake-args', 'artifact-name']
      .map(name => [name, data.get(name).trim()]));
    if (data.has('persist')) {
      const next = await request(`${endpoint}/${project.id}/build-config`, 'POST', target);
      this.setState(({ targets }) => ({ project: next.project, targets: [...new Set([...targets, next.targetId])],
        notice: next.added ? `Target saved to ${next.project.buildFile}.` : 'Existing build target selected.' }));
    } else {
      if (manual.length >= 8) throw new Error('Remove a temporary target before adding more than eight.');
      this.setState({ manual: [...manual, target], notice: 'Temporary target added to this build session.' });
    }
    form.reset();
  }

  async enableFeatures(config) {
    const { project, file, model } = this.state;
    const next = await request(`${endpoint}/${project.id}/feature-config`, 'POST',
      { config, file, revision: model.revision });
    this.setState({ notice: `Enabled ${next.options.join(', ')} in ${next.file}. Rebuild to check the effective configuration.` });
  }

  async removeResetTarget(target) {
    const { project, targets } = this.state;
    const query = new URLSearchParams({ target: target.id, board: target.board });
    const next = await request(`${endpoint}/${project.id}/reset-target?${query}`, 'DELETE');
    const retained = project.targets.filter(row => row.id !== target.id);
    this.setState({ project: next, targets: next.targets.filter((_, index) =>
      targets.includes(retained[index]?.id)).map(row => row.id), notice: 'Reset target removed from the build configuration.' });
  }

  downloadSource() {
    const { model, file } = this.state;
    if (platform.desktop) return this.run(async () => {
      const name = stripFile(file) + '.keymap';
      const saved = await platform.run('desktop_save_keymap', { name, source: model.source });
      this.setState({ notice: saved ? `Keymap exported as ${saved.name}.` : 'Export canceled.' });
    });
    const url = URL.createObjectURL(new Blob([model.source], { type: 'text/plain' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = file.split('/').pop();
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  async openNativeProject() {
    const project = await platform.run('desktop_open_project');
    if (project) {
      await this.openProject(project.id);
      this.setState(({ projects }) => ({ projects: [...projects, project], notice: importNotice(project) }));
    }
  }

  exportLink(path, name) {
    if (platform.desktop) return el('button', { type: 'button', class: 'download', key: name,
      disabled: this.state.busy, onClick: () => this.run(async () => {
        const saved = await platform.run('desktop_export', { path });
        this.setState({ notice: saved ? `Exported ${typeof saved === 'string' ? saved : name}.` : 'Export canceled.' });
      }) }, `Save ${name}…`);
    return el('a', { class: 'download', key: name, href: path, download: name }, `Download ${name}`);
  }

  importForm() {
    const { busy, location, sourceKind, ref, localMounted, importText, buildBackend, buildEnvironment, nativeBuilds } = this.state;
    const nativeSetup = buildBackend === 'native' ? buildEnvironment : null;
    return el('form', { class: 'import-card panel', onSubmit: (event) => {
      event.preventDefault();
      this.run(async () => {
        if (sourceKind === 'local' && platform.desktop) return this.openNativeProject();
        if (sourceKind === 'standalone') return this.openStandalone(location || 'imported.keymap', importText, 'clipboard');
        return this.importProject(sourceKind, location, ref);
      });
    } },
    el('h2', null, 'Open a ZMK project'),
    this.mountedProjectPicker(),
    el('div', { class: 'segmented', role: 'group', 'aria-label': 'Source type' },
      ...[['github', 'GitHub'], ['local', platform.desktop ? 'Local folder' : 'Mounted folder'], ['standalone', 'Paste keymap']].map(([kind, label]) =>
        el('button', { type: 'button', 'aria-pressed': sourceKind === kind, disabled: busy,
          onClick: () => this.setState({ sourceKind: kind, location: '' }) }, label))),
    sourceKind === 'local' && platform.desktop ? el('p', { class: 'hint' }, 'Choose a ZMK project folder to import a copy.')
      : sourceKind === 'standalone' ? el('div', { class: 'layer-tools-grid' },
      el('label', null, 'Filename', el('input', { value: location, placeholder: 'imported.keymap', disabled: busy,
        onInput: e => this.setState({location:e.target.value}) })),
      el('label', null, 'Keymap source', el('textarea', { value: importText, required: true, rows: 8, spellcheck: false,
        onInput: e => this.setState({importText:e.target.value}) }))) : sourceKind === 'local' && !localMounted
      ? el('p', { class: 'hint' }, 'Start with ', el('code', null, './devrun.sh --source FOLDER'), ' to mount a project.')
      : el('label', null, sourceKind === 'github' ? 'Repository URL' : 'Path inside the mount',
        el('input', { required: sourceKind === 'github', value: location, disabled: busy,
          placeholder: sourceKind === 'github' ? 'https://github.com/owner/zmk-config' : '.',
          onInput: (e) => this.setState({ location: e.target.value }) })),
    sourceKind === 'github' && el('label', null, 'Branch or tag',
      el('input', { value: ref, disabled: busy, placeholder: 'Default branch',
        onInput: (e) => this.setState({ ref: e.target.value }) })),
    el('div', { class: 'actions' }, el('button', { class: 'primary', type: 'submit', disabled: busy || (sourceKind === 'local' && !localMounted && !platform.desktop) },
      busy ? 'Opening…' : sourceKind === 'local' && platform.desktop ? 'Choose project folder…' : 'Import project'),
      (platform.desktop || window.showOpenFilePicker) && el('button', { type: 'button', disabled: busy,
        onClick: () => this.run(() => this.openLocalFile()) }, 'Open local keymap')),
    platform.desktop && nativeBuilds && sourceKind === 'github' && nativeSetup?.state !== 'ready' && el('div', { class: 'build-route' },
      nativeSetup?.steps ? progressView('Installing build tools', nativeSetup.steps, nativeSetup.startedAt)
        : el('p', { class: 'hint', role: 'status' }, nativeSetup?.message || 'Install the macOS build tools to use the app’s Git.'),
      nativeSetup?.state !== 'installing' && el('button', { type: 'button', disabled: busy,
        onClick: () => this.prepareBuildEnvironment('native') }, 'Install build tools')),
    el('div', { class: 'build-route' }, el('p', { class: 'hint', id: 'demo-help' },
      'The Corne demo is for practicing keymap editing. For firmware and board settings, open a ZMK project.'),
      el('button', { type: 'button', disabled: busy, 'aria-describedby': 'demo-help', onClick: () => this.run(() => {
        const keys = Array.from({ length: 42 }, (_, i) => i < 26 ? `&kp ${String.fromCharCode(65 + i)}` : '&trans');
        return this.openStandalone('corne.keymap', `#include <behaviors.dtsi>\n#include <dt-bindings/zmk/keys.h>\n/ { keymap { compatible = "zmk,keymap"; demo { bindings = <${keys.join(' ')}>; }; }; };\n`, 'demo');
      }) }, 'Open demo')));
  }

  keyboard(keys, selection, current, combosByKey) {
    const { project, file, model, selectedKey, busy, layoutChoice, bulkMode, bulkKeys } = this.state;
    const native = model.physicalLayouts || [];
    const options = [...native, ...layouts].filter((layout) => layout.keys.length === keys.length);
    const choice = options.some(({ id }) => id === layoutChoice) || layoutChoice === 'grid' ? layoutChoice : 'auto';
    const layout = chooseLayout(file, project.keyboards, keys.length, choice, native);
    const actions = new Map((model.customBehaviors || []).map((item) => [`&${item.id}`, item]));
    const cap = (index, style) => {
      const original = keys[index];
      const binding = baseBinding(model.timing, original);
      const protectedKey = current?.protectedKeys?.[index];
      const comboNames = combosByKey?.get(index);
      const comboDescription = comboNames ? `Combos: ${comboNames.join(', ')}` : '';
      const comboMarker = comboNames && el('span', { class: 'combo-marker', 'aria-hidden': 'true' });
      if (!selection && (protectedKey || current?.visualError)) {
        const reason = current.visualError || protectedKey.reason;
        const options = protectedKey?.bindings || [binding];
        return el('button', { key: index, type: 'button', class: 'keycap source-key', style, disabled: busy,
          'data-source-key': '',
          title: [`${reason} · ${options.join(' / ')} · Edit in Source`, comboDescription].filter(Boolean).join(' · '),
          'aria-label': `Key ${index + 1}: ${reason}. Edit in Source`, 'aria-description': comboDescription || undefined,
          onClick: event => {
            if (!event.metaKey && !event.ctrlKey) this.openSourceAt(protectedKey?.line || current.sourceLine);
          } },
        el('span', { class: 'position' }, index + 1),
        el('span', { class: 'key-face' }, el('span', { class: 'key-label' }, options.length === 1 ? options[0] : 'Conditional'),
          el('span', { class: 'key-label key-detail' }, 'Source')), comboMarker);
      }
      const hasTiming = original !== binding;
      const custom = actions.get(binding.split(' ')[0]);
      const [main, detail] = displayBinding(binding, custom, model.layers);
      const description = describeBinding(binding, custom, model.layers);
      return el('button', { key: index, type: 'button', class: 'keycap',
        title: [description || custom?.name, binding, hasTiming && 'Custom timing', comboDescription].filter(Boolean).join(' · '), style,
        'aria-label': `Key ${index + 1}: ${binding}`, 'aria-description': comboDescription || undefined,
        'aria-pressed': selection ? selection.positions.includes(index) : bulkMode ? bulkKeys.includes(index) : selectedKey === index,
        disabled: busy,
        onPointerDown: selection ? undefined : event => {
          if (event.button !== 0 || !(event.metaKey || event.ctrlKey)) return;
          // macOS can turn Control-click into a context menu instead of a click.
          event.preventDefault();
          event.currentTarget.focus();
          this.toggleKeySelection(index);
        },
        onContextMenu: selection ? undefined : event => { if (event.ctrlKey) event.preventDefault(); },
        onClick: event => {
          if (selection) selection.onKey(index);
          else if (!(event.metaKey || event.ctrlKey)) this.selectKey(index, binding);
          else if (event.detail === 0) this.toggleKeySelection(index);
        } },
      el('span', { class: 'position' }, index + 1),
      el('span', { class: 'key-face' }, el('span', { class: `key-label${/.{5}|[⇧⌃⌥⌘]../.test(main) ? ' key-long' : ''}` }, main),
        detail && el('span', { class: 'key-label key-detail' }, detail)),
      hasTiming && el('span', { class: 'timing-dot', 'aria-label': 'Custom timing' }), comboMarker);
    };
    return el('div', { class: 'key-layout', ref: !selection ? node => { this.keyboardRoot = node; } : undefined,
      tabIndex: !selection && this.state.quickAssign ? -1 : undefined,
      onKeyDown: !selection ? event => this.quickKey(event) : undefined },
      layout ? layoutView(layout, cap) : el('div', { class: 'position-grid', role: 'group', 'aria-label': 'Keys in binding order' },
        ...keys.map((_, index) => cap(index))),
      el('div', { class: 'layout-bar' },
        options.length > 0 && el('label', { class: 'layout-choice' }, 'Keyboard layout',
          el('select', { value: choice, onChange: (event) => this.setState({ layoutChoice: event.target.value }) },
            el('option', { value: 'auto' }, choice === 'auto' && layout ? `Automatic · ${layout.name}` : 'Automatic'),
            ...options.map(({ id, name }) => el('option', { key: id, value: id }, name)),
            el('option', { value: 'grid' }, 'Binding order'))),
        !selection && el('input', { type: 'file', hidden: true, accept: '.json,application/json', 'aria-label': 'Layout JSON file',
          ref: (field) => { this.layoutFile = field; }, onChange: (event) => {
            const file = event.currentTarget.files[0];
            event.currentTarget.value = '';
            if (file) this.run(async () => {
              if (file.size > maxSourceBytes) throw new Error('Choose a layout under 1 MiB.');
              const next = await this.save({ action: 'layout-json', layout: JSON.parse(await file.text()) });
              this.setState({ layoutChoice: next.physicalLayouts.find(layout => layout.selected && layout.id.startsWith('project-json-'))?.id || 'auto' });
            });
          } }),
        !selection && el('button', { type: 'button', disabled: busy || this.changed(),
          onClick: () => this.layoutFile.click() }, 'Import layout JSON'),
        !selection && el('span', { class: 'hint' }, `${keys.length} positions`)),
      layout?.note && el('p', { class: 'hint' }, layout.note));
  }

  layoutCatalog() {
    const layout = layouts.find(({ id }) => id === this.state.catalogLayout);
    return el('section', { class: 'panel layout-catalog' },
      el('div', { class: 'section-top' }, el('h2', null, 'Keyboard layouts'),
        el('label', { class: 'layout-choice' }, 'Preview layout',
          el('select', { value: layout.id, onChange: (event) => this.setState({ catalogLayout: event.target.value }) },
            ...layouts.map(({ id, name }) => el('option', { key: id, value: id }, name))))),
      layout.note && el('p', { class: 'hint' }, layout.note),
      previewLayout(layout));
  }

  sourceLayoutPreview() {
    const { file, project, model, layoutChoice } = this.state;
    const options = [...(model.physicalLayouts || []), ...matchingLayouts(file, project.keyboards)];
    const layout = options.find(({ id }) => id === layoutChoice) || options.find(({ selected }) => selected)
      || options.reduce((largest, item) => !largest || item.keys.length > largest.keys.length ? item : largest, null);
    return el('section', { class: 'panel' },
      el('div', { class: 'section-top' },
        el('p', { class: 'hint' }, model.visualError),
        el('button', { onClick: () => this.setState({ tab: 'source' }) }, 'Edit source')),
      layout && el('div', { class: 'key-layout' },
        el('label', { class: 'layout-choice' }, 'Layout preview',
          el('select', { value: layout.id, onChange: (event) => this.setState({ layoutChoice: event.target.value }) },
            ...options.map(({ id, name }) => el('option', { key: id, value: id }, name)))),
        layout.note && el('p', { class: 'hint' }, layout.note),
        previewLayout(layout)));
  }

  keyEditor() {
    const { model, layer, selectedKey, binding, group, filter, busy, assignment, pendingBehavior, quickAssign, quickLayout,
      bulkMode, bulkKeys, keepTap } = this.state;
    const groups = this.keyGroups();
    if (!model) return el('p', { class: 'hint' }, 'Create a keymap to start assigning keys.');
    const current = model.layers[layer];
    if (!current) return this.sourceLayoutPreview();
    const { showCombos } = this.state;
    const comboItems = model.combos?.items || [];
    const visibleCombos = showCombos ? comboItems.filter(({ editable, layers }) =>
      editable && (!layers.length || layers.includes(layer))) : [];
    const combosByKey = new Map();
    for (const { name, positions } of visibleCombos) {
      for (const position of positions) {
        if (!combosByKey.has(position)) combosByKey.set(position, []);
        combosByKey.get(position).push(name);
      }
    }
    const custom = (model.customBehaviors || []).filter(item => !model.conditionalOrder || (
      item.hold !== 'mo' && item.tap !== 'tog'));
    const editable = current.visualError ? [] : current.keys.flatMap((_, index) => current.protectedKeys?.[index] ? [] : [index]);
    const selection = (bulkMode ? bulkKeys : selectedKey === null ? [] : [selectedKey]).filter(index => editable.includes(index));
    const savedBindings = selection.map(index => baseBinding(model.timing, current.keys[index]));
    const savedBinding = savedBindings.every(value => value === savedBindings[0]) ? savedBindings[0] || '' : '';
    const savedLabel = savedBinding.split(' ', 1)[0].slice(1);
    const keyTiming = model.timing?.keys?.[current.keys[selectedKey]?.split(' ', 1)[0].slice(1)];
    const timingDefaults = model.timing?.supported?.[savedLabel];
    const action = custom.find(({ id }) => id === assignment?.id);
    const pending = custom.find(({ id }) => id === pendingBehavior);
    const supportsKeepTap = action?.kind === 'auto-shift' || action?.kind === 'hold-tap' && action.tap === 'kp';
    const allTapKeys = savedBindings.every(value => hasTapKeycode(value, custom));
    const standardModTap = bulkMode && !action && /^&mt(?:\s|$)/.test(binding.trim());
    const keepStandardTap = standardModTap && !this.state.replaceTap;
    const keepingTap = bulkMode && supportsKeepTap && keepTap;
    const incomplete = keepStandardTap ? !allTapKeys || !/^&mt\s+\S+/.test(binding.trim())
      : keepingTap ? !allTapKeys || (action.kind === 'hold-tap' && !String(assignment.values.hold).trim())
      : assignmentIncomplete(action, assignment?.values);
    const timingKeys = savedBindings.filter(value => Object.hasOwn(model.timing?.supported || {}, value.split(' ', 1)[0].slice(1)));
    const hasTimingOverrides = selection.some(index => model.timing?.keys?.[current.keys[index].split(' ', 1)[0].slice(1)]);
    const pendingEdit = this.hasBindingDraft();
    const draftRef = binding.trim().split(' ', 1)[0];
    const description = describeBinding(binding, custom.find(({ id }) => `&${id}` === draftRef), model.layers);
    const listedBehaviors = model.conditionalOrder ? behaviors.filter(value => !/^&(mo|to|tog|sl|lt)\s/.test(value)) : behaviors;
    const values = group === 'Behaviors' ? listedBehaviors : (groups[group] || groups.Letters).map((key) => `&kp ${key}`);
    const matching = filter.trim()
      ? [...new Set(Object.values(groups).flat())].filter(key => matchesKeycode(key, filter.trim())).map(key => `&kp ${key}`)
        .concat(listedBehaviors.filter(key => matchesBehavior(key, filter)))
      : values;
    return el('div', { class: 'editor-grid' },
      el('section', { class: 'panel keyboard-panel' },
        el('div', { class: 'layer-bar' }, el('h2', null, 'Layers'),
          el('div', { class: 'layers', role: 'group', 'aria-label': 'Layers' },
            ...model.layers.map((item, index) => el('button', { 'aria-pressed': layer === index,
              onClick: async () => {
                if (index !== layer && await this.canDiscardBinding()) {
                  this.setState({ layer: index, selectedKey: null, bulkMode: false, bulkKeys: [], binding: '', assignment: null, keepTap: false });
                }
              } },
            !model.conditionalOrder && el('span', { class: 'layer-index' }, index), item.label, item.conditional && ' · Conditional'))),
          el('button', { class: 'add-layer', disabled: busy || this.changed() || !model.layers.some(item => !item.visualError), onClick: async () => {
            if (!await this.canDiscardBinding()) return;
            const name = await askLayerName();
            if (name?.trim()) this.run(() => this.save({ action: 'layer', name: name.trim() }));
          } }, 'Add layer')),
        model.conditionalOrder && el('p', { class: 'hint' }, 'Layers appear in source order. Preprocessing can change their numbers.'),
        current.visualError && el('div', { class: 'actions' }, el('p', { class: 'hint' }, current.visualError),
          el('button', { onClick: () => this.openSourceAt(current.sourceLine) }, 'Edit layer in Source')),
        !current.visualError && current.protectedKeys && el('p', { class: 'hint' },
          'Keys marked Source come from a conditional or a macro. Select one to edit its definition in Source.'),
        el('div', { class: 'actions key-tools' }, el('button', { 'aria-pressed': quickAssign, disabled: busy || this.changed() || !editable.length,
          onClick: () => this.setState({ quickAssign: !quickAssign, bulkMode: false, bulkKeys: [], keepTap: false,
            ...(bulkMode ? { binding: '', assignment: null } : {}) }) }, 'Quick assign'),
        current.keys.length > 0 && el('label', { class: 'combo-release' },
          el('input', { type: 'checkbox', checked: showCombos,
            onChange: event => this.setState({ showCombos: event.currentTarget.checked }) }), 'Show combos'),
        el('button', { type: 'button', disabled: busy || Boolean(model.combos?.error),
          onClick: () => this.setState({ tab: 'behaviors', behaviorTab: 'combos' }) }, 'Edit combos'),
        !bulkMode && !quickAssign && editable.length > 0 && el('p', { class: 'hint' }, '⌘-click or Ctrl-click to select multiple keys.'),
        bulkMode && el('p', { class: 'hint', role: 'status' }, `${bulkKeys.length} selected on ${current.label}.`),
        quickAssign && el('label', { class: 'typing-layout' }, 'Typing layout', el('select', { value: quickLayout,
          onChange: e => this.setState({ quickLayout: e.target.value }) },
        ...Object.keys(keyboardRows).map(name => el('option', { key: name, value: name }, name))))),
        quickAssign && editable.length > 0 && el('p', { class: 'hint' }, 'Select a key, then type or choose a palette entry to save and advance. Press Esc to stop.'),
        current.keys.length > 0 && this.keyboard(current.keys, null, current, combosByKey),
        showCombos && current.keys.length > 0 && el('div', { class: 'keymap-combos' },
          visibleCombos.length > 0
            ? el('ul', { class: 'hint', 'aria-label': 'Combos on this layer' },
              ...visibleCombos.map(({ name, positions, binding }) => el('li', { key: name },
                el('strong', null, name), ` · Keys ${positions.map(index => index + 1).join(' + ')} → `,
                el('code', null, binding))))
            : el('p', { class: 'hint' }, 'No combos to display on this layer.'),
          (model.combos?.error || comboItems.some(({ editable }) => !editable)) &&
            el('p', { class: 'hint' }, 'Some combo definitions require viewing in Source.')),
        !current.conditional && el(LayerTools, { key: `${model.revision}/${layer}`, layer, layers: model.layers,
          conditionalOrder: model.conditionalOrder, busy: busy || this.changed(),
          onLayer: async (operation, value) => await this.canDiscardBinding() && this.run(() => this.save({ action: 'edit-layer', layer, operation, value })),
          onSensors: async (bindings) => await this.canDiscardBinding() && this.run(() => this.save({ action: 'sensor-bindings', layer, bindings })) })),
      el('section', { class: 'panel binding-panel' },
        el('div', { class: 'binding-heading' },
          el('h2', null, bulkMode ? 'Selected keys' : selectedKey === null ? 'Bindings' : `Key ${selectedKey + 1}`),
          selection.length > 0 && el('p', { class: 'binding-saved hint' }, 'Saved: ',
            savedBinding ? el('code', null, savedBinding) : 'Multiple bindings')),
        bulkMode && el('div', { class: 'actions key-selection' },
          el('button', { type: 'button', disabled: busy || bulkKeys.length === editable.length,
            onClick: () => this.setState({ bulkKeys: editable }) }, current.protectedKeys ? 'Select all editable keys' : 'Select all keys'),
          el('button', { type: 'button', disabled: busy || !bulkKeys.length,
            onClick: () => this.setState({ bulkKeys: [] }) }, 'Clear selection')),
        !selection.length
          ? el('p', { class: 'hint', role: pending ? 'status' : undefined },
            bulkMode ? 'Select keys to edit together.' : pending ? `Select a key for ${pending.name}, then choose Apply binding.`
              : 'Select a key to change its ZMK behavior.')
          : el('form', { class: action ? undefined : 'binding-form', onSubmit: (event) => {
            event.preventDefault();
            const positions = bulkMode ? { keys: selection } : { key: selectedKey };
            this.run(() => this.save(action
              ? { action: bulkMode ? 'bulk-assign-behavior' : 'assign-behavior', layer, ...positions, behavior: action.id, keepTap: keepingTap,
                values: Object.fromEntries(Object.entries(assignment.values).map(([slot, value]) =>
                  [slot, slot !== 'key' && ['mo', 'tog'].includes(action[slot]) ? Number(value) : value])) }
              : { action: bulkMode ? 'bulk-binding' : 'binding', layer, ...positions, binding, keepTap: keepStandardTap }), 'binding');
          } },
          custom.length > 0 && el('label', null, 'Custom behavior',
            el('select', { value: action?.id || '', 'aria-label': 'Custom behavior', disabled: busy, onChange: (event) => {
              const next = custom.find(({ id }) => id === event.target.value);
              this.setState({ assignment: initialAssignment(next, bulkMode ? '' : savedBinding, model.layers.length),
                keepTap: bulkMode && allTapKeys && (next?.kind === 'auto-shift' || next?.kind === 'hold-tap' && next.tap === 'kp') });
            } }, el('option', { value: '' }, 'Standard or direct binding'),
            ...custom.map((item) => el('option', { value: item.id, key: item.id },
              `${item.name} · ${behaviorTitle(item)}`)))),
          bulkMode && supportsKeepTap && el('label', { class: 'combo-release' },
            el('input', { type: 'checkbox', checked: keepTap, disabled: busy, onChange: e => this.setState({ keepTap: e.target.checked }) }),
            'Keep each key’s tap keycode'),
          standardModTap && el('label', { class: 'combo-release' },
            el('input', { type: 'checkbox', checked: keepStandardTap, disabled: busy,
              onChange: event => this.setState({ replaceTap: !event.target.checked }) }),
            'Keep each key’s tap keycode'),
          (keepingTap || keepStandardTap) && !allTapKeys &&
            el('p', { class: 'hint' }, 'Keeping taps requires a tap keycode on every selected key.'),
          action ? el(BehaviorAssignment, { key: action.id, action, values: assignment.values, layers: model.layers,
            groups, busy, keepTap: keepingTap, onInput: (slot, value) => this.setState({
              assignment: { ...assignment, values: { ...assignment.values, [slot]: value } },
            }) })
            : el('label', null, 'ZMK binding', el('input', { value: binding, spellcheck: false, disabled: busy,
              onInput: (event) => this.setState({ binding: event.target.value }) })),
          !action && description && el('p', { class: 'binding-meaning' },
            keepStandardTap ? description.replace(/^Tap .+, hold/, 'Each key keeps its tap, hold') : description),
          el('div', { class: 'binding-apply' },
            this.state.errorScope === 'binding' && el('p', { class: 'field-error', role: 'alert' }, this.state.error),
            el('button', { class: 'primary', disabled: busy || this.changed() || incomplete || !pendingEdit,
              'aria-describedby': 'apply-status' }, bulkMode ? 'Apply binding to selection' : 'Apply binding'),
            el('p', { id: 'apply-status', class: pendingEdit ? 'hint pending-binding' : 'hint', 'aria-live': 'polite' },
              pendingEdit ? 'Not saved yet. Apply to save.'
                : bulkMode ? 'The selected keys show their saved bindings.' : 'Current binding is saved.'))),
        bulkMode && selection.length > 0 && el('details', { class: 'key-timing', key: `batch/${layer}` },
          el('summary', null, 'Selected key properties'),
          timingKeys.length === selection.length ? el('div', null,
            el('p', { class: 'hint key-batch-hint' }, 'Set only the options you want to change. Each key keeps its own binding and other options.'),
            el(TimingProperties, { key: model.revision, batch: true, values: {}, busy: busy || this.changed(),
              onSave: values => Object.keys(values).length ? this.run(() => this.save({ action: 'bulk-key-timing', layer, keys: bulkKeys, values }))
                : this.setState({ notice: 'Enter at least one option to apply.' }),
              onReset: hasTimingOverrides ? async () => {
                if (await confirmAction(`Use default options for all ${bulkKeys.length} selected keys?`))
                  this.run(() => this.save({ action: 'bulk-key-timing', layer, keys: bulkKeys, reset: true }));
              } : undefined }))
            : el('p', { class: 'hint' }, `${timingKeys.length} of ${selection.length} selected keys support these options. Select only Hold-Tap keys.`)),
        !bulkMode && timingDefaults && el('details', { class: 'key-timing', key: `${layer}/${selectedKey}`, open: !!keyTiming },
          el('summary', null, 'Key properties', keyTiming && el('span', { class: 'hint' }, 'Custom timing')),
          el('p', { class: 'hint' }, 'Applies to this key on the selected layer. Blank fields inherit the defaults.'),
          el(TimingProperties, { key: model.revision, values: keyTiming?.values || {},
            defaults: { ...timingDefaults, ...model.timing.defaults },
            busy: busy || this.changed(),
            onSave: (values) => this.run(() => this.save({ action: 'key-timing', layer, key: selectedKey, values })) })),
        selection.length > 0 && !action && el('div', { class: 'picker' },
          el(BindingTools, { key: JSON.stringify([this.state.file, layer, selection]), savedBinding, groups, layers: model.layers,
            allowLayerActions: !model.conditionalOrder, busy, onPick: value => quickAssign
            ? this.quickBinding(value) : this.setState({ binding: value }) }),
          el('label', null, 'Find a keycode or behavior', el('input', { type: 'search', value: filter,
            onInput: (event) => this.setState({ filter: event.target.value }) })),
          el('div', { class: 'groups', role: 'group', 'aria-label': 'Binding categories' },
            ...[...Object.keys(groups), 'Behaviors'].map((name) =>
              el('button', { 'aria-pressed': name === group, onClick: () => this.setState({ group: name, filter: '' }) }, name))),
          el('div', { class: 'palette' }, ...matching.map((value) =>
            el('button', { key: value, title: behaviorOptions[value] || [value, keycodeDescription(value.slice(4))].filter(Boolean).join(' · '),
              'aria-pressed': value === binding.trim(),
              onClick: () => quickAssign ? this.quickBinding(value) : this.setState({ binding: value }) },
              value.startsWith('&kp ') ? value.slice(4) : behaviorOptions[value])),
          !matching.length && el('p', { class: 'hint' }, 'No matches. Enter a custom binding above.')))));
  }

  propertiesEditor() {
    const { model, busy } = this.state;
    const timing = model?.timing;
    return el('section', { class: 'panel timing-panel' },
      el('h2', null, 'Hold-Tap defaults'),
      el('p', { class: 'hint' }, 'Shared source values are filled in. Change a field to set it for all Hold-Tap behaviors. Select a key in Keymap to set its own values.'),
      timing?.error ? el('p', { class: 'error' }, timing.error)
        : timing?.supported && Object.keys(timing.supported).length > 0 && model.layers.length > 0
          ? el(TimingProperties, { key: model.revision, values: timing.defaults, busy: busy || this.changed(),
            sourceDefaults: commonTimingDefaults(timing.supported),
            onSave: (values) => this.run(() => this.save({ action: 'timing-defaults', values })) })
          : el('p', { class: 'hint' }, 'Select a keymap with inline layers and Hold-Tap behaviors to set defaults.'));
  }

  comboEditor(visible) {
    const { model, busy, project, file, error, errorScope } = this.state;
    if (!model) return visible ? el('p', { class: 'hint' }, 'Create or select a keymap to edit combos.') : null;
    return el(ComboEditor, { key: `${project.id}/${file}`, visible, model: model.combos || { items: [] },
      layers: model.layers, actions: model.customBehaviors || [], groups: this.keyGroups(), busy: busy || this.changed(),
      renderKeyboard: (keys, positions, onKey) => this.keyboard(keys, { positions, onKey }),
      error: errorScope === 'combo' ? error : '',
      onSave: (fields) => this.run(() => this.save(fields), 'combo') });
  }

  sourceEditor() {
    const { draft, busy, model, sourceCheck } = this.state;
    if (!model) return el('p', { class: 'hint' }, 'Create a keymap to edit its source.');
    const issues = sourceCheck?.diagnostics;
    return el('section', { class: 'panel source-panel' },
      el('div', { class: 'section-top' }, el('div', null, el('h2', null, 'Devicetree source'),
        el('p', { class: 'hint' }, 'Paste source or load a keymap file. The firmware build resolves includes, macros and behaviors.')),
      el('div', { class: 'actions' },
        el('button', { disabled: busy || !draft.trim(), onClick: () => this.run(() => this.validateSource(draft)) },
          'Check syntax'),
        el('button', { class: 'primary', disabled: busy || !this.changed(),
          onClick: () => this.run(() => this.applySource()) }, 'Check & apply'))),
      el('div', { class: 'actions source-files', role: 'group', 'aria-label': 'Keymap file' },
        el('input', { type: 'file', hidden: true, accept: '.keymap,.dts,.dtsi,.txt,text/plain',
          ref: (field) => { this.sourceFile = field; }, 'aria-label': 'Keymap file to load',
          onChange: async (event) => {
            const file = event.currentTarget.files[0];
            event.currentTarget.value = '';
            if (file && await this.canLeave()) this.run(() => this.loadSource(file));
          } }),
        el('button', { disabled: busy, onClick: () => this.sourceFile.click() }, 'Load .keymap'),
        (platform.desktop || window.showSaveFilePicker) && el('button', { disabled: busy || !draft.trim(),
          onClick: () => this.run(() => this.writeLocalFile()) }, 'Save to local file'),
        el('button', { disabled: busy, onClick: () => this.downloadSource() }, platform.desktop ? 'Export saved .keymap…' : 'Download .keymap'),
        (platform.desktop || navigator.clipboard) && el('button', { disabled: busy, onClick: () => this.run(async () => {
          if (platform.desktop) await platform.run('desktop_copy', { text: draft });
          else await navigator.clipboard.writeText(draft);
          this.setState({ notice: 'Keymap copied.' });
        }) }, 'Copy source')),
      issues?.length > 0 && el('div', { class: 'source-diagnostics error', role: 'alert' },
        el('strong', null, 'Fix the source syntax before applying it.'),
        el('ul', null, ...issues.map((issue, index) => el('li', { key: index },
          el('button', { disabled: busy, onClick: () => this.goToDiagnostic(issue) },
            `Line ${issue.line}, column ${issue.column}`), ' ', issue.message)))),
      issues?.length === 0 && el('p', { class: 'source-diagnostics hint', role: 'status' }, 'Devicetree syntax check passed.'),
      sourceCheck?.warnings?.length > 0 && el('ul', { class: 'source-diagnostics' },
        ...sourceCheck.warnings.map(warning => el('li', { key: warning }, warning))),
      el('details', { class: 'behavior-details source-format' }, el('summary', null, 'Format and includes'),
      el('form', { class: 'layer-tools-row', onSubmit: e => {
        e.preventDefault();
        const form = new FormData(e.currentTarget);
        this.run(() => this.formatSource(Number(form.get('columns')), form.has('physical')));
      } }, el('label', null, 'Keys per line', el('input', { name:'columns', type:'number', min:1, max:32, defaultValue:12,
        required:true, disabled:busy || this.changed() })),
      el('label', { class: 'combo-release' }, el('input', { name:'physical', type:'checkbox', defaultChecked:true,
        disabled:busy || this.changed() }), 'Use physical rows when available'),
      el('button', { disabled: busy || this.changed() || !model.layers.length }, 'Format bindings'),
      el('button', { type:'button', disabled:busy || this.changed(),
        onClick: () => this.run(() => this.save({ action:'source-includes' })) }, 'Manage binding includes'))),
      el('textarea', { value: draft, spellcheck: false, wrap: 'off', disabled: busy, 'aria-label': 'Keymap source',
        ref: (field) => { this.sourceField = field; },
        onInput: (event) => this.setState({ draft: event.target.value, sourceCheck: null, notice: '' }) }));
  }

  // Quiet checks leave the controls in place so that polling does not move the page.
  async checkBuildEnvironment(quiet = false) {
    if (this.checkingBackend) return;
    this.checkingBackend = true;
    const backend = this.state.buildBackend;
    if (!quiet) this.setState({ checkingEnvironment: true });
    let next;
    try {
      next = await request(`${buildEnvironmentPath}?backend=${backend}`);
    } catch (error) {
      next = { state: 'error', message: error.message || String(error) };
    }
    this.checkingBackend = false;
    if (backend !== this.state.buildBackend) return this.checkBuildEnvironment();
    if (next.state === 'unsupported') {
      this.setState({ nativeBuilds: false, buildBackend: 'docker' }, () => this.checkBuildEnvironment());
      return;
    }
    const installed = this.state.buildEnvironment?.state === 'installing' && next.state === 'ready';
    this.setState({ buildEnvironment: next, checkingEnvironment: false,
      ...(installed ? { notice: 'Build tools installed. You can build firmware now.' } : {}) });
  }

  prepareBuildEnvironment(backend) {
    return this.run(async () => this.setState({ buildBackend: backend, buildEnvironment:
      await request(`${buildEnvironmentPath}?backend=${backend}`, 'POST', {}) }));
  }

  buildEditor() {
    const { project, targets, manual, jobs, jobId, log, logsOpen, busy, file, workspaceMounted,
      refresh, resetBoard, buildBackend, buildEnvironment, checkingEnvironment, nativeBuilds } = this.state;
    const job = jobs.find((item) => item.id === jobId);
    const active = jobs.some(busyBuild);
    if (!project.hasManifest && !workspaceMounted) {
      return el('section', { class: 'panel build-route', 'aria-labelledby': 'build-needs-project' },
        el('h2', { id: 'build-needs-project' }, 'Open a buildable ZMK project'),
        el('p', { class: 'hint' }, project.origin === 'demo'
          ? 'The Corne demo includes only a practice keymap. Firmware needs a ZMK project with a west.yml file.'
          : 'This keymap needs a ZMK project with a west.yml file before it can build firmware.'),
        file && el('p', { class: 'hint' }, 'To carry over your edits, download the keymap and load it in the matching project.'),
        this.mountedProjectPicker(),
        el('div', { class: 'actions' }, el('button', { class: 'primary', disabled: busy, onClick: () => this.openBuildImport() }, 'Import a ZMK project'),
          file && el('button', { disabled: busy, onClick: () => this.downloadSource() }, 'Download .keymap')));
    }
    const boards = [...new Set([...project.targets, ...manual].map((item) => item.board))];
    const selectedBoards = new Set(project.targets.filter((item) => targets.includes(item.id)).map((item) => item.board));
    const board = resetBoard ?? (selectedBoards.size === 1 ? [...selectedBoards][0] : boards.length === 1 ? boards[0] : '');
    const toggleTarget = (id, checked) => this.setState({ targets: checked
      ? [...targets, id] : targets.filter((item) => item !== id) });
    return el('div', { class: 'build-grid' },
      el('section', { class: 'panel' },
        el('h2', null, 'Build targets'),
        platform.desktop && el('div', { class: 'build-route' },
          nativeBuilds && el('label', null, 'Build environment', el('select', { value: buildBackend, disabled: busy || checkingEnvironment,
            onChange: (event) => this.setState({ buildBackend: event.target.value, buildEnvironment: null },
              () => this.checkBuildEnvironment()) },
          el('option', { value: 'native' }, 'macOS (native)'), el('option', { value: 'docker' }, 'Docker'))),
          buildBackend === 'native' && el('p', { class: 'hint' },
            'Native builds run project build scripts with your Mac user permissions. Build projects you trust.'),
          buildEnvironment?.steps ? progressView('Installing build tools', buildEnvironment.steps, buildEnvironment.startedAt)
            : el('p', { class: 'hint', role: 'status' }, buildEnvironment?.message || 'Checking build environment…'),
          ['tools_missing', 'image_missing'].includes(buildEnvironment?.state) && el('button', {
            type: 'button', disabled: busy || checkingEnvironment,
            onClick: () => this.prepareBuildEnvironment(buildBackend) },
          buildBackend === 'native' ? 'Install build tools' : 'Prepare build environment'),
          buildEnvironment && !['ready', 'installing'].includes(buildEnvironment.state) && el('button', { type: 'button',
            disabled: busy || checkingEnvironment,
            onClick: () => this.checkBuildEnvironment() }, 'Check again')),
        el('p', { class: 'hint' }, file ? `Saved keymap: ${file}` : 'Using the firmware’s default keymap.'),
        Boolean(this.state.model?.requiredFeatures?.length) && el('p', { class: 'hint' },
          `Keymap features require ${this.state.model.requiredFeatures.map(option => `${option}=y`).join(', ')}. Check your board’s .conf and hardware support. The build checks the effective configuration for each target.`),
        Boolean(this.state.model?.requiredFeatures?.length) && el('form', { class: 'actions feature-config', onSubmit: async event => {
          event.preventDefault();
          const config = new FormData(event.currentTarget).get('config');
          if (await confirmAction(`Enable these features in ${config}? Check that the target hardware supports them.`)) {
            this.run(() => this.enableFeatures(config));
          }
        } }, el('label', null, 'Project configuration', el('select', { required: true, name: 'config', disabled: busy },
          el('option', { value: '', selected: true, disabled: true }, 'Choose a .conf file'),
          ...(project.featureConfigs || []).map(name => el('option', { key: name, value: name },
            name === 'default.conf' ? 'default.conf · all targets' : name)))),
        el('button', { disabled: busy || this.changed() }, 'Enable required features')),
        workspaceMounted && el('p', { class: 'hint' }, 'Using the mounted west workspace.'),
        el('div', { class: 'targets' }, ...project.targets.map((target) => el('div', { class: 'target', key: target.id },
          el('input', { type: 'checkbox', checked: targets.includes(target.id),
            id: `target-${target.id}`, disabled: busy,
            onChange: (event) => toggleTarget(target.id, event.target.checked) }),
          el('label', { htmlFor: `target-${target.id}` }, el('strong', null, target.shield || target.board),
            el('small', null, [target.side, target.shield && target.board, target.snippet].filter(Boolean).join(' · '))),
          target.shield === 'settings_reset' && el('button', { type: 'button', disabled: busy,
            'aria-label': `Remove reset target for ${target.board}`,
            onClick: () => this.run(() => this.removeResetTarget(target)) }, 'Remove')))),
        !project.targets.length && el('p', { class: 'hint' }, 'No targets were detected. Enter a board and shield.'),
        ...manual.map((target, index) => el('div', { class: 'target' },
          el('span', null, `${target.board} ${target.shield}`),
          el('button', { onClick: () => this.setState({ manual: manual.filter((_, i) => i !== index) }) }, 'Remove'))),
        !this.changed() && project.targets.length + manual.length > 0 && !(targets.length + manual.length) &&
          el('p', { class: 'hint' }, 'Select at least one target to build.'),
        this.changed() && el('p', { class: 'hint' }, 'Save source changes before building.'),
        el('div', { class: 'actions build-actions' },
        el('button', { class: 'primary build-button',
          disabled: busy || active || this.changed() || targets.length + manual.length === 0 ||
            (platform.desktop && buildEnvironment?.state !== 'ready'),
          onClick: () => this.run(() => this.build()) }, active ? 'Building…' : 'Build firmware'),
        project.hasManifest && !workspaceMounted && el('label', { class: 'refresh' },
          el('input', { type: 'checkbox', checked: refresh, onChange: (event) => this.setState({ refresh: event.target.checked }) }),
          'Refresh west dependencies')),
        el('details', { class: 'behavior-details more-targets', open: !project.targets.length },
          el('summary', null, 'Add a target or settings reset'),
          el('form', { class: 'manual-target', onSubmit: (event) => {
            event.preventDefault();
            const form = event.currentTarget;
            this.run(() => this.addManualTarget(form));
          } }, el('label', null, 'Board', el('input', { name: 'board', required: true, placeholder: 'e.g. nice_nano_v2' })),
          el('label', null, 'Shield', el('input', { name: 'shield', placeholder: 'e.g. corne_left' })),
          el('details', null, el('summary', null, 'Target options'),
            el('label', null, 'Snippet', el('input', { name: 'snippet' })),
            el('label', null, 'CMake arguments', el('input', { name: 'cmake-args', placeholder: '-DNAME=value' })),
            el('label', null, 'Artifact name', el('input', { name: 'artifact-name' }))),
          el('label', { class: 'combo-release' }, el('input', { type: 'checkbox', name: 'persist' }), 'Save to build.yaml'),
          el('button', { disabled: busy }, 'Add target')),
          el('form', { class: 'manual-target', onSubmit: (event) => {
            event.preventDefault();
            this.run(() => this.addResetTarget(board.trim()));
          } }, el('label', null, 'Settings reset board', el('input', { list: 'reset-boards', value: board,
            required: true, disabled: busy, onInput: (event) => this.setState({ resetBoard: event.target.value }) })),
          el('datalist', { id: 'reset-boards' }, ...boards.map((name) => el('option', { key: name, value: name }))),
          el('button', { disabled: busy || !board.trim() }, 'Add reset firmware')),
          el('p', { class: 'hint' }, 'Flashing settings reset erases saved settings and Bluetooth pairings. Flash regular firmware afterward.'),
          project.buildFile && this.exportLink(`${endpoint}/${project.id}/build-config`, project.buildFile))),
      el('section', { class: 'panel results', ref: (node) => { this.resultsView = node; } },
        el('h2', null, 'Firmware'),
        !jobs.length && el('p', { class: 'hint' }, 'Completed builds appear here with a download for each target.'),
        jobs.length > 0 && el('label', null, 'Build', el('select', { value: jobId, 'aria-label': 'Build history',
          onChange: (event) => this.setState({ jobId: event.target.value, log: '', logsOpen: false }) },
          ...jobs.map((item) => el('option', { value: item.id }, `${item.id.slice(0, 8)} · ${item.state}`)))),
        job && el('div', { class: 'job', 'aria-live': 'polite' },
          busyBuild(job) && progressView(job.state === 'queued' ? 'Waiting to start' : 'Building firmware', job.steps, job.startedAt),
          busyBuild(job) && el('p', { class: 'hint' }, 'The first build downloads ZMK and its modules, which can take several minutes.'),
          job.state === 'succeeded' && !job.targets.some(target => target.warnings?.length) &&
            job.targets.some(target => target.side && target.files.length) &&
            el('p', { class: 'hint' }, 'Download the firmware for each half, then flash each file to its matching half.'),
          job.targets.some(target => target.files?.some(name => name.endsWith('.uf2'))) &&
            el('p', { class: 'hint' }, 'Enter bootloader mode using your controller’s instructions. If it appears as a USB drive, copy the matching UF2 to it and wait for the drive to disconnect.'),
          job.message && el('p', { class: 'error' }, job.message),
          ...job.targets.filter(target => !busyBuild(job) || !busyBuild(target)).map((target) => el('div', { class: 'result', key: target.id },
            el('strong', null, [targetSide[target.side], target.shield || target.board].filter(Boolean).join(' · ')),
            el('span', { class: `state ${target.state}` }, target.state),
            target.message && el('small', null, target.message),
            target.warnings?.map(warning => el('small', { key: warning, class: 'hint' }, warning)),
            target.outputWarning && el('small', null, target.outputWarning),
            ...target.files.map((name) => this.exportLink(`/api/builds/${job.id}/download/${encodeURIComponent(name)}`, name)))),
          el('button', { onClick: () => this.setState({ logsOpen: !logsOpen }, () => this.poll(true)) },
            logsOpen ? 'Hide log' : 'Show build log'),
          logsOpen && el('pre', { class: 'log', 'aria-label': 'Build log', 'aria-live': 'off', ref: (node) => { this.logView = node; },
            onScroll: ({ currentTarget: view }) => { this.followLog = view.scrollHeight - view.scrollTop - view.clientHeight < 24; } }, log || (busyBuild(job)
            ? 'Build output will appear here as soon as it is available.' : 'No build output was recorded.')))));
  }

  render() {
    const { projects, project, file, model, busy, notice, error, importOpen, tab, newFile, createName,
      keyCount, catalogOpen } = this.state;
    const undo = project && file && this.undoHistory.get(filePath(project, file))?.at(-1);
    return el('div', { class: 'builder' },
      el('header', { class: 'header' },
        el('div', { class: 'identity' }, el('span', { class: 'mark', 'aria-hidden': 'true' }, 'Z'),
          el('div', null, el('h1', null, 'ZMK Keymap Builder'),
            el('div', { class: 'subtitle' }, 'Split keyboard firmware'))),
        el('div', { class: 'actions' },
          el('button', { 'aria-pressed': catalogOpen, disabled: busy,
            onClick: () => this.setState({ catalogOpen: !catalogOpen }) }, 'Layouts'),
          projects.length > 0 && el('select', { 'aria-label': 'Project', value: project?.id || '', disabled: busy,
            onChange: async (event) => {
              const select = event.currentTarget;
              const next = select.value;
              if (await this.canLeave()) this.run(() => this.openProject(next));
              else select.value = project.id;
            } }, !project && el('option', { value: '', disabled: true }, 'Select project'),
          ...projects.map((item) => el('option', { key: item.id, value: item.id }, projectLabel(item, projects)))),
          project && el('button', { disabled: busy, onClick: async () => {
            if (await this.canLeave()) this.setState({ importOpen: !importOpen, catalogOpen: false,
              draft: this.state.model?.source || '', sourceCheck: null });
          } }, importOpen ? 'Close import' : 'Import project'))),
      el('main', null,
        error && !(tab === 'keys' && this.state.errorScope === 'binding') &&
          !(tab === 'behaviors' && this.state.behaviorTab === 'combos' && this.state.errorScope === 'combo') &&
          el('p', { class: 'error', role: 'alert' }, error),
        catalogOpen ? this.layoutCatalog() : !project && !this.state.ready ? el('p', { class: 'hint', role: 'status' }, 'Opening…')
          : !project || importOpen ? this.importForm() : el('div', null,
          el('section', { class: 'project-bar' },
            el('div', null, el('h2', null, project.name),
              el('p', { class: 'hint' }, [projectOrigin(project), ...project.keyboards].filter(Boolean).join(' · '))),
            el('div', { class: 'actions' },
              project.keymaps.length > 0 && el('select', { value: file, 'aria-label': 'Keymap file', disabled: busy,
                onChange: async (event) => {
                  const select = event.currentTarget;
                  const next = select.value;
                  if (await this.canLeave()) this.run(() => this.openFile(next));
                  else select.value = file;
                } }, ...project.keymaps.map((name) => el('option', { value: name }, name))),
              file && el('button', { disabled: busy, onClick: async () => {
                if (await this.canLeave()) this.run(() => this.openFile(file));
              } }, 'Reload keymap'),
              el('button', { disabled: busy, onClick: async () => {
                if (await this.canLeave()) this.setState({ newFile: !newFile,
                  createName: `${project.keyboards[0] || 'keyboard'}.keymap` });
              } }, newFile ? 'Close' : 'New keymap'))),
          newFile && el('form', { class: 'panel new-file', onSubmit: (event) => {
            event.preventDefault();
            this.run(() => this.createKeymap());
          } }, el('label', null, 'Filename', el('input', { required: true, value: createName,
            onInput: (event) => this.setState({ createName: event.target.value }) })),
          el('label', null, 'Key positions', el('input', { type: 'number', required: true, min: 1, max: 256, value: keyCount,
            onInput: (event) => this.setState({ keyCount: event.target.value }) })),
          el('button', { class: 'primary', disabled: busy }, 'Create keymap')),
          el('nav', { class: 'tab-bar', 'aria-label': 'Workspace' },
            ...[['keys', 'Keymap'], ['behaviors', 'Custom behaviors'], ['properties', 'Properties'], ['source', 'Source'], ['build', 'Build']].map(([id, name]) =>
              el('button', { 'aria-pressed': tab === id, disabled: busy, onClick: () => this.setState({ tab: id }) }, name)),
            el('span', { role: 'status' }, [this.changed() && 'Unsaved source changes', notice].filter(Boolean).join(' · ')),
            model && (tab === 'keys' || tab === 'source') && el('button', { class: 'undo', disabled: busy || undo?.revision !== model.revision,
              'aria-keyshortcuts': tab === 'keys' ? 'Meta+Z Control+Z' : undefined,
              onClick: () => this.run(() => this.undoSource()) }, 'Undo')),
          tab === 'keys' ? this.keyEditor() : tab === 'behaviors' ? this.customBehaviorWorkspace()
            : tab === 'properties' ? this.propertiesEditor() : tab === 'source' ? this.sourceEditor() : this.buildEditor(),
          this.comboEditor(tab === 'behaviors' && this.state.behaviorTab === 'combos'))));
  }
}

render(el(App), document.getElementById('app'));
