import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { AuthService } from '../../../core/auth/auth.service';
import { Profile } from '../../../core/user/user.service';
import { PageHarness } from '../../../shared/testing/page-harness';
import { AccountSettingsComponent } from './account-settings.component';

const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const profile: Profile = { name: 'Priya', email: 'priya@example.com', daily_study_hours: 2, time_zone: zone };

describe('AccountSettingsComponent', () => {
  const signOut = vi.fn(() => Promise.resolve());
  beforeEach(() => signOut.mockClear());

  function render(loaded = profile): PageHarness<AccountSettingsComponent> {
    return new PageHarness(AccountSettingsComponent, {
      inputs: { profile: loaded },
      providers: [{ provide: AuthService, useValue: { signOut } }],
    });
  }

  it('saves a new name', () => {
    const page = render();
    const saved = vi.fn();
    page.fixture.componentInstance.saved.subscribe(saved);
    expect(page.get<HTMLInputElement>('name-input').value).toBe('Priya');
    page.type('name-input', '  Priya S ');
    page.submit('name-form');
    const changed = { ...profile, name: 'Priya S' };
    expect(page.reply('PATCH', '/users/me', changed).request.body).toEqual({ name: 'Priya S' });
    expect(saved).toHaveBeenCalledWith(changed);
    expect(page.messages).toEqual(['Name saved.']);
  });

  it('refuses an empty name with a message', () => {
    const page = render();
    page.type('name-input', '   ');
    page.submit('name-form');
    expect(page.text()).toContain('Enter a name.');
    page.expectNoRequests();
  });

  it("offers this device's time zone only when another one is saved", () => {
    expect(render().all('use-device-zone').length).toBe(0);
    TestBed.resetTestingModule();
    const page = render({ ...profile, time_zone: 'Pacific/Chatham' });
    page.click('use-device-zone');
    expect(page.reply('PATCH', '/users/me', profile).request.body).toEqual({ time_zone: zone });
  });

  it('lists everything that is removed and asks for DELETE; cancelling does nothing', () => {
    const page = render();
    page.dialogResult = false;
    page.click('delete-account');
    const dialog = JSON.stringify(page.dialogs);
    for (const kind of ['subjects', 'assignments', 'study sessions', 'notes', 'quiz attempts', 'attendance', 'rewards']) {
      expect(dialog).toContain(kind);
    }
    expect(dialog).toContain('"typeToConfirm":"DELETE"');
    page.expectNoRequests();
  });

  it('deletes the account, signs out and goes to the login page', async () => {
    const page = render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    page.click('delete-account');
    page.reply('DELETE', '/users/me', null, 204);
    await vi.waitFor(() => expect(page.messages).toEqual(['Your account has been deleted.']));
    expect(signOut).toHaveBeenCalledOnce();
    expect(navigate).toHaveBeenCalledWith(['/login'], { replaceUrl: true });
  });

  it('stays signed in when deleting fails', () => {
    const page = render();
    page.click('delete-account');
    page.reply('DELETE', '/users/me', null, 500);
    expect(signOut).not.toHaveBeenCalled();
    expect(page.messages[0]).toContain("Couldn't delete your account");
  });
});
