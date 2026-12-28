import { StudySession } from '../../../shared/models/study-session.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { PlannerPage } from './planner.page';

const dbms = { id: 's1', name: 'DBMS', is_weak_subject: true, exam_date: '2099-01-15' };

const session: StudySession = {
  id: 'p1',
  subject_id: 's1',
  subject_name: 'DBMS',
  scheduled_date: '2026-10-19',
  duration_minutes: 45,
  status: 'planned',
  not_marked: false,
};
const tomorrow: StudySession = { ...session, id: 'p3', scheduled_date: '2026-10-20', status: 'completed' };

describe('PlannerPage', () => {
  function render(sessions: StudySession[] = [], subjects = [dbms]): PageHarness<PlannerPage> {
    const page = new PageHarness(PlannerPage);
    page.reply('GET', '/subjects', subjects);
    page.reply('GET', '/users/me', { name: 'Priya', email: '', daily_study_hours: 3, time_zone: 'UTC' });
    page.reply('GET', '/planner/sessions', sessions);
    return page;
  }

  it('shows each day with its sessions, minutes and status', () => {
    const page = render([session, { ...session, id: 'p2', subject_name: 'Java' }, tomorrow]);
    const days = page.all('day').map((day) => day.textContent?.replace(/\s+/g, ' '));
    expect(days.length).toBe(2);
    expect(days[0]).toMatch(/Mon 19 Oct.*DBMS.*45 min.*Planned.*Java/);
    expect(days[1]).toMatch(/Tue 20 Oct.*Done/);
  });

  it('saves the hours, then shows the new timetable', () => {
    const page = render();
    expect(page.text('no-plan')).toBe('No plan yet. Generate one above.');
    expect(page.get<HTMLInputElement>('hours-input').value).toBe('3');
    page.type('hours-input', '4');
    page.submit('plan-form');
    expect(page.reply('PATCH', '/users/me', {}).request.body).toEqual({ daily_study_hours: 4 });
    expect(page.text('ai-progress')).toContain('Making your timetable');
    expect(page.get<HTMLButtonElement>('submit-plan').disabled).toBe(true);
    expect(page.reply('POST', '/planner/generate', [session]).request.body).toEqual({
      subject_ids: ['s1'],
      daily_hours: 4,
    });
    expect(page.all('session').length).toBe(1);
  });

  it('keeps the old timetable and says why when the AI fails', () => {
    const page = render([session]);
    page.submit('plan-form');
    page.reply('PATCH', '/users/me', {});
    page.reply('POST', '/planner/generate', { detail: 'The AI service is unavailable right now.' }, 503);
    expect(page.text('plan-error')).toBe('The AI service is unavailable right now.');
    expect(page.all('session').length).toBe(1);
    expect(page.get<HTMLButtonElement>('submit-plan').disabled).toBe(false);
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([], []).text('no-subjects')).toContain('Add your first subject');
  });
});
