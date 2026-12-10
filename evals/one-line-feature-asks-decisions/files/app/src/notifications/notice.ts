// Dismissible notices shown at the top of the team dashboard.
// Pattern used for billing and integration warnings.
export interface Notice {
  id: string;
  teamId: string;
  kind: "billing" | "integration" | "info";
  message: string;
  dismissedAt?: Date;
}

export async function postNotice(teamId: string, kind: Notice["kind"], message: string) {
  // writes to the notices collection; the dashboard shows undismissed notices
}
