type Backend = {
  call?: (route: string, ...args: unknown[]) => Promise<unknown>;
  callable?: (route: string) => (...args: unknown[]) => Promise<unknown>;
};
type Host = { DeckyBackend?: Backend };

function hosts(): Host[] {
  const local = window as Host;
  try {
    const parent = window.opener as Host | null;
    if (parent?.DeckyBackend) return [local, parent];
  } catch { /* Unrelated origin */ }
  return [local];
}

export async function loaderCall<T>(route: string, ...args: unknown[]): Promise<T> {
  for (const host of hosts()) {
    const backend = host.DeckyBackend;
    if (backend?.call) return await backend.call(route, ...args) as T;
    if (backend?.callable) return await backend.callable(route)(...args) as T;
  }
  throw new Error("Decky Loader API unavailable");
}
