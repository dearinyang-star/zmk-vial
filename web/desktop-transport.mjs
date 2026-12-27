export function createTransport({ invoke, fetcher = globalThis.fetch } = {}) {
  return {
    desktop: Boolean(invoke),
    run: (command, params) => invoke(command, params),
    async request(path, method = 'GET', body) {
      let status, result;
      if (invoke) {
        ({ status, body: result } = await invoke('desktop_request', { method, path, body }));
      } else {
        const response = await fetcher(path, {
          method,
          ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
        });
        status = response.status;
        result = await response.json();
      }
      if (status < 200 || status >= 300) {
        throw Object.assign(new Error(result.error || `Request failed (${status})`),
          { diagnostics: result.diagnostics, warnings: result.warnings });
      }
      return result;
    },
  };
}
