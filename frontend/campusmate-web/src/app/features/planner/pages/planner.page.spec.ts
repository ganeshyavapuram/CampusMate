import { StudySession } from '../../../shared/models/study-session.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { localToday } from '../../../shared/utils/dates';
import { PlannerPage } from './planner.page';

const dbms = { id: 's1', name: 'DBMS', is_weak_subject: true, exam_date: '2099-01-15' };

const session: StudySession = {
  id: 'p1',
  subject_id: 's1',
  subject_name: 'DBMS',
  scheduled_date: localToday(),
  duration_minutes: 45,
  status: 'planned',
  not_marked: false,
};
const done: StudySession = { ...session, id: 'p3', status: 'completed' };

describe('PlannerPage', () => {
  function render(sessions: StudySession[] = [], subjects = [dbms]): PageHarness<PlannerPage> {
    const page = new PageHarness(PlannerPage);
    page.reply('GET', '/subjects', subjects);
    page.reply('GET', '/users/me', { name: 'Priya', email: '', daily_study_hours: 3, time_zone: 'UTC' });
    page.reply('GET', '/planner/sessions', sessions);
    return page;
  }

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

    page.click('retry-plan');
    page.reply('PATCH', '/users/me', {});
    page.reply('POST', '/planner/generate', [session, done]);
    expect(page.all('plan-error').length).toBe(0);
    expect(page.all('session').length).toBe(2);
  });

  it('says how many sessions a regenerate replaces, and does nothing if it is cancelled', () => {
    const page = render([session]);
    page.dialogResult = false;
    page.click('regenerate');
    page.reply('GET', '/planner/regenerate-preview', { sessions_to_replace: 12 });
    expect(JSON.stringify(page.dialogs)).toContain('12 planned sessions from today on will be replaced.');
    page.expectNoRequests();
  });

  it('regenerates after confirming, and keeps the plan if that fails', () => {
    const page = render([session]);
    page.click('regenerate');
    page.reply('GET', '/planner/regenerate-preview', { sessions_to_replace: 1 });
    page.reply('POST', '/planner/regenerate', { detail: 'The AI service is unavailable right now.' }, 503);
    expect(page.text('plan-error')).toContain('unavailable');
    expect(page.all('session').length).toBe(1);
    page.click('retry-plan');
    page.reply('POST', '/planner/regenerate', [session, done]);
    expect(page.all('session').length).toBe(2);
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([], []).text('no-subjects')).toContain('Add your first subject');
  });

  describe('marking sessions', () => {
    const today = session;
    const missed = { ...today, status: 'missed' as const };

    it('offers the buttons only for planned sessions', () => {
      const page = render([today, done]);
      expect(page.all('mark-completed').length).toBe(1);
      expect(page.all('mark-missed').length).toBe(1);
    });

    it('marks a session completed and says what it earned', () => {
      const page = render([today]);
      page.click('mark-completed');
      expect(page.get<HTMLButtonElement>('mark-completed').disabled).toBe(true);
      page.reply('POST', '/planner/sessions/p1/complete', { ...today, reward: { xp_awarded: 10, new_badges: [] } });
      page.reply('GET', '/planner/sessions', [{ ...today, status: 'completed' }]);
      expect(page.messages).toEqual(['DBMS session completed. +10 XP.']);
      expect(page.text('session-status')).toBe('Done');
    });

    it('marks a session missed and shows the new plan', () => {
      const page = render([today]);
      page.click('mark-missed');
      expect(page.text('mark-missed')).toBe('Re-planning…');
      page.reply('POST', '/planner/sessions/p1/missed', { session: missed, replanned: true, message: null });
      page.reply('GET', '/planner/sessions', [missed, { ...session, id: 'p9' }]);
      expect(page.messages).toEqual(['Marked missed. Your plan has been updated.']);
      expect(page.all('session').length).toBe(2);
    });

    it('can try the re-plan again after it fails, although the session is already missed', () => {
      const page = render([today]);
      page.click('mark-missed');
      page.reply('POST', '/planner/sessions/p1/missed', { session: missed, replanned: false, message: 'AI is busy.' });
      page.reply('GET', '/planner/sessions', [missed]);
      expect(page.messages).toEqual(['AI is busy.']);
      expect(page.text('session-status')).toBe('Missed');

      page.snackBarAction.next();
      page.reply('POST', '/planner/sessions/p1/missed', { session: missed, replanned: true, message: null });
      page.reply('GET', '/planner/sessions', [missed]);
      expect(page.messages.at(-1)).toBe('Marked missed. Your plan has been updated.');
    });
  });
});
