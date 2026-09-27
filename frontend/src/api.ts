import type { FailedTask, FailureFingerprintDetail, FingerprintStatus, Paginated, FailureFingerprint } from "./types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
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
