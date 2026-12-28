import { Subject } from '../../../shared/models/subject.model';
import { PageHarness } from '../../../shared/testing/page-harness';
import { Assignment } from '../../../shared/models/assignment.model';
import { AssignmentsPage } from './assignments.page';

const pending: Assignment = {
  id: 'a1',
  subject_id: 's1',
  subject_name: 'DBMS',
  title: 'ER diagram',
  description: 'Chapter 3',
  due_date: '2099-01-15',
  status: 'pending',
  is_due_soon: false,
  is_overdue: false,
  completed_at: null,
};
const dbms: Subject = { id: 's1', name: 'DBMS', is_weak_subject: false, exam_date: null };
const completed: Assignment = { ...pending, id: 'a2', title: 'Essay', description: null, status: 'completed' };

describe('AssignmentsPage', () => {
  function render(assignments: Assignment[], subjects = [dbms]): PageHarness<AssignmentsPage> {
    const page = new PageHarness(AssignmentsPage);
    page.reply('GET', '/assignments', assignments);
    page.reply('GET', '/subjects', subjects);
    return page;
  }

  /** Fills the form the way a student would, including picking the subject from the list. */
  function fill(page: PageHarness<AssignmentsPage>, title: string, dueDate: string): void {
    page.type('title-input', title);
    page.type('due-date-input', dueDate);
    page.get('subject-select').querySelector<HTMLElement>('.mat-mdc-select-trigger')!.click();
    page.fixture.detectChanges();
    document.querySelector<HTMLElement>('mat-option')!.click();
    page.fixture.detectChanges();
  }

  it('lists the title, subject, due date and status of each assignment', () => {
    const page = render([pending, completed]);
    expect(page.all('assignment').length).toBe(1);
    expect(page.text('assignment')).toMatch(/ER diagram.*Pending.*DBMS · Due Thu 15 Jan 2099.*Chapter 3/);
    page.get('show-completed').querySelector('button')!.click();
    page.fixture.detectChanges();
    expect(page.text('assignment')).toMatch(/Essay.*Completed/);
  });

  it('says so when there are none', () => {
    expect(render([]).text('empty')).toBe('No assignments yet');
  });

  it('offers to try again after a failure', () => {
    const page = new PageHarness(AssignmentsPage);
    page.reply('GET', '/assignments', null, 0);
    expect(page.text('load-error')).toContain("Can't reach CampusMate");
    page.click('retry');
    page.reply('GET', '/assignments', [pending]);
    expect(page.all('assignment').length).toBe(1);
  });

  it('adds an assignment and shows it without a page reload', () => {
    const page = render([]);
    fill(page, '  ER diagram ', '2099-01-15');
    page.type('description-input', 'Chapter 3');
    page.submit('assignment-form');
    const post = page.reply('POST', '/assignments', pending, 201);
    expect(post.request.body).toEqual({
      title: 'ER diagram',
      subject_id: 's1',
      due_date: '2099-01-15',
      description: 'Chapter 3',
    });
    page.reply('GET', '/assignments', [pending]);
    expect(page.all('assignment').length).toBe(1);
    expect(page.get<HTMLInputElement>('title-input').value).toBe('');
    expect(page.element.querySelector('mat-error')).toBeNull();
  });

  it('sends nothing for an empty form or a past due date', () => {
    const page = render([]);
    page.submit('assignment-form');
    expect(page.text()).toContain('Enter a title.');
    expect(page.text()).toContain('Choose a subject.');
    expect(page.text()).toContain('Choose a due date.');
    fill(page, 'ER diagram', '2000-01-01');
    page.submit('assignment-form');
    expect(page.text()).toContain("The due date can't be in the past.");
    page.expectNoRequests();
  });

  it("shows the server's message and keeps what was typed", () => {
    const page = render([]);
    fill(page, 'ER diagram', '2099-01-15');
    page.submit('assignment-form');
    page.reply('POST', '/assignments', { detail: "The due date can't be in the past." }, 422);
    expect(page.messages).toEqual(["The due date can't be in the past."]);
    expect(page.get<HTMLInputElement>('title-input').value).toBe('ER diagram');
  });

  it('points a student without subjects to the Subjects page', () => {
    expect(render([], []).text('no-subjects')).toContain('Add your first subject');
  });

  it('labels an assignment that is due soon', () => {
    const page = render([{ ...pending, is_due_soon: true }, completed]);
    expect(page.all('due-soon').length).toBe(1);
  });

  it('marks an assignment complete and says what it earned', () => {
    const page = render([pending]);
    page.click('complete');
    expect(page.get<HTMLButtonElement>('complete').disabled).toBe(true);
    const reward = { xp_awarded: 20, new_badges: ['First Step'] };
    page.reply('POST', '/assignments/a1/complete', { ...pending, status: 'completed', reward });
    expect(page.messages).toEqual(['"ER diagram" completed. +20 XP. Badge unlocked: First Step!']);
    page.reply('GET', '/assignments', [completed]);
    expect(page.all('complete').length).toBe(0);
  });

  it('keeps the assignment pending when completing it fails', () => {
    const page = render([pending]);
    page.click('complete');
    page.reply('POST', '/assignments/a1/complete', null, 500);
    expect(page.messages).toEqual(["Couldn't mark it complete. Please try again."]);
    page.reply('GET', '/assignments', [pending]);
    expect(page.get<HTMLButtonElement>('complete').disabled).toBe(false);
  });

  it('labels an overdue assignment', () => {
    const page = render([{ ...pending, is_overdue: true }]);
    expect(page.text('overdue')).toBe('Overdue');
    expect(page.all('due-soon').length).toBe(0);
  });

  it('reopens a completed assignment', () => {
    const page = render([completed]);
    page.get('show-completed').querySelector('button')!.click();
    page.fixture.detectChanges();
    page.click('reopen');
    page.reply('POST', '/assignments/a2/reopen', pending);
    page.reply('GET', '/assignments', [pending]);
    expect(page.text('empty')).toBe('No completed assignments yet');
  });

  it('deletes only after confirming', () => {
    const page = render([pending]);
    page.dialogResult = undefined;
    page.click('delete');
    page.expectNoRequests();
    page.dialogResult = true;
    page.click('delete');
    page.reply('DELETE', '/assignments/a1', null, 204);
    page.reply('GET', '/assignments', []);
    expect(page.text('empty')).toBe('No assignments yet');
  });

  it('reloads the list after an edit is saved', () => {
    const page = render([pending]);
    page.click('edit');
    expect(page.dialogs).toEqual([{ assignment: pending, subjects: [dbms] }]);
    page.reply('GET', '/assignments', [{ ...pending, title: 'ER diagram v2' }]);
    expect(page.text('title')).toBe('ER diagram v2');
  });
});
