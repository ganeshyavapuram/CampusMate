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

const records = [
  { id: 'r2', subject_id: 's1', date: '2026-10-20', present: false },
  { id: 'r1', subject_id: 's1', date: '2026-10-19', present: true },
];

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
    page.click('edit-existing');
    page.reply('GET', '/attendance?subject_id=s1', records);
    expect(page.all('record').length).toBe(2);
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

  describe('history', () => {
    function open(): PageHarness<AttendancePage> {
      const page = render([atRisk]);
      page.expectNoRequests(); // closed by default, and loaded only when opened
      page.click('history-toggle');
      page.reply('GET', '/attendance?subject_id=s1', records);
      return page;
    }

    it('lists each date with present or absent, in the order the back end gives', () => {
      const rows = open()
        .all('record')
        .map((row) => row.textContent?.replace(/\s+/g, ' '));
      expect(rows[0]).toMatch(/Tue 20 Oct 2026.*Absent/);
      expect(rows[1]).toMatch(/Mon 19 Oct 2026.*Present/);
    });

    it('updates the percentage straight away when a record is switched', () => {
      const page = open();
      page.click('present-switch', 1);
      expect(page.reply('PATCH', '/attendance/r1', { record: {}, summary: below }).request.body).toEqual({
        present: false,
      });
      page.reply('GET', '/attendance?subject_id=s1', records);
      expect(page.text('subject-card')).toContain('70.8%');
    });

    it('deletes only after confirming, then updates the figures', () => {
      const page = open();
      page.dialogResult = false;
      page.click('delete-record');
      page.expectNoRequests();
      page.dialogResult = true;
      page.click('delete-record');
      page.reply('DELETE', '/attendance/r2', summary({}));
      page.reply('GET', '/attendance?subject_id=s1', [records[1]]);
      expect(page.all('record').length).toBe(1);
      expect(page.text('subject-card')).toContain('83.3%');
    });

    it('puts the switch back when the change is not saved', () => {
      const page = open();
      page.click('present-switch', 1);
      page.reply('PATCH', '/attendance/r1', null, 500);
      page.reply('GET', '/attendance?subject_id=s1', records);
      expect(page.messages).toEqual(["Couldn't change it. Please try again."]);
      expect(page.get('present-switch', 1).querySelector('button')!.getAttribute('aria-checked')).toBe('true');
    });
  });
});
