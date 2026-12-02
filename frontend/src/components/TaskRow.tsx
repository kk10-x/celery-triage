import { useState } from "react";
import type { FailedTask } from "../types";
import { ReplayStatusBadge } from "./StatusBadge";

interface Props {
  task: FailedTask;
  onReplay: (id: number) => Promise<void>;
}

export function TaskRow({ task, onReplay }: Props) {
  const [expanded, setExpanded] = useState(false);
  const [replaying, setReplaying] = useState(false);

  const handleReplay = async () => {
    setReplaying(true);
    try {
      await onReplay(task.id);
    } finally {
      setReplaying(false);
    }
  };

  return (
    <div className="border-b border-border last:border-b-0">
      <div className="flex items-center gap-3 px-4 py-2.5 max-sm:flex-wrap max-sm:gap-y-1.5">
        <button
          onClick={() => setExpanded((v) => !v)}
          className="cursor-pointer text-xs text-foreground-muted hover:text-foreground"
          aria-label={expanded ? "Collapse traceback" : "Expand traceback"}
        >
          {expanded ? "▾" : "▸"}
        </button>
        <span className="min-w-0 flex-1 truncate text-sm max-sm:basis-3/4 max-sm:whitespace-normal max-sm:break-all">{task.exception_message || task.exception_type}</span>
        <span className="text-xs text-foreground-muted">{new Date(task.created_at).toLocaleString()}</span>
        <ReplayStatusBadge status={task.replay_status} />
        {task.replay_status === "pending" && (
          <button
            onClick={handleReplay}
            disabled={replaying}
            className="cursor-pointer rounded-md border border-border px-2 py-1 text-xs font-medium hover:bg-surface disabled:cursor-not-allowed disabled:opacity-50"
          >
            {replaying ? "Replaying…" : "Replay"}
          </button>
        )}
      </div>
      {expanded && (
        <pre className="overflow-x-auto bg-surface px-4 py-3 font-mono text-xs text-foreground-muted">
          {task.traceback || "No traceback captured."}
        </pre>
      )}
    </div>
  );
}
