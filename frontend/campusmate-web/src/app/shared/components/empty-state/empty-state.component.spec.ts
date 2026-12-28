import { Component } from '@angular/core';

import { PageHarness } from '../../testing/page-harness';
import { EmptyStateComponent } from './empty-state.component';

@Component({
  imports: [EmptyStateComponent],
  template: `<app-empty-state icon="assignment" data-testid="empty">Nothing here</app-empty-state>`,
})
class HostComponent {}

describe('EmptyStateComponent', () => {
  it('shows an icon whose name is not part of the text', () => {
    const page = new PageHarness(HostComponent);
    expect(page.text('empty')).toBe('Nothing here');
    expect(page.element.querySelector('mat-icon')?.getAttribute('fontIcon')).toBe('assignment');
  });
});
