type Backend = {
  call?: (route: string, ...args: unknown[]) => Promise<unknown>;
  callable?: (route: string) => (...args: unknown[]) => Promise<unknown>;
};
type Host = { DeckyBackend?: Backend; DeckyPluginLoader?: { hasPlugin(name: string): boolean; plugins?: {name: string; content?: import("react").ReactNode}[] } };

function hosts(): Host[] {
  const local = window as Host;
  try {
    const parent = window.opener as Host | null;
    if (parent?.DeckyBackend || parent?.DeckyPluginLoader) return [local, parent];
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

export function hubLoaded(): boolean {
  return hosts().some(host => host.DeckyPluginLoader?.hasPlugin?.("DeckyHub") === true);
}

export const hubCall = <T,>(method: "get_deckyhub_info" | "get_apps" | "add_custom_repo", ...args: string[]) =>
  loaderCall<T>("loader/call_plugin_method", "DeckyHub", method, ...args);

export function transferable(items: string[], existing: string[]) {
  const seen = new Set(existing.map(repo => repo.toLowerCase()));
  return items.filter(repo => {
    const key = repo.toLowerCase();
    if (!/^[\w.-]+\/[\w.-]+$/.test(repo) || seen.has(key) ||
        key === "mazillka/deckyhub-plugin" || key === "steamdeckchecker/github-decky-plugins-updater") return false;
    seen.add(key);
    return true;
  });
}

// Decky 4 exposes the registered React element on its runtime plugin list.
// Only mount on demand. The six routes still work if the list becomes private.
export function hubPanel() {
  for (const host of hosts()) {
    const list = host.DeckyPluginLoader?.plugins;
    if (Array.isArray(list)) return list.find(item => item.name === "DeckyHub")?.content;
  }
  return null;
}
