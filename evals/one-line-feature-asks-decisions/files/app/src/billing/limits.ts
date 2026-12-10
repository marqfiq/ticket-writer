export type Plan = "free" | "team" | "business";

const MONTHLY_RETRO_LIMIT: Record<Plan, number> = {
  free: 5,
  team: Infinity,
  business: Infinity,
};

export function getRetroLimit(plan: Plan): number {
  return MONTHLY_RETRO_LIMIT[plan];
}

export async function countRetrosThisMonth(teamId: string): Promise<number> {
  // implementation omitted in fixture
  return 0;
}
