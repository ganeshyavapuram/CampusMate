import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, TestRequest, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { MatDialog } from '@angular/material/dialog';
import { of } from 'rxjs';

import { environment } from '../../../../environments/environment';
import { Subject } from '../../../shared/models/subject.model';
import { localToday } from '../../../shared/utils/dates';
import { SubjectsPage, describeRemovals } from './subjects.page';

describe('SubjectsPage', () => {
  const base = `${environment.apiBaseUrl}/subjects`;
  const dbms: Subject = { id: 's1', name: 'DBMS', is_weak_subject: true, exam_date: '2099-01-15' };
  const java: Subject = { id: 's2', name: 'Java', is_weak_subject: false, exam_date: null };

  let fixture: ComponentFixture<SubjectsPage>;
  let http: HttpTestingController;
  const dialog = { open: vi.fn() };

  beforeEach(async () => {
    dialog.open.mockReset();
    await TestBed.configureTestingModule({
      imports: [SubjectsPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), { provide: MatDialog, useValue: dialog }],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const el = () => fixture.nativeElement as HTMLElement;
  const q = <T extends Element>(sel: string) => el().querySelector(sel) as T;
  const names = () => [...el().querySelectorAll('[data-testid="subject-name"]')].map((n) => n.textContent?.trim());

  function render(subjects: Subject[]): void {
    fixture = TestBed.createComponent(SubjectsPage);
    fixture.detectChanges();
    http.expectOne(base).flush(subjects);
    fixture.detectChanges();
  }

  function type(testId: string, value: string): void {
    const input = q<HTMLInputElement>(`[data-testid="${testId}"]`);
    input.value = value;
    input.dispatchEvent(new Event('input'));
  }

  function submit(): void {
    q<HTMLFormElement>('[data-testid="subject-form"]').dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  function expectReload(subjects: Subject[]): void {
    http.expectOne((r) => r.method === 'GET' && r.url === base).flush(subjects);
    fixture.detectChanges();
  }

  it('lists the subjects with a Weak label and the exam date', () => {
    render([dbms, java]);
    expect(names()).toEqual(['DBMS', 'Java']);
    const rows = el().querySelectorAll('[data-testid="subject-row"]');
    expect(rows[0].querySelector('[data-testid="weak-label"]')?.textContent).toContain('Weak');
    expect(rows[0].textContent).toContain('Exam 15 Jan 2099');
    expect(rows[1].querySelector('[data-testid="weak-label"]')).toBeNull();
    expect(rows[1].textContent).toContain('No exam date');
  });

  it('shows an empty state when there are no subjects', () => {
    render([]);
    expect(q('[data-testid="empty-state"]').textContent).toContain('No subjects yet');
  });

  it('adds a subject and shows it in the list without a page reload', () => {
    render([]);
    type('name-input', '  Computer Networks  ');
    type('exam-date-input', '2099-03-01');
    q<HTMLInputElement>('[data-testid="weak-checkbox"] input').click();
    submit();

    const post = http.expectOne((r) => r.method === 'POST');
    expect(post.request.body).toEqual({ name: 'Computer Networks', is_weak_subject: true, exam_date: '2099-03-01' });
    const created: Subject = { id: 's3', name: 'Computer Networks', is_weak_subject: true, exam_date: '2099-03-01' };
    post.flush(created);
    expectReload([created]);

    expect(names()).toEqual(['Computer Networks']);
    expect(q<HTMLInputElement>('[data-testid="name-input"]').value).toBe('');
    // The cleared form is a fresh one: no "Enter a subject name." right after a successful add.
    expect(el().querySelector('mat-error')).toBeNull();
  });

  it('sends a missing exam date as null', () => {
    render([]);
    type('name-input', 'Java');
    submit();
    expect(http.expectOne((r) => r.method === 'POST').request.body).toEqual({
      name: 'Java',
      is_weak_subject: false,
      exam_date: null,
    });
  });

  it('shows an error and sends nothing when the name is empty', () => {
    render([]);
    type('name-input', '   ');
    submit();
    http.expectNone((r) => r.method === 'POST');
    expect(el().textContent).toContain('Enter a subject name.');
  });

  it('does not show an error for just clicking away from the empty name', () => {
    render([]);
    q('[data-testid="name-input"]').dispatchEvent(new Event('blur'));
    fixture.detectChanges();
    expect(el().querySelector('mat-error')).toBeNull();
  });

  it('shows an error and sends nothing for a past exam date', () => {
    render([]);
    type('name-input', 'Java');
    type('exam-date-input', '2000-01-01');
    submit();
    http.expectNone((r) => r.method === 'POST');
    expect(el().textContent).toContain("The exam date can't be in the past.");
  });

  it("shows the server's message for a duplicate name", () => {
    render([dbms]);
    type('name-input', 'dbms');
    submit();
    http
      .expectOne((r) => r.method === 'POST')
      .flush({ detail: 'You already have a subject called "dbms".' }, { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    expect(q('[data-testid="form-error"]').textContent).toContain('You already have a subject called "dbms".');
    expect(names()).toEqual(['DBMS']);
  });

  it('edits a subject: fills the form, sends PATCH and reloads', () => {
    render([dbms]);
    q<HTMLButtonElement>('[data-testid="edit-button"]').click();
    fixture.detectChanges();
    expect(q<HTMLInputElement>('[data-testid="name-input"]').value).toBe('DBMS');
    expect(q('[data-testid="save-button"]').textContent).toContain('Save changes');

    type('name-input', 'Databases');
    type('exam-date-input', '');
    submit();

    const patch = http.expectOne(`${base}/s1`);
    expect(patch.request.method).toBe('PATCH');
    expect(patch.request.body).toEqual({ name: 'Databases', is_weak_subject: true, exam_date: null });
    patch.flush({ ...dbms, name: 'Databases', exam_date: null });
    expectReload([{ ...dbms, name: 'Databases', exam_date: null }]);
    expect(names()).toEqual(['Databases']);
    expect(q('[data-testid="save-button"]').textContent).toContain('Add subject');
  });

  it('lets a subject keep an exam date that has already passed', () => {
    render([{ ...dbms, exam_date: '2000-01-01' }]);
    q<HTMLButtonElement>('[data-testid="edit-button"]').click();
    fixture.detectChanges();
    type('name-input', 'Databases');
    submit();
    expect(http.expectOne(`${base}/s1`).request.body.exam_date).toBe('2000-01-01');
  });

  it('shows how many records will be removed before deleting, then deletes on confirm', () => {
    render([dbms, java]);
    dialog.open.mockReturnValue({ afterClosed: () => of(true) });

    q<HTMLButtonElement>('[data-testid="delete-button"]').click();
    http
      .expectOne(`${base}/s1/delete-preview`)
      .flush({ assignments: 2, notes: 1, study_sessions: 0, attendance_records: 3 });

    const data = dialog.open.mock.calls[0][1].data;
    expect(data.title).toBe('Delete "DBMS"?');
    expect(data.message[0]).toBe('This will also permanently remove 2 assignments, 1 note and 3 attendance records.');

    const del: TestRequest = http.expectOne((r) => r.method === 'DELETE');
    expect(del.request.url).toBe(`${base}/s1`);
    del.flush(null, { status: 204, statusText: 'No Content' });
    expectReload([java]);
    expect(names()).toEqual(['Java']);
  });

  it('does not delete when the dialog is cancelled', () => {
    render([dbms]);
    dialog.open.mockReturnValue({ afterClosed: () => of(false) });
    q<HTMLButtonElement>('[data-testid="delete-button"]').click();
    http.expectOne(`${base}/s1/delete-preview`).flush({ assignments: 0, notes: 0, study_sessions: 0, attendance_records: 0 });
    http.expectNone((r) => r.method === 'DELETE');
  });

  it('offers a retry when the list fails to load', () => {
    fixture = TestBed.createComponent(SubjectsPage);
    fixture.detectChanges();
    http.expectOne(base).flush({ detail: 'boom' }, { status: 500, statusText: 'Server Error' });
    fixture.detectChanges();
    expect(el().textContent).toContain('Try again');
  });
});

describe('describeRemovals', () => {
  it('lists only the kinds of record that exist', () => {
    expect(describeRemovals({ assignments: 1, notes: 0, study_sessions: 4, attendance_records: 0 })).toBe(
      'This will also permanently remove 1 assignment and 4 study sessions.',
    );
  });

  it('says so when nothing else will be removed', () => {
    expect(describeRemovals({ assignments: 0, notes: 0, study_sessions: 0, attendance_records: 0 })).toBe(
      'It has no assignments, notes, study sessions or attendance records.',
    );
  });
});

describe('localToday', () => {
  it('formats the local date as YYYY-MM-DD', () => {
    expect(localToday(new Date(2027, 0, 5, 23, 30))).toBe('2027-01-05');
  });
});
