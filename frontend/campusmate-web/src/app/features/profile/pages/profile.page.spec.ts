import { AuthService } from '../../../core/auth/auth.service';
import { Profile } from '../../../core/user/user.service';
import { PageHarness } from '../../../shared/testing/page-harness';
import { Rewards } from '../models/rewards.model';
import { ProfilePage } from './profile.page';

const profile: Profile = { name: 'Priya', email: 'priya@example.com', daily_study_hours: 2, time_zone: 'UTC' };
const names = ['7-Day Streak', 'Quiz Master', 'Early Bird', 'Perfect Attendance'];
const newStudent: Rewards = {
  xp_total: 0,
  level: 1,
  xp_in_level: 0,
  xp_per_level: 100,
  current_streak: 0,
  badges: names.map((name) => ({ code: name, name, condition: `How to get ${name}`, earned_at: null })),
};

describe('ProfilePage', () => {
  function render(rewards: Rewards = newStudent, loaded: Profile = profile): PageHarness<ProfilePage> {
    const page = new PageHarness(ProfilePage, { providers: [{ provide: AuthService, useValue: {} }] });
    page.reply('GET', '/users/me', loaded);
    page.reply('GET', '/rewards', rewards);
    return page;
  }

  it('shows a new student 0 XP, level 1, no streak and four locked badges with how to earn them', () => {
    const page = render();
    expect(page.text('name')).toBe('Priya');
    expect(page.text()).toContain('priya@example.com');
    expect(page.text('numbers')).toMatch(/Level ?1 ?Total XP ?0 ?Day streak ?0/);
    const badges = page.all('badge');
    expect(badges.length).toBe(4);
    expect(badges.every((badge) => badge.classList.contains('locked'))).toBe(true);
    expect(badges[0].textContent).toMatch(/How to get 7-Day Streak[\s\S]*Not earned yet/);
  });

  it('shows 240 XP as level 3 with 40 / 100 XP', () => {
    const page = render({ ...newStudent, xp_total: 240, level: 3, xp_in_level: 40, current_streak: 7 });
    expect(page.text('numbers')).toMatch(/Level ?3 ?Total XP ?240 ?Day streak ?7/);
    expect(page.text('level-progress')).toBe('40 / 100 XP to level 4');
    expect(page.element.querySelector('mat-progress-bar')?.getAttribute('aria-valuenow')).toBe('40');
  });

  it('shows when a badge was earned', () => {
    const [first, ...rest] = newStudent.badges;
    const page = render({ ...newStudent, badges: [{ ...first, earned_at: '2026-10-19T09:00:00Z' }, ...rest] });
    expect(page.get('badge').classList.contains('locked')).toBe(false);
    expect(page.text('badge')).toContain('Earned 19 Oct 2026');
  });

  it('shows the new name after it is saved', () => {
    const page = render();
    page.type('name-input', 'Priya S');
    page.submit('name-form');
    page.reply('PATCH', '/users/me', { ...profile, name: 'Priya S' });
    expect(page.text('name')).toBe('Priya S');
  });

  it('offers to try again when loading fails', () => {
    const page = new PageHarness(ProfilePage, { providers: [{ provide: AuthService, useValue: {} }] });
    page.reply('GET', '/rewards', newStudent);
    page.reply('GET', '/users/me', null, 500);
    expect(page.text('load-error')).toContain("Couldn't load your profile");
    page.click('retry');
    page.reply('GET', '/users/me', profile);
    page.reply('GET', '/rewards', newStudent);
    expect(page.text('name')).toBe('Priya');
  });
});
