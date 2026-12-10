export interface SavedSearch { id: string; ownerId: string; query: string; createdAt: Date }

export async function listSavedSearches(ownerId: string): Promise<SavedSearch[]> {
  return [];
}
