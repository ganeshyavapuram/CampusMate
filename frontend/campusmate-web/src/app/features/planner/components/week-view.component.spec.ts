import { StudySession } from '../../../shared/models/study-session.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { WeekViewComponent } from './week-view.component';

const session: StudySession = {
  id: 'p1',
  subject_id: 's1',
  subject_name: 'DBMS',
  scheduled_date: '2026-10-21',
  duration_minutes: 45,
  status: 'planned',
  not_marked: false,
};

describe('WeekViewComponent', () => {
  beforeEach(() => vi.useFakeTimers({ now: new Date(2026, 9, 21, 12), toFake: ['Date'] }));
  afterEach(() => vi.useRealTimers());

  function render(sessions: StudySession[]): PageHarness<WeekViewComponent> {
    return new PageHarness(WeekViewComponent, { inputs: { sessions, afterChange: () => undefined } });
  }

  it('shows Monday to Sunday of this week, with today marked', () => {
    const page = render([session]);
    expect(page.text('week-label')).toBe('19 Oct – 25 Oct 2026');
    const days = page.all('day');
    expect(days.length).toBe(7);
    expect(days[2].getAttribute('aria-current')).toBe('date');
    expect(days[2].textContent).toMatch(/Wed 21 Oct[\s\S]*Today[\s\S]*DBMS[\s\S]*45 min/);
    expect(days[3].textContent).toContain('Nothing planned');
    expect(page.all('this-week').length).toBe(0);
  });

  it('moves to the weeks before and after, and back', () => {
    const page = render([session, { ...session, id: 'p2', subject_name: 'Java', scheduled_date: '2026-10-26' }]);
    page.click('next-week');
    expect(page.text('week-label')).toBe('26 Oct – 1 Nov 2026');
    expect(page.all('session').length).toBe(1);
    expect(page.text('session')).toContain('Java');
    page.click('this-week');
    page.click('previous-week');
    expect(page.text('week-label')).toBe('12 Oct – 18 Oct 2026');
    expect(page.all('session').length).toBe(0);
  });

  it('gives every status its own text', () => {
    const page = render([
      session,
      { ...session, id: 'p2', status: 'completed' },
      { ...session, id: 'p3', status: 'missed' },
      { ...session, id: 'p4', scheduled_date: '2026-10-20', not_marked: true },
    ]);
    expect(page.all('session-status').map((s) => s.textContent)).toEqual(['Not marked', 'Planned', 'Done', 'Missed']);
  });
});
