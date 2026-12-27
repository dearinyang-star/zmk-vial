if (globalThis.__TAURI__ || location.pathname === '/') {
  const styles = document.createElement('link');
  styles.rel = 'stylesheet';
  styles.href = '/builder.css';
  document.head.append(styles);
  await import('/builder.js');
} else {
  await import('/app.js');
}
