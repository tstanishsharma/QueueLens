/** Deliberately illustrative records. No backend decision or research claim is fabricated. */
import type { Activity, Cohort, CohortStatus, Dataset } from "@/lib/types";
import { addDays } from "@/lib/utils";
export const DEMO_ANCHOR = "2026-12-24";
const names = [
  "Card payments",
  "Account verification",
  "Risk screening",
  "Merchant onboarding",
];
const models = [
  "Fraud detector v3.2",
  "Identity classifier v2.1",
  "Transaction risk v1.8",
];
const statusList: CohortStatus[] = [
  "within_limit",
  "within_limit",
  "insufficient_evidence",
  "within_limit",
  "alert",
  "within_limit",
  "within_limit",
  "assumption_conflict",
  "within_limit",
  "suspended_revision",
  "within_limit",
  "insufficient_evidence",
];
export const mockCohorts: Cohort[] = Array.from({ length: 360 }, (_, index) => {
  const date = addDays(DEMO_ANCHOR, -Math.floor(index / 2));
  const status = statusList[index % statusList.length];
  const requested = 220 + ((index * 37) % 220);
  const pending =
    status === "within_limit"
      ? 8 + ((index * 7) % 35)
      : status === "alert"
        ? 18 + ((index * 9) % 50)
        : 50 + ((index * 11) % 110);
  const ranges: Record<CohortStatus, [number, number, number | null]> = {
    within_limit: [0.025, 0.255, 0.079],
    alert: [0.36, 0.78, 0.582],
    insufficient_evidence: [0.1, 0.46, null],
    assumption_conflict: [0, 1, null],
    suspended_revision: [0, 1, null],
    no_certificate: [0, 1, null],
  };
  const [lower, upper, estimate] = ranges[status];
  return {
    id: `cohort-${index + 1}`,
    name: `${names[index % names.length]} · ${String(648 - index).padStart(3, "0")}`,
    model: models[index % models.length],
    protocolId: "illustrative-protocol",
    admittedAt: `${date}T${index % 2 ? "09" : "14"}:24:00Z`,
    asOf: `${date}T${index % 2 ? "11" : "16"}:24:00Z`,
    population: 800 + ((index * 83) % 800),
    requested,
    pending,
    reviewed: requested - pending,
    status,
    lower,
    upper,
    estimate,
    threshold: 0.3,
    assumption:
      "Illustrative record. Real certificates require honest sampling, accurate labels and their recorded completion assumptions.",
    reason:
      status === "alert"
        ? "The lower error bound exceeds the 30% cohort threshold."
        : status === "within_limit"
          ? "The upper error bound is below the 30% cohort threshold."
          : status === "assumption_conflict"
            ? "The declared completion assumptions conflict with observed feedback."
            : status === "suspended_revision"
              ? "A corrected label changed the fixed-loss target."
              : "The interval crosses the threshold; more evidence is needed.",
    gamma: 4,
    sequence: null,
    policy: "Decision-based stratified sampling",
  };
});
export const mockActivity: Activity[] = [
  {
    id: "activity-1",
    kind: "decision",
    title: "Risk threshold exceeded",
    description: "Card payments · 644 needs an evidence review.",
    at: "2026-12-24T16:40:00Z",
    cohortId: "cohort-5",
    attention: true,
  },
  {
    id: "activity-2",
    kind: "feedback",
    title: "48 labels received",
    description: "Card payments · 648 has new feedback available.",
    at: "2026-12-24T16:25:00Z",
    cohortId: "cohort-1",
  },
  {
    id: "activity-3",
    kind: "decision",
    title: "Cohort confirmed within limit",
    description: "Account verification · 647 is below its threshold.",
    at: "2026-12-24T15:48:00Z",
    cohortId: "cohort-2",
  },
  {
    id: "activity-4",
    kind: "review",
    title: "Review capacity allocated",
    description: "220 reviews reserved across the latest cohort.",
    at: "2026-12-24T15:10:00Z",
    cohortId: "cohort-1",
  },
  {
    id: "activity-5",
    kind: "protocol",
    title: "Monitoring protocol registered",
    description: "A new immutable protocol was added to the workspace.",
    at: "2026-12-24T14:20:00Z",
  },
  {
    id: "activity-6",
    kind: "decision",
    title: "Completion assumptions need review",
    description: "Merchant onboarding · 641 has conflicting evidence.",
    at: "2026-12-23T13:22:00Z",
    cohortId: "cohort-8",
    attention: true,
  },
  {
    id: "activity-7",
    kind: "review",
    title: "Corrected label recorded",
    description: "Account verification · 639 is suspended for review.",
    at: "2026-12-22T11:45:00Z",
    cohortId: "cohort-10",
    attention: true,
  },
  {
    id: "activity-8",
    kind: "feedback",
    title: "Feedback batch imported",
    description: "86 records were added without duplicate counting.",
    at: "2026-12-21T10:16:00Z",
  },
  {
    id: "activity-9",
    kind: "protocol",
    title: "Sampling configuration saved",
    description: "All candidate inclusion probabilities were recorded.",
    at: "2026-12-18T14:12:00Z",
  },
];
export const mockDataset: Dataset = {
  source: "demo",
  anchor: DEMO_ANCHOR,
  updatedAt: "2026-12-24T16:45:00Z",
  cohorts: mockCohorts,
  activity: mockActivity,
  protocolId: null,
  familyBudget: 50000,
  familySpent: 28340,
};
