import { rewardText } from './rewards';

describe('rewardText', () => {
  it('names the XP and the badges, and is empty when nothing was earned', () => {
    expect(rewardText({ xp_awarded: 20, new_badges: [] })).toBe('+20 XP.');
    expect(rewardText({ xp_awarded: 10, new_badges: ['First Step'] })).toBe('+10 XP. Badge unlocked: First Step!');
    expect(rewardText({ xp_awarded: 0, new_badges: ['A', 'B'] })).toBe('Badges unlocked: A, B!');
    expect(rewardText({ xp_awarded: 0, new_badges: [] })).toBe('');
  });
});
