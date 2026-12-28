import { PageHarness } from '../../../shared/testing/page-harness';
import { PlanFormComponent, PlanRequest } from './plan-form.component';

const subjects = [
  { id: 's1', name: 'DBMS', is_weak_subject: true, exam_date: '2099-01-15' },
  { id: 's2', name: 'Java', is_weak_subject: false, exam_date: null },
  { id: 's3', name: 'Maths', is_weak_subject: false, exam_date: '2020-01-15' },
];

describe('PlanFormComponent', () => {
  function render(savedHours: number | null = 3): { page: PageHarness<PlanFormComponent>; sent: PlanRequest[] } {
    const page = new PageHarness(PlanFormComponent, {
      inputs: { subjects, savedHours, submitLabel: 'Generate timetable' },
    });
    const sent: PlanRequest[] = [];
    page.fixture.componentInstance.requested.subscribe((request) => sent.push(request));
    return { page, sent };
  }

  it('starts with the saved hours and every subject whose exam is still to come', () => {
    const { page, sent } = render();
    expect(page.text()).toMatch(/DBMS.*Weak.*Exam 15 Jan 2099.*Java.*No exam date.*Maths.*Exam was on 15 Jan 2020/);
    page.submit('plan-form');
    expect(sent).toEqual([{ subject_ids: ['s1', 's2'], daily_hours: 3 }]);
  });

  it('leaves out a subject that is unticked', () => {
    const { page, sent } = render();
    page.click('subject', 1);
    page.type('hours-input', '4.5');
    page.submit('plan-form');
    expect(sent).toEqual([{ subject_ids: ['s1'], daily_hours: 4.5 }]);
  });

  it('sends nothing without a subject', () => {
    const { page, sent } = render();
    page.click('subject', 0);
    page.click('subject', 1);
    page.submit('plan-form');
    expect(page.text('no-choice')).toBe('Choose at least one subject.');
    expect(sent).toEqual([]);
  });

  it.each(['', '0', '12.5', '0.75'])('refuses "%s" hours', (hours) => {
    const { page, sent } = render(null);
    page.type('hours-input', hours);
    page.submit('plan-form');
    expect(page.text()).toContain('Choose 0.5 to 12 hours');
    expect(sent).toEqual([]);
  });
});
