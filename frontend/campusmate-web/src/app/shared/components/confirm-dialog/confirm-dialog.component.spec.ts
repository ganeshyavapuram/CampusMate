import { MAT_DIALOG_DATA } from '@angular/material/dialog';

import { PageHarness } from '../../testing/page-harness';
import { ConfirmDialogComponent, ConfirmDialogData } from './confirm-dialog.component';

describe('ConfirmDialogComponent', () => {
  function render(typeToConfirm?: string): PageHarness<ConfirmDialogComponent> {
    const data: ConfirmDialogData = { title: 'Sure?', message: ['One', 'Two'], confirmLabel: 'Yes', typeToConfirm };
    return new PageHarness(ConfirmDialogComponent, { providers: [{ provide: MAT_DIALOG_DATA, useValue: data }] });
  }

  it('can be confirmed straight away without a word to type', () => {
    const page = render();
    expect(page.get<HTMLButtonElement>('confirm').disabled).toBe(false);
    expect(page.all('confirm-word').length).toBe(0);
  });

  it('stays disabled until exactly the word is typed', () => {
    const page = render('DELETE');
    const button = page.get<HTMLButtonElement>('confirm');
    expect(button.disabled).toBe(true);
    for (const wrong of ['delete', 'DELET', 'DELETE ']) {
      page.type('confirm-word', wrong);
      expect(button.disabled).toBe(true);
    }
    page.type('confirm-word', 'DELETE');
    expect(button.disabled).toBe(false);
  });
});
