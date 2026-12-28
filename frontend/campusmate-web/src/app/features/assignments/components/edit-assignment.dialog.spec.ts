import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';

import { PageHarness } from '../../../shared/testing/page-harness';
import { EditAssignmentDialog } from './edit-assignment.dialog';

describe('EditAssignmentDialog', () => {
  const close = vi.fn();
  const assignment = { id: 'a1', subject_id: 's1', title: 'ER diagram', description: null, due_date: '2020-01-15' };
  const subjects = [{ id: 's1', name: 'DBMS', is_weak_subject: false, exam_date: null }];

  function render(): PageHarness<EditAssignmentDialog> {
    close.mockReset();
    return new PageHarness(EditAssignmentDialog, {
      providers: [
        { provide: MAT_DIALOG_DATA, useValue: { assignment, subjects } },
        { provide: MatDialogRef, useValue: { close } },
      ],
    });
  }

  it('renames an overdue assignment without asking for a new due date', () => {
    const page = render();
    expect(page.get<HTMLInputElement>('title-input').value).toBe('ER diagram');
    page.type('title-input', 'ER diagram v2');
    page.submit('assignment-form');
    expect(page.reply('PATCH', '/assignments/a1', {}).request.body).toEqual({
      title: 'ER diagram v2',
      subject_id: 's1',
      due_date: '2020-01-15',
      description: null,
    });
    expect(close).toHaveBeenCalledWith(true);
  });

  it('refuses a different past date', () => {
    const page = render();
    page.type('due-date-input', '2020-01-16');
    page.submit('assignment-form');
    expect(page.text()).toContain("The due date can't be in the past.");
    page.expectNoRequests();
  });

  it("stays open with the server's message when saving fails", () => {
    const page = render();
    page.submit('assignment-form');
    page.reply('PATCH', '/assignments/a1', { detail: 'Assignment not found.' }, 404);
    expect(page.text('edit-error')).toBe('Assignment not found.');
    expect(close).not.toHaveBeenCalled();
  });
});
