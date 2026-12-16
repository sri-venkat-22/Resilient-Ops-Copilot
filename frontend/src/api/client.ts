import { QueryClient, useQuery } from "@tanstack/react-query";
import { create } from "zustand";
export const cache = new QueryClient({
  defaultOptions: {
    queries: { retry: false, staleTime: 5000 },
    mutations: { retry: false },
  },
});
export type User = {
  username: string;
  role: "operator" | "auditor";
  csrf: string;
};
export const useUI = create(() => ({
  user: null as User | null,
  dark: localStorage.theme === "dark",
  mini: false,
  menu: false,
  launch: "",
}));
export function reset() {
  cache.clear();
  useUI.setState({ user: null, launch: "", menu: false });
}
export async function api<T = unknown>(
  path: string,
  body?: unknown,
  key?: string,
  method = body ? "POST" : "GET",
): Promise<T> {
  const session = useUI.getState().user;
  const res = await fetch("/api/v1" + path, {
    method,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": session?.csrf || "",
      ...(key ? { "Idempotency-Key": key } : {}),
    },
    body: JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  const value = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && useUI.getState().user === session) reset();
    const detail = value?.detail;
    throw Error(
      typeof detail === "string"
        ? detail
        : detail?.[0]?.msg ||
            "Service unavailable. Check the server connection.",
    );
  }
  return value;
}
export function useData<T>(
  path: string,
  interval = false as number | false,
  enabled = true,
) {
  const capture = path.endsWith("/llm-exchanges");
  return useQuery<T>({
    queryKey: [path],
    queryFn: () => api<T>(path),
    enabled,
    refetchInterval: interval,
    ...(capture && { gcTime: 0, staleTime: 0 }),
  });
}
export const launch = (id = "SC-01") => useUI.setState({ launch: id });
export type Models = {
  online: boolean;
  installed: string[];
  available: string[];
  memory: boolean;
  worker: boolean;
  heartbeat_seconds: number | null;
  database: boolean;
  phoenix: string;
  retention_days: number;
};
export const useModels = () => useData<Models>("/models", 15000);
export const operator = () => useUI.getState().user?.role === "operator";
