import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';

import { PageHarness } from '../../../shared/testing/page-harness';
import { RenameNoteDialog } from './rename-note.dialog';

describe('RenameNoteDialog', () => {
  const close = vi.fn();

  function render(): PageHarness<RenameNoteDialog> {
    close.mockReset();
    return new PageHarness(RenameNoteDialog, {
      providers: [
        { provide: MAT_DIALOG_DATA, useValue: { id: 'n1', title: 'joins.pdf' } },
        { provide: MatDialogRef, useValue: { close } },
      ],
    });
  }

  it('saves the new title and closes with the note', () => {
    const page = render();
    expect(page.get<HTMLInputElement>('title-input').value).toBe('joins.pdf');
    page.type('title-input', '  Joins ');
    page.submit('rename-form');
    const renamed = { id: 'n1', title: 'Joins' };
    expect(page.reply('PATCH', '/notes/n1', renamed).request.body).toEqual({ title: 'Joins' });
    expect(close).toHaveBeenCalledWith(renamed);
  });

  it('refuses an empty title, and stays open when saving fails', () => {
    const page = render();
    page.type('title-input', ' ');
    page.submit('rename-form');
    expect(page.text()).toContain('Enter a title.');
    page.type('title-input', 'Joins');
    page.submit('rename-form');
    page.reply('PATCH', '/notes/n1', null, 500);
    expect(page.text('rename-error')).toContain("Couldn't rename");
    expect(close).not.toHaveBeenCalled();
  });
});
