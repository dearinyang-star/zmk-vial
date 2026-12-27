// WKWebView hosts may omit the JavaScript alert/prompt delegate.
function desktopDialog(message, prompt) {
  return new Promise((resolve) => {
    const dialog = document.createElement('dialog');
    dialog.className = 'editor-dialog';
    const form = document.createElement('form');
    form.method = 'dialog';
    const title = document.createElement('p');
    title.id = 'editor-dialog-message';
    title.textContent = message;
    dialog.setAttribute('aria-labelledby', title.id);
    form.append(title);
    let input;
    if (prompt) {
      input = document.createElement('input');
      input.type = 'text';
      input.required = true;
      input.maxLength = 80;
      input.autofocus = true;
      input.setAttribute('aria-labelledby', title.id);
      form.append(input);
    }
    const actions = document.createElement('div');
    actions.className = 'actions';
    const cancel = document.createElement('button');
    cancel.type = 'button';
    cancel.textContent = 'Cancel';
    if (!prompt) cancel.autofocus = true;
    cancel.addEventListener('click', () => dialog.close());
    const confirm = document.createElement('button');
    confirm.type = 'submit';
    confirm.value = 'accept';
    confirm.textContent = prompt ? 'Add layer' : 'Continue';
    confirm.className = 'primary';
    actions.append(cancel, confirm);
    form.append(actions);
    dialog.append(form);
    dialog.addEventListener('close', () => {
      const accepted = dialog.returnValue === 'accept';
      const value = prompt ? (accepted ? input.value : null) : accepted;
      dialog.remove();
      resolve(value);
    }, { once: true });
    document.body.append(dialog);
    dialog.showModal();
  });
}

export async function confirmAction(message) {
  return globalThis.__TAURI__ ? desktopDialog(message, false) : window.confirm(message);
}

export async function askLayerName() {
  return globalThis.__TAURI__ ? desktopDialog('New layer name', true) : window.prompt('New layer name');
}
