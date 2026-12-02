import { useEffect, useState } from "react";
import { api } from "../api";
import type { FailureFingerprintDetail } from "../types";
import { FingerprintStatusBadge } from "./StatusBadge";
import { TaskRow } from "./TaskRow";

interface Props {
  fingerprintId: string;
  onBack: () => void;
  onChanged: () => void;
}

export function FingerprintDetail({ fingerprintId, onBack, onChanged }: Props) {
  const [fingerprint, setFingerprint] = useState<FailureFingerprintDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [replaying, setReplaying] = useState(false);
  const [rate, setRate] = useState(5);

  const load = async () => {
    try {
      setFingerprint(await api.getFingerprint(fingerprintId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load.");
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fingerprintId]);

  if (!fingerprint) {
    return (
      <div>
        <BackButton onBack={onBack} />
        <p className="mt-4 text-sm text-foreground-muted">Loading…</p>
      </div>
    );
  }

  const handleReplayAll = async () => {
    setError(null);
    setReplaying(true);
    try {
      await api.replayFingerprint(fingerprint.id, rate);
      await load();
      onChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Replay failed.");
    } finally {
      setReplaying(false);
    }
  };

  const handleReplayOne = async (taskId: number) => {
    await api.replayTask(taskId);
    await load();
    onChanged();
  };

  const setStatus = async (action: "resolveFingerprint" | "ignoreFingerprint" | "reopenFingerprint") => {
    await api[action](fingerprint.id);
    await load();
    onChanged();
  };

  return (
    <div>
      <BackButton onBack={onBack} />

      <div className="mt-4 rounded-lg border border-border bg-surface p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0 break-all">
            <p className="font-mono text-xs text-foreground-muted">{fingerprint.task_name}</p>
            <h2 className="text-lg font-semibold">{fingerprint.exception_type}</h2>
          </div>
          <FingerprintStatusBadge status={fingerprint.status} />
        </div>

        <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-foreground-muted">
          <div>
            <dt className="inline">Occurrences: </dt>
            <dd className="inline font-medium text-foreground">{fingerprint.occurrence_count}</dd>
          </div>
          <div>
            <dt className="inline">Pending replay: </dt>
            <dd className="inline font-medium text-foreground">{fingerprint.pending_count}</dd>
          </div>
          <div>
            <dt className="inline">First seen: </dt>
            <dd className="inline font-medium text-foreground">{new Date(fingerprint.first_seen).toLocaleString()}</dd>
          </div>
        </dl>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <input
            type="number"
            min={1}
            value={rate}
            onChange={(e) => setRate(Number(e.target.value))}
            className="w-16 rounded-md border border-border bg-background px-2 py-1.5 text-sm"
            aria-label="Replay rate per second"
          />
          <span className="text-xs text-foreground-muted">/sec</span>
          <button
            onClick={handleReplayAll}
            disabled={replaying || fingerprint.pending_count === 0}
            className="cursor-pointer rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-foreground disabled:cursor-not-allowed disabled:opacity-50"
          >
            {replaying ? "Replaying…" : `Replay ${fingerprint.pending_count} pending`}
          </button>

          <div className="ml-auto flex flex-wrap gap-2 max-sm:ml-0">
            {fingerprint.status !== "resolved" && (
              <button
                onClick={() => setStatus("resolveFingerprint")}
                className="cursor-pointer rounded-md border border-border px-3 py-1.5 text-sm hover:bg-surface-muted"
              >
                Mark resolved
              </button>
            )}
            {fingerprint.status !== "ignored" && (
              <button
                onClick={() => setStatus("ignoreFingerprint")}
                className="cursor-pointer rounded-md border border-border px-3 py-1.5 text-sm hover:bg-surface-muted"
              >
                Ignore
              </button>
            )}
            {fingerprint.status !== "open" && (
              <button
                onClick={() => setStatus("reopenFingerprint")}
                className="cursor-pointer rounded-md border border-border px-3 py-1.5 text-sm hover:bg-surface-muted"
              >
                Reopen
              </button>
            )}
          </div>
        </div>

        {error && <p className="mt-3 text-sm text-status-open">{error}</p>}
      </div>

      <h3 className="mt-6 mb-2 text-sm font-medium text-foreground-muted">
        {fingerprint.tasks.length} failed task instance{fingerprint.tasks.length === 1 ? "" : "s"}
      </h3>
      <div className="rounded-lg border border-border">
        {fingerprint.tasks.map((task) => (
          <TaskRow key={task.id} task={task} onReplay={handleReplayOne} />
        ))}
      </div>
    </div>
  );
}

function BackButton({ onBack }: { onBack: () => void }) {
  return (
    <button onClick={onBack} className="cursor-pointer text-sm text-foreground-muted hover:text-foreground">
      ← Back to all fingerprints
    </button>
  );
}
