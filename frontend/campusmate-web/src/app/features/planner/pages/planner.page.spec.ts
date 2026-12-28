import { PageHarness } from '../../../shared/testing/page-harness';
import { PlannerPage } from './planner.page';

const dbms = { id: 's1', name: 'DBMS', is_weak_subject: true, exam_date: '2099-01-15' };

describe('PlannerPage', () => {
  function render(subjects = [dbms]): PageHarness<PlannerPage> {
    const page = new PageHarness(PlannerPage);
    page.reply('GET', '/subjects', subjects);
    page.reply('GET', '/users/me', { name: 'Priya', email: '', daily_study_hours: 3, time_zone: 'UTC' });
    return page;
  }

  it('fills in the saved hours and saves a new value', () => {
    const page = render();
    expect(page.get<HTMLInputElement>('hours-input').value).toBe('3');
    page.type('hours-input', '4');
    page.submit('plan-form');
    expect(page.reply('PATCH', '/users/me', {}).request.body).toEqual({ daily_study_hours: 4 });
    expect(page.messages).toEqual(['Study hours saved.']);
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([]).text('no-subjects')).toContain('Add your first subject');
  });
});
