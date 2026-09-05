export type Kind = "followers" | "following";

export interface UserItem {
  username: string;
  user_id: number;
  full_name: string;
  profile_pic_url: string;
  is_private: boolean;
  is_verified: boolean;
  position?: number;
  is_mutual?: boolean;
}

export interface Profile {
  username: string;
  user_id: number;
  full_name: string;
  profile_pic_url: string;
  is_private: boolean;
  is_verified: boolean;
  followers_count: number;
  following_count: number;
}

export interface RecentResponse {
  target: string;
  kind: Kind;
  taken_at: string;
  from_cache: boolean;
  total_in_snapshot: number;
  items: UserItem[];
}

export interface SnapshotMeta {
  id: number;
  kind?: Kind;
  taken_at: string;
  total: number;
}

export interface ChangesResponse {
  target: string;
  kind: Kind;
  has_comparison: boolean;
  message?: string;
  current_snapshot?: SnapshotMeta;
  previous_snapshot?: SnapshotMeta;
  added: UserItem[];
  removed: UserItem[];
}

async function request<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) {
    let detail = `Erro ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      /* corpo não é JSON */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ ok: boolean; demo_mode: boolean; account: string | null }>("/api/health"),
  profile: (username: string) => request<Profile>(`/api/profile/${encodeURIComponent(username)}`),
  recent: (username: string, kind: Kind, limit = 50, refresh = false) =>
    request<RecentResponse>(
      `/api/${encodeURIComponent(username)}/${kind}/recent?limit=${limit}&refresh=${refresh}`
    ),
  changes: (username: string, kind: Kind) =>
    request<ChangesResponse>(`/api/${encodeURIComponent(username)}/changes?kind=${kind}`),
  history: (username: string) => request<SnapshotMeta[]>(`/api/${encodeURIComponent(username)}/history`),
  tracked: () => request<{ target: string; last_seen: string; snapshots: number }[]>("/api/tracked"),
};
