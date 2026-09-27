import type { FingerprintStatus, ReplayStatus } from "../types";

const FINGERPRINT_STYLES: Record<FingerprintStatus, string> = {
  open: "bg-status-open-bg text-status-open",
  resolved: "bg-status-resolved-bg text-status-resolved",
  ignored: "bg-status-ignored-bg text-status-ignored",
};

const REPLAY_STYLES: Record<ReplayStatus, string> = {
  pending: "bg-status-open-bg text-status-open",
  queued: "bg-surface-muted text-foreground-muted",
  replayed: "bg-status-resolved-bg text-status-resolved",
};

export function FingerprintStatusBadge({ status }: { status: FingerprintStatus }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${FINGERPRINT_STYLES[status]}`}>
      {status}
    </span>
  );
}

export function ReplayStatusBadge({ status }: { status: ReplayStatus }) {
  const label = status === "queued" ? "queued for replay" : status;
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize ${REPLAY_STYLES[status]}`}>
      {label}
    </span>
  );
}
