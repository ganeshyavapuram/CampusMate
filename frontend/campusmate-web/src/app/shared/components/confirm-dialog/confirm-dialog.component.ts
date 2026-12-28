import { Component, computed, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';

export interface ConfirmDialogData {
  title: string;
  /** Each entry is shown as its own paragraph. */
  message: string[];
  confirmLabel: string;
  /** For actions that can't be undone: the button works only after this word is typed exactly. */
  typeToConfirm?: string;
}

/** A yes/no dialog. Closes with true when confirmed, and with false or undefined otherwise. */
@Component({
  selector: 'app-confirm-dialog',
  imports: [MatDialogModule, MatButtonModule, MatFormFieldModule, MatInputModule],
  template: `
    <h2 mat-dialog-title>{{ data.title }}</h2>
    <mat-dialog-content>
      @for (line of data.message; track $index) {
        <p>{{ line }}</p>
      }
      @if (data.typeToConfirm) {
        <mat-form-field appearance="outline" class="word">
          <mat-label>Type {{ data.typeToConfirm }} to confirm</mat-label>
          <input
            matInput
            #word
            autocomplete="off"
            autocapitalize="off"
            spellcheck="false"
            (input)="typed.set(word.value)"
            data-testid="confirm-word"
          />
        </mat-form-field>
      }
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button mat-button type="button" [mat-dialog-close]="false" cdkFocusInitial>Cancel</button>
      <button
        mat-flat-button
        class="confirm-danger"
        type="button"
        [disabled]="!canConfirm()"
        [mat-dialog-close]="true"
        data-testid="confirm"
      >
        {{ data.confirmLabel }}
      </button>
    </mat-dialog-actions>
  `,
  styles: `
    .word {
      width: 100%;
    }

    .confirm-danger:enabled {
      --mat-button-filled-container-color: var(--mat-sys-error, #ba1a1a);
      --mat-button-filled-label-text-color: var(--mat-sys-on-error, #fff);
    }
  `,
})
export class ConfirmDialogComponent {
  protected readonly data = inject<ConfirmDialogData>(MAT_DIALOG_DATA);
  protected readonly typed = signal('');
  protected readonly canConfirm = computed(
    () => !this.data.typeToConfirm || this.typed() === this.data.typeToConfirm,
  );
}
