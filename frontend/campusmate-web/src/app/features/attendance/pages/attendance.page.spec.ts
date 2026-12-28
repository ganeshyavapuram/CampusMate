import { AttendanceSummary } from '../../../shared/models/attendance.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { localToday } from '../../../shared/utils/dates';
import { AttendancePage } from './attendance.page';

function summary(values: Partial<AttendanceSummary>): AttendanceSummary {
  return {
    subject_id: 's1',
    subject_name: 'DBMS',
    attended: 20,
    total: 24,
    percentage: 83.3,
    classes_needed: 0,
    classes_can_miss: 2,
    status: 'ok',
    threshold: 75,
    next_class_date: null,
    ...values,
  };
}
const below = summary({ attended: 17, percentage: 70.8, classes_needed: 4, classes_can_miss: 0, status: 'below' });
const atRisk = summary({ attended: 18, percentage: 75, classes_can_miss: 0, status: 'at_risk' });

describe('AttendancePage', () => {
  function render(summaries: AttendanceSummary[]): PageHarness<AttendancePage> {
    const page = new PageHarness(AttendancePage);
    page.reply('GET', '/attendance/summary', summaries);
    return page;
  }

  function chooseSubject(page: PageHarness<AttendancePage>): void {
    page.get('subject-select').querySelector<HTMLElement>('.mat-mdc-select-trigger')!.click();
    page.fixture.detectChanges();
    document.querySelector<HTMLElement>('mat-option')!.click();
    page.fixture.detectChanges();
  }

  it('20 of 24: two more can be missed and there is no warning', () => {
    const page = render([summary({})]);
    expect(page.text('subject-card')).toContain('83.3%');
    expect(page.text('subject-card')).toContain('You can miss 2 more classes');
    expect(page.all('warning').length).toBe(0);
  });

  it('17 of 24: below 75%, attend the next 4', () => {
    const page = render([below]);
    expect(page.text('subject-card')).toContain('70.8%');
    expect(page.text('warning')).toBe('Below 75%');
    expect(page.text('subject-card')).toContain('Attend the next 4 classes');
  });

  it('18 of 24: at risk, with the next class when the timetable has one', () => {
    const page = render([{ ...atRisk, next_class_date: '2026-10-19' }]);
    expect(page.text('subject-card')).toContain('75.0%');
    expect(page.text('warning')).toBe('At risk');
    expect(page.text('subject-card')).toContain('Next class: Mon 19 Oct');
  });

  it('says when nothing has been logged', () => {
    const page = render([summary({ attended: 0, total: 0, percentage: null, status: 'none' })]);
    expect(page.text('subject-card')).toContain('No classes logged yet');
  });

  it('logs a class for today and updates the percentage from the reply', () => {
    const page = render([atRisk]);
    chooseSubject(page);
    page.click('absent');
    const post = page.reply('POST', '/attendance', { record: {}, summary: below }, 201);
    expect(post.request.body).toEqual({ subject_id: 's1', date: localToday(), present: false });
    expect(page.text('subject-card')).toContain('70.8%');
    page.expectNoRequests();
  });

  it("shows the server's message for a duplicate entry", () => {
    const page = render([summary({})]);
    chooseSubject(page);
    page.click('present');
    page.reply('POST', '/attendance', { detail: "You've already logged DBMS for 19 Oct 2026." }, 409);
    expect(page.text('form-error')).toBe("You've already logged DBMS for 19 Oct 2026.");
  });

  it('sends nothing without a subject or for a future date', () => {
    const page = render([summary({})]);
    page.click('present');
    expect(page.text()).toContain('Choose a subject.');
    chooseSubject(page);
    page.type('date-input', '2099-01-01');
    page.click('present');
    expect(page.text()).toContain("The date can't be in the future.");
    page.expectNoRequests();
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([]).text('empty')).toContain('Add your first subject');
  });
});
