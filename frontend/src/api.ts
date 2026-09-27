import type { FailedTask, FailureFingerprintDetail, FingerprintStatus, Paginated, FailureFingerprint } from "./types";

// URLs are resolved relative to the app's mount point (document.baseURI), so
// the same bundle works at "/" in local dev and under "/celery-triage/"
// behind bella-ingress, which strips the prefix. Never use root-absolute
// "/api/..." paths — those would ignore the mount prefix.
function mountUrl(path: string): URL {
  return new URL(path, document.baseURI);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(mountUrl(`api${path}`), {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

export const api = {
  listFingerprints: (status?: FingerprintStatus | "all") =>
    request<Paginated<FailureFingerprint>>(`/fingerprints/${status && status !== "all" ? `?status=${status}` : ""}`),

  getFingerprint: (id: string) => request<FailureFingerprintDetail>(`/fingerprints/${id}/`),

  replayFingerprint: (id: string, ratePerSec?: number) =>
    request<{ queued: number; replay_job_id: string }>(`/fingerprints/${id}/replay/`, {
      method: "POST",
      body: JSON.stringify(ratePerSec ? { rate_per_sec: ratePerSec } : {}),
    }),

  resolveFingerprint: (id: string) =>
    request<FailureFingerprint>(`/fingerprints/${id}/resolve/`, { method: "POST" }),

  ignoreFingerprint: (id: string) =>
    request<FailureFingerprint>(`/fingerprints/${id}/ignore/`, { method: "POST" }),

  reopenFingerprint: (id: string) =>
    request<FailureFingerprint>(`/fingerprints/${id}/reopen/`, { method: "POST" }),

  replayTask: (id: number) => request<FailedTask>(`/tasks/${id}/replay/`, { method: "POST" }),
};
