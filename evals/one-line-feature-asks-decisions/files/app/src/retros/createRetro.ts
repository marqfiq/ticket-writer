import { getRetroLimit, countRetrosThisMonth } from "../billing/limits";
import { db } from "../db";

export interface Retro {
  id: string;
  teamId: string;
  title: string;
  facilitatorId: string;
  templateId: string;
  scheduledFor: Date;
}

// Only team admins can create retros. Checked on the server.
export async function createRetro(userId: string, input: Omit<Retro, "id">): Promise<Retro> {
  const member = await db.teamMembers.get(input.teamId, userId);
  if (!member || member.role !== "admin") {
    throw new HttpError(403, "Only team admins can create retros");
  }
  const team = await db.teams.get(input.teamId);
  const used = await countRetrosThisMonth(input.teamId);
  if (used >= getRetroLimit(team.plan)) {
    throw new HttpError(402, "Monthly retro limit reached");
  }
  return db.retros.insert(input);
}

class HttpError extends Error {
  constructor(public status: number, message: string) { super(message); }
}
