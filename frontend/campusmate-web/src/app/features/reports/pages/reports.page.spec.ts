import { PageHarness } from '../../../shared/testing/page-harness';
import { ReportsPage } from './reports.page';

const dbms = { id: 's1', name: 'DBMS', is_weak_subject: false, exam_date: null };
const weekly = {
  week_start: '2026-10-19',
  week_end: '2026-10-25',
  subjects: [{ subject_name: 'DBMS', minutes_completed: 90, sessions_completed: 2, sessions_planned: 3 }],
  assignments_due: 4,
  assignments_completed: 3,
  assignments_completed_percent: 75,
};

describe('ReportsPage', () => {
  beforeEach(() => vi.useFakeTimers({ now: new Date(2026, 9, 21, 12), toFake: ['Date'] }));
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  function render(name: string): PageHarness<ReportsPage> {
    const page = new PageHarness(ReportsPage, { inputs: { name } });
    page.reply('GET', '/subjects', [dbms]);
    return page;
  }

  const cells = (page: PageHarness<ReportsPage>, row = 0) =>
    [...page.get('row', row).querySelectorAll('td')].map((td) => td.textContent);

  it('shows the current week first, and any other week', () => {
    const page = render('weekly');
    page.reply('GET', '/reports/weekly?week_start=2026-10-19', weekly);
    expect(cells(page)).toEqual(['DBMS', '90', '2 of 3']);
    expect(page.text('note')).toBe('Assignments due this week: 4. Completed: 3 (75%).');

    page.click('previous-week');
    page.reply('GET', '/reports/weekly?week_start=2026-10-12', {
      ...weekly,
      subjects: [],
      assignments_due: 0,
      assignments_completed: 0,
      assignments_completed_percent: null,
    });
    expect(page.text('note')).toBe('No assignments were due this week.');
    expect(page.text('empty')).toBe('Nothing to report yet');
  });

  it('shows attendance, with a dash where there is no percentage', () => {
    const page = render('attendance');
    page.reply('GET', '/reports/attendance', [
      { subject_name: 'DBMS', held: 4, attended: 3, percentage: 75, status: 'At risk' },
      { subject_name: 'Java', held: 0, attended: 0, percentage: null, status: 'No classes logged yet' },
    ]);
    expect(cells(page)).toEqual(['DBMS', '4', '3', '75.0%', 'At risk']);
    expect(cells(page, 1)).toEqual(['Java', '0', '0', '–', 'No classes logged yet']);
    expect(page.all('subject-filter').length).toBe(0);
  });

  it('filters assignments by subject, and the CSV file too', () => {
    const page = render('assignments');
    page.reply('GET', '/reports/assignments', []);
    page.get('subject-filter').querySelector<HTMLElement>('.mat-mdc-select-trigger')!.click();
    page.fixture.detectChanges();
    document.querySelectorAll<HTMLElement>('mat-option')[1].click();
    page.fixture.detectChanges();
    page.reply('GET', '/reports/assignments?subject_id=s1', [
      { subject_name: 'DBMS', pending: 2, completed: 1, overdue: 1 },
    ]);
    expect(cells(page)).toEqual(['DBMS', '2', '1', '1']);

    let saved = '';
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      saved = this.download;
    });
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL: () => undefined }));
    page.click('csv');
    page.reply('GET', '/reports/assignments?subject_id=s1&format=csv', new Blob(['Subject']));
    expect(saved).toBe('assignments-report.csv');
  });

  it('shows notes with their summary and best score', () => {
    const page = render('notes');
    const note = { subject_name: 'DBMS', title: 'Joins', uploaded_at: '2026-10-19T09:00:00Z' };
    page.reply('GET', '/reports/notes', [
      { ...note, summary_start: 'An inner join…', best_score: 7, best_total: 8 },
      { ...note, summary_start: null, best_score: null, best_total: null },
    ]);
    expect(cells(page)).toEqual(['DBMS', 'Joins', '19 Oct 2026', 'An inner join…', '7 / 8']);
    expect(cells(page, 1).slice(3)).toEqual(['–', '–']);
  });

  it('loads the other report when the tab changes, and drops the late reply of the first', () => {
    const page = render('weekly');
    const late = page.http.expectOne((r) => r.url.endsWith('/reports/weekly'));
    page.fixture.componentRef.setInput('name', 'attendance');
    page.fixture.detectChanges();
    expect(late.cancelled).toBe(true);
    page.reply('GET', '/reports/attendance', []);
    expect(page.text('report-title')).toBe('Attendance');
  });

  it('prints the page, and offers to try again after a failure', () => {
    const print = vi.spyOn(window, 'print').mockImplementation(() => undefined);
    const page = render('attendance');
    page.reply('GET', '/reports/attendance', null, 500);
    expect(page.text('load-error')).toContain("Couldn't load the report");
    page.click('retry');
    page.reply('GET', '/reports/attendance', []);
    page.click('print');
    expect(print).toHaveBeenCalledOnce();
  });
});
