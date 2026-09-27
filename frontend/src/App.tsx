import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { FingerprintDetail } from "./components/FingerprintDetail";
import { FingerprintList } from "./components/FingerprintList";
import type { FailureFingerprint, FingerprintStatus } from "./types";

const POLL_INTERVAL_MS = 5000;

export default function App() {
  const [activeTab, setActiveTab] = useState<FingerprintStatus | "all">("open");
  const [fingerprints, setFingerprints] = useState<FailureFingerprint[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const load = useCallback(async () => {
    const data = await api.listFingerprints(activeTab);
    setFingerprints(data.results);
    setLoading(false);
  }, [activeTab]);

  useEffect(() => {
    setLoading(true);
    load();
    const interval = setInterval(load, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [load]);

  return (
    <div className="mx-auto max-w-5xl px-6 py-8">
      <header className="mb-6 flex items-baseline justify-between">
        <div>
          <h1 className="text-xl font-semibold">Celery Triage</h1>
          <p className="text-sm text-foreground-muted">
            Failed tasks grouped by root cause, not by timestamp.
          </p>
        </div>
      </header>

      {selectedId ? (
        <FingerprintDetail fingerprintId={selectedId} onBack={() => setSelectedId(null)} onChanged={load} />
      ) : (
        <FingerprintList
          fingerprints={fingerprints}
          activeTab={activeTab}
          onTabChange={setActiveTab}
          onSelect={setSelectedId}
          loading={loading}
        />
      )}
    </div>
  );
}
