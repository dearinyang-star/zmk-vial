// screens/*.html 템플릿을 Preact 컴포넌트로 바꿔 현재 주소의 화면을 그리는 앱 진입점
import { Component, h, render } from '/vendor/preact.module.js';

const FULL = ['Main', 'Layout', 'Macros', 'Lighting', 'TapDance', 'Combos', 'KeyOverrides',
  'AltRepeatKey', 'QmkSettings', 'MatrixTester', 'NoDevice'];
const DIALOGS = ['Unlock', 'MacroText', 'AboutKeyboard', 'AboutVial', 'Messages'];

const components = {};
const headTags = new Set();

const lookup = (path, scope) => {
  if (path === 'true') return true;
  if (path === 'false') return false;
  return path.split('.').reduce((o, k) => o?.[k], scope);
};

// "{{ a.b }}" 하나면 원래 값을, 문장 속에 섞여 있으면 문자열을 돌려준다
const evaluate = (text, scope) => {
  const whole = text.match(/^{{ ([^}]+) }}$/);
  if (whole) return lookup(whole[1], scope);
  return text.replace(/{{ ([^}]+) }}/g, (_, path) => lookup(path, scope) ?? '');
};

const camel = (s) => s.replace(/-(\w)/g, (_, c) => c.toUpperCase());

const toHref = (v) => {
  const m = /^(\w+)\.dc\.html$/.exec(v);
  return m ? `/${m[1]}` : v;
};

function eventName(attr, el) {
  if (attr === 'ondoubleclick') return 'ondblclick';
  // 템플릿의 onChange 는 React 방식이라 글자·숫자·슬라이더 입력은 input 이벤트로 받는다
  const typed = el.localName === 'textarea' ||
    (el.localName === 'input' && el.getAttribute('type') !== 'checkbox');
  return attr === 'onchange' && typed ? 'oninput' : attr;
}

const children = (el, scope) => [...el.childNodes].map((n) => toVNode(n, scope));

function toVNode(node, scope) {
  if (node.nodeType === Node.TEXT_NODE) return evaluate(node.data, scope);
  if (node.nodeType !== Node.ELEMENT_NODE) return null;

  const tag = node.localName;
  if (tag === 'sc-if') {
    return evaluate(node.getAttribute('value'), scope) ? children(node, scope) : null;
  }
  if (tag === 'sc-for') {
    const as = node.getAttribute('as');
    return (evaluate(node.getAttribute('list'), scope) ?? [])
      .map((item) => children(node, { ...scope, [as]: item }));
  }

  const props = {};
  if (tag === 'dc-import') {
    for (const { name, value } of node.attributes) {
      if (name !== 'name' && name !== 'hint-size') props[camel(name)] = evaluate(value, scope);
    }
    return h(components[node.getAttribute('name')], props);
  }
  for (const { name, value } of node.attributes) {
    const v = evaluate(value, scope);
    if (name.startsWith('on')) props[eventName(name, node)] = v;
    else if (name === 'href') props.href = toHref(v);
    else if (name === 'spellcheck') props.spellcheck = v !== 'false';
    else props[name] = v;
  }
  return h(tag, props, ...children(node, scope));
}

async function load(name) {
  if (components[name]) return;
  const res = await fetch(`/screens/${name}.html`);
  if (!res.ok) throw new Error(`${name} 화면을 불러오지 못했습니다 (${res.status})`);
  const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
  const template = doc.querySelector('x-dc');
  const helmet = template.querySelector('helmet');
  for (const el of helmet.children) {
    if (headTags.has(el.outerHTML)) continue;
    headTags.add(el.outerHTML);
    document.head.append(el.cloneNode(true));
  }
  helmet.remove();

  class DCLogic extends Component {
    render() { return children(template, this.renderVals()); }
  }
  const source = doc.querySelector('[data-dc-script]').textContent;
  components[name] = new Function('DCLogic', `${source}\nreturn Component;`)(DCLogic);
  components[name].title = doc.title;
  await Promise.all([...template.querySelectorAll('dc-import')].map((el) => load(el.getAttribute('name'))));
}

const root = document.getElementById('app');
const name = location.pathname.slice(1) || 'Main';
const message = (text) => h('p', { style: 'margin:0;padding:48px 24px;color:#fff;font:16px system-ui;text-align:center' },
  text, ' ', h('a', { href: '/Main', style: 'color:#f7a948' }, 'Back to Keymap'));

if (![...FULL, ...DIALOGS].includes(name)) {
  render(message('Page not found.'), root);
} else {
  try {
    await load(name);
    document.title = `${components[name].title} - Vial`;
    const screen = h(components[name]);
    render(FULL.includes(name) ? screen
      : h('div', { style: 'min-height:100vh;box-sizing:border-box;padding:48px 16px 24px;display:flex;flex-direction:column;align-items:center' },
        screen, message('')), root);
  } catch (e) {
    console.error(e);
    render(message('This screen could not be loaded.'), root);
  }
}
