import { CompletionReward } from '../models/reward.model';

/** "+20 XP. Badge unlocked: First Step!", or an empty text when nothing was earned. */
export function rewardText(reward: CompletionReward): string {
  const parts: string[] = [];
  if (reward.xp_awarded > 0) parts.push(`+${reward.xp_awarded} XP.`);
  if (reward.new_badges.length > 0) {
    parts.push(`${reward.new_badges.length === 1 ? 'Badge' : 'Badges'} unlocked: ${reward.new_badges.join(', ')}!`);
  }
  return parts.join(' ');
}
