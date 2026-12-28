import { TestBed } from '@angular/core/testing';

import { StudySession } from '../../../shared/models/study-session.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { Dashboard } from '../models/dashboard.model';
import { DashboardPage } from './dashboard.page';

const empty: Dashboard = {
  name: 'Priya',
  today: '2026-10-19',
  todays_classes: [],
  todays_sessions: [],
  pending_assignments: [],
  upcoming_exams: [],
  attendance: [],
  rewards: { xp_total: 0, level: 1, xp_in_level: 0, xp_per_level: 100, current_streak: 0 },
};
const subject = { subject_id: 's1', subject_name: 'DBMS' };
const assignment = {
  ...subject,
  id: 'a1',
  title: 'ER diagram',
  description: null,
  due_date: '2026-10-20',
  status: 'pending' as const,
  is_due_soon: true,
  is_overdue: false,
  completed_at: null,
};
const attendance = {
  ...subject,
  attended: 17,
  total: 24,
  percentage: 70.8,
  classes_needed: 4,
  classes_can_miss: 0,
  status: 'below' as const,
  threshold: 75,
  next_class_date: null,
};

describe('DashboardPage', () => {
  function render(data: Partial<Dashboard>, unmarked: StudySession[] = []): PageHarness<DashboardPage> {
    const page = new PageHarness(DashboardPage);
    page.reply('GET', '/dashboard', { ...empty, ...data });
    page.reply('GET', '/dashboard/suggestion', { text: null });
    page.reply('GET', '/planner/unmarked', unmarked);
    return page;
  }

  it('fills every card from the one reply', () => {
    const page = render({
      todays_classes: [{ ...subject, id: 'c1', weekday: 0, start_time: '09:00', end_time: '10:00' }],
      todays_sessions: [{ ...subject, id: 'p1', scheduled_date: '2026-10-19', duration_minutes: 45 }],
      pending_assignments: [assignment],
      upcoming_exams: [
        { ...subject, exam_date: '2026-10-20', days_left: 1 },
        { ...subject, subject_id: 's2', exam_date: '2026-10-29', days_left: 10 },
      ],
      attendance: [attendance],
      rewards: { xp_total: 130, level: 2, xp_in_level: 30, xp_per_level: 100, current_streak: 4 },
    });
    expect(page.text()).toContain('Hello, Priya');
    expect(page.text()).toContain('Monday 19 October 2026');
    expect(page.text('stats')).toMatch(/130 XP · Level 2.*4-day streak/);
    expect(page.text('classes')).toMatch(/DBMS ?09:00 – 10:00/);
    expect(page.text('sessions')).toMatch(/DBMS ?45 minutes/);
    expect(page.text('assignments')).toMatch(/ER diagram ?Due soon.*DBMS · Due Tue 20 Oct/);
    expect(page.text('exams')).toMatch(/Tue 20 Oct 2026 · tomorrow.*Thu 29 Oct 2026 · in 10 days/);
    expect(page.text('attendance')).toMatch(/70\.8%.*Below 75%.*Attend the next 4 classes/);
  });

  it('tells a new student what is missing and links to where it is added', () => {
    const page = render({});
    const link = (card: string) => page.get(card).querySelector('a')?.getAttribute('href');
    expect(page.text('classes')).toContain('No classes today');
    expect(link('classes')).toBe('/timetable');
    expect(page.text('sessions')).toContain('No sessions today');
    expect(link('sessions')).toBe('/planner');
    expect(page.text('assignments')).toContain('No pending assignments');
    expect(link('assignments')).toBe('/assignments');
    expect(page.text('exams')).toContain('No upcoming exams');
    expect(link('exams')).toBe('/subjects');
    expect(link('attendance')).toBe('/subjects');
    expect(page.text('stats')).toContain('No streak yet');
  });

  it('shows five assignments and links to the rest', () => {
    const page = render({ pending_assignments: Array.from({ length: 7 }, (_, i) => ({ ...assignment, id: `a${i}` })) });
    expect(page.get('assignments').querySelectorAll('li').length).toBe(5);
    expect(page.text('all-assignments')).toBe('See all 7');
  });

  it('offers to try again after a failure', () => {
    const page = new PageHarness(DashboardPage);
    page.reply('GET', '/dashboard', null, 500);
    page.click('retry');
    page.reply('GET', '/dashboard', empty);
    expect(page.text()).toContain('Hello, Priya');
  });

  it('asks about past sessions that were never marked', () => {
    const session: StudySession = {
      ...subject,
      id: 'p1',
      scheduled_date: '2026-10-18',
      duration_minutes: 45,
      status: 'planned',
      not_marked: true,
    };
    const page = render({}, [session]);
    expect(page.text('unmarked')).toMatch(/DBMS.*Sun 18 Oct · 45 min/);
    page.click('mark-completed');
    page.reply('POST', '/planner/sessions/p1/complete', { ...session, reward: { xp_awarded: 10, new_badges: [] } });
    page.reply('GET', '/planner/unmarked', []);
    page.reply('GET', '/dashboard', { ...empty, rewards: { ...empty.rewards, xp_total: 10 } });
    expect(page.all('unmarked').length).toBe(0);
    expect(page.text('stats')).toContain('10 XP');
  });

  it('says how many assignments are overdue, also those not in the short list', () => {
    const pending = Array.from({ length: 7 }, (_, i) => ({ ...assignment, id: `a${i}`, is_overdue: i !== 3 }));
    expect(render({ pending_assignments: pending }).text('overdue-count')).toBe('6 overdue');
    TestBed.resetTestingModule();
    expect(render({ pending_assignments: [assignment] }).all('overdue-count').length).toBe(0);
  });
});
