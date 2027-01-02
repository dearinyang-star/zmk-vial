export function createTransport({ invoke, fetcher = globalThis.fetch } = {}) {
  // Tauri rejects failed commands with a plain string.
  const run = async (command, params) => {
    try {
      return await invoke(command, params);
    } catch (error) {
      throw error instanceof Error ? error : new Error(String(error));
    }
  };
  return {
    desktop: Boolean(invoke),
    run,
    async request(path, method = 'GET', body) {
      let status, result;
      if (invoke) {
        ({ status, body: result } = await run('desktop_request', { method, path, body }));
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
