export type FingerprintStatus = "open" | "resolved" | "ignored";
export type ReplayStatus = "pending" | "queued" | "replayed";

export interface FailureFingerprint {
  id: string;
  task_name: string;
  exception_type: string;
  sample_traceback: string;
  status: FingerprintStatus;
  occurrence_count: number;
  pending_count: number;
  first_seen: string;
  last_seen: string;
}

export interface FailedTask {
  id: number;
  celery_task_id: string;
  task_name: string;
  args: unknown[];
  kwargs: Record<string, unknown>;
  exception_type: string;
  exception_message: string;
  traceback: string;
  created_at: string;
  replay_status: ReplayStatus;
  replayed_at: string | null;
  replay_task_id: string;
}

export interface FailureFingerprintDetail extends FailureFingerprint {
  tasks: FailedTask[];
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
