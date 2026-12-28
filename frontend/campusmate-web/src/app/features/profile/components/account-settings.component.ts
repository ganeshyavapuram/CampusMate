import { Component, OnInit, inject, input, output, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Router } from '@angular/router';

import { AuthService } from '../../../core/auth/auth.service';
import { Profile, ProfileChanges, UserService } from '../../../core/user/user.service';
import {
  ConfirmDialogComponent,
  ConfirmDialogData,
} from '../../../shared/components/confirm-dialog/confirm-dialog.component';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { requiredText } from '../../../shared/utils/validators';

const NAME_MAX = 100;

/** Changes the display name and time zone, and deletes the account (US-003). */
@Component({
  selector: 'app-account-settings',
  imports: [ReactiveFormsModule, MatButtonModule, MatCardModule, MatFormFieldModule, MatInputModule],
  template: `
    <mat-card appearance="outlined" class="form-card">
      <mat-card-content>
        <h2 class="section-title">Your details</h2>
        <form [formGroup]="form" (ngSubmit)="saveName()" novalidate data-testid="name-form">
          <mat-form-field appearance="outline" class="name">
            <mat-label>Display name</mat-label>
            <input matInput formControlName="name" autocomplete="name" data-testid="name-input" />
            @if (form.controls.name.hasError('required')) {
              <mat-error>Enter a name.</mat-error>
            } @else {
              <mat-error>Use {{ nameMax }} characters or fewer.</mat-error>
            }
          </mat-form-field>
          @if (error()) {
            <p class="form-error" role="alert" data-testid="save-error">{{ error() }}</p>
          }
          <button mat-flat-button type="submit" [disabled]="saving()" data-testid="save-name">Save name</button>
        </form>

        <p class="zone" data-testid="time-zone">
          Your days start at midnight in <strong>{{ profile().time_zone }}</strong
          >.
        </p>
        @if (deviceZone && deviceZone !== profile().time_zone) {
          <button
            mat-stroked-button
            type="button"
            [disabled]="saving()"
            (click)="save({ time_zone: deviceZone }, 'Time zone saved.')"
            data-testid="use-device-zone"
          >
            Use {{ deviceZone }}
          </button>
        }
      </mat-card-content>
    </mat-card>

    <mat-card appearance="outlined" class="form-card">
      <mat-card-content>
        <h2 class="section-title">Delete account</h2>
        <p>Permanently removes your account and everything you saved in CampusMate.</p>
        <button
          mat-stroked-button
          type="button"
          [disabled]="deleting()"
          (click)="confirmDelete()"
          data-testid="delete-account"
        >
          {{ deleting() ? 'Deleting…' : 'Delete account' }}
        </button>
      </mat-card-content>
    </mat-card>
  `,
  styles: `
    .name {
      display: block;
      max-width: 400px;
    }

    .zone {
      margin: 1.5rem 0 0.5rem;
    }
  `,
})
export class AccountSettingsComponent implements OnInit {
  private readonly userService = inject(UserService);
  private readonly authService = inject(AuthService);
  private readonly dialog = inject(MatDialog);
  private readonly snackBar = inject(MatSnackBar);
  private readonly router = inject(Router);

  readonly profile = input.required<Profile>();
  readonly saved = output<Profile>();

  protected readonly nameMax = NAME_MAX;
  protected readonly deviceZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  protected readonly form = new FormGroup({
    name: new FormControl('', { nonNullable: true, validators: [requiredText(NAME_MAX)] }),
  });
  protected readonly saving = signal(false);
  protected readonly deleting = signal(false);
  protected readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.form.setValue({ name: this.profile().name });
  }

  protected saveName(): void {
    this.form.markAllAsTouched();
    if (this.form.valid) this.save({ name: this.form.controls.name.value.trim() }, 'Name saved.');
  }

  protected save(changes: ProfileChanges, message: string): void {
    this.saving.set(true);
    this.error.set(null);
    this.userService.update(changes).subscribe({
      next: (profile) => {
        this.saving.set(false);
        this.saved.emit(profile);
        this.snackBar.open(message, undefined, { duration: 3000 });
      },
      error: (error) => {
        this.saving.set(false);
        this.error.set(apiErrorMessage(error, "Couldn't save your details. Please try again."));
      },
    });
  }

  protected confirmDelete(): void {
    const data: ConfirmDialogData = {
      title: 'Delete your account?',
      message: [
        'All your subjects, timetable, assignments, study sessions, notes, quiz attempts, attendance and rewards ' +
          'will be permanently removed.',
        "This can't be undone.",
      ],
      confirmLabel: 'Delete account',
      typeToConfirm: 'DELETE',
    };
    this.dialog
      .open(ConfirmDialogComponent, { data, width: '480px' })
      .afterClosed()
      .subscribe((confirmed) => {
        if (confirmed === true) this.deleteAccount();
      });
  }

  private deleteAccount(): void {
    this.deleting.set(true);
    this.userService.deleteAccount().subscribe({
      next: () => void this.leave(),
      error: (error) => {
        this.deleting.set(false);
        this.snackBar.open(apiErrorMessage(error, "Couldn't delete your account. Please try again."), 'OK', {
          duration: 6000,
        });
      },
    });
  }

  private async leave(): Promise<void> {
    await this.authService.signOut();
    await this.router.navigate(['/login'], { replaceUrl: true });
    this.snackBar.open('Your account has been deleted.', undefined, { duration: 5000 });
  }
}
