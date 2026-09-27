import type { FailureFingerprint, FingerprintStatus } from "../types";
import { FingerprintStatusBadge } from "./StatusBadge";

const TABS: Array<{ value: FingerprintStatus | "all"; label: string }> = [
  { value: "open", label: "Open" },
  { value: "resolved", label: "Resolved" },
  { value: "ignored", label: "Ignored" },
  { value: "all", label: "All" },
];

function relativeTime(iso: string): string {
  const seconds = Math.round((Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}

interface Props {
  fingerprints: FailureFingerprint[];
  activeTab: FingerprintStatus | "all";
  onTabChange: (tab: FingerprintStatus | "all") => void;
  onSelect: (id: string) => void;
  loading: boolean;
}

export function FingerprintList({ fingerprints, activeTab, onTabChange, onSelect, loading }: Props) {
  return (
    <div>
      <div className="mb-4 flex gap-1 border-b border-border">
        {TABS.map((tab) => (
          <button
            key={tab.value}
            onClick={() => onTabChange(tab.value)}
            className={`cursor-pointer border-b-2 px-3 py-2 text-sm font-medium transition-colors ${
              activeTab === tab.value
                ? "border-accent text-foreground"
                : "border-transparent text-foreground-muted hover:text-foreground"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <p className="py-8 text-center text-sm text-foreground-muted">Loading…</p>
      ) : fingerprints.length === 0 ? (
        <p className="py-8 text-center text-sm text-foreground-muted">No failures in this view.</p>
      ) : (
        <div className="overflow-hidden rounded-lg border border-border">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-border bg-surface text-xs uppercase tracking-wide text-foreground-muted">
                <th className="px-4 py-2 font-medium">Task</th>
                <th className="px-4 py-2 font-medium">Exception</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium text-right">Occurrences</th>
                <th className="px-4 py-2 font-medium text-right">Pending</th>
                <th className="px-4 py-2 font-medium text-right">Last seen</th>
              </tr>
            </thead>
            <tbody>
              {fingerprints.map((fp) => (
                <tr
                  key={fp.id}
                  onClick={() => onSelect(fp.id)}
                  className="cursor-pointer border-b border-border last:border-b-0 hover:bg-surface"
                >
                  <td className="px-4 py-3 font-mono text-xs text-foreground-muted">{fp.task_name}</td>
                  <td className="px-4 py-3 font-medium">{fp.exception_type}</td>
                  <td className="px-4 py-3">
                    <FingerprintStatusBadge status={fp.status} />
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums">{fp.occurrence_count}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-status-open">
                    {fp.pending_count > 0 ? fp.pending_count : "—"}
                  </td>
                  <td className="px-4 py-3 text-right text-xs text-foreground-muted">{relativeTime(fp.last_seen)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
