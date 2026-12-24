import { useEffect, useState, useCallback } from "react";
import type { Connection, Dataset, LoadState } from "@/lib/types";
import { dashboardRepository } from "@/lib/api";
export function useDashboard(connection: Connection) {
  const [data, setData] = useState<Dataset | null>(null),
    [state, setState] = useState<LoadState>("loading"),
    [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setState("loading");
    setError("");
    dashboardRepository
      .load(connection, controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) {
          setData(value);
          setState("ready");
        }
      })
      .catch((e) => {
        if (!controller.signal.aborted) {
          setError(
            e instanceof Error
              ? e.message
              : "An unexpected connection error occurred.",
          );
          setState("error");
        }
      });
    return () => controller.abort();
  }, [connection.mode, connection.protocolId, connection.token, revision]);
  return {
    data,
    state,
    error,
    refresh: useCallback(() => setRevision((n) => n + 1), []),
  };
}
