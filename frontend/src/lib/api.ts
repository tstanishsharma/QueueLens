import type { Connection, Dataset } from "./types";
import { mockDataset } from "@/data/mock-data";
import { isLiveDataset } from "./schema";
export interface DashboardRepository {
  load(connection: Connection, signal: AbortSignal): Promise<Dataset>;
}
export class DashboardError extends Error {
  constructor(
    message: string,
    public status?: number,
  ) {
    super(message);
    this.name = "DashboardError";
  }
}
export const dashboardRepository: DashboardRepository = {
  async load(connection, signal) {
    if (connection.mode === "demo") return structuredClone(mockDataset);
    const query = new URLSearchParams();
    if (connection.protocolId.trim())
      query.set("protocol_id", connection.protocolId.trim());
    const response = await fetch("/v1/dashboard?" + query, {
      headers: connection.token
        ? { Authorization: "Bearer " + connection.token }
        : {},
      signal,
    });
    if (!response.ok) {
      let detail = "Monitoring data could not be loaded.";
      try {
        const body = await response.json();
        detail = body.detail || detail;
      } catch {
        /* An intermediary may return HTML. */
      }
      throw new DashboardError(
        response.status === 401
          ? "Your API token was not accepted. Update the connection and try again."
          : response.status === 404
            ? "That protocol could not be found. Check its ID in Operational tools."
            : detail,
        response.status,
      );
    }
    let data: unknown;
    try {
      data = await response.json();
    } catch {
      throw new DashboardError(
        "The API returned an unsupported dashboard response.",
      );
    }
    if (!isLiveDataset(data))
      throw new DashboardError(
        "The API returned an unsupported dashboard response.",
      );
    return data as Dataset;
  },
};
export async function verifyReplay(sequence: number, token: string) {
  const response = await fetch(`/v1/research/decisions/${sequence}/replay`, {
    headers: token ? { Authorization: "Bearer " + token } : {},
  });
  const body = await response.json();
  if (!response.ok)
    throw new Error(body.detail || "Replay verification failed.");
  return body.reproduced === true;
}
