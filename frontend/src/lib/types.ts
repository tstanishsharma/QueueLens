export type CohortStatus =
  | "within_limit"
  | "alert"
  | "insufficient_evidence"
  | "assumption_conflict"
  | "suspended_revision"
  | "no_certificate";
export interface Cohort {
  id: string;
  name: string;
  model: string;
  protocolId: string;
  admittedAt: string;
  asOf: string | null;
  population: number;
  requested: number;
  reviewed: number;
  pending: number;
  status: CohortStatus;
  lower: number;
  upper: number;
  estimate: number | null;
  threshold: number;
  assumption: string;
  reason: string;
  gamma: number | null;
  sequence: number | null;
  policy: string;
}
export interface Activity {
  id: string;
  kind: "decision" | "feedback" | "review" | "protocol";
  title: string;
  description: string;
  at: string;
  cohortId?: string | null;
  attention?: boolean;
}
export interface Dataset {
  source: "demo" | "live";
  anchor: string;
  updatedAt: string;
  cohorts: Cohort[];
  activity: Activity[];
  protocolId: string | null;
  familyBudget: number;
  familySpent: number;
  scope?: string;
}
export interface DateRange {
  start: string;
  end: string;
  label: string;
}
export interface Connection {
  mode: "demo" | "live";
  protocolId: string;
  token: string;
}
export type Page = "overview" | "cohorts" | "queue" | "activity";
export type LoadState = "loading" | "error" | "ready";
export interface Metric {
  label: string;
  value: string;
  change: number | null;
  changeLabel: string;
  good: boolean;
  points: number[];
  tone: "primary" | "warning" | "success";
  note: string;
}
