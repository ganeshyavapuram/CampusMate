export interface Badge {
  code: string;
  name: string;
  /** How to earn it. */
  condition: string;
  /** Null until it is earned. */
  earned_at: string | null;
}

export interface Rewards {
  xp_total: number;
  level: number;
  xp_in_level: number;
  xp_per_level: number;
  current_streak: number;
  badges: Badge[];
}
