import { Component, ElementRef, input, output, signal, viewChild } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';

import { Subject } from '../../../shared/models/subject.model';

const MAX_MB = 10;
const TYPES = ['.pdf', '.txt'];

export interface Upload {
  subjectId: string;
  file: File;
}

/** Chooses a subject and a file. The back end checks the file again, including its content (US-023). */
@Component({
  selector: 'app-upload-form',
  imports: [ReactiveFormsModule, MatButtonModule, MatFormFieldModule, MatIconModule, MatSelectModule],
  template: `
    <form [formGroup]="form" (ngSubmit)="submit()" novalidate data-testid="upload-form">
      <mat-form-field appearance="outline" class="subject">
        <mat-label>Subject</mat-label>
        <mat-select formControlName="subject" data-testid="subject-select">
          @for (option of subjects(); track option.id) {
            <mat-option [value]="option.id">{{ option.name }}</mat-option>
          }
        </mat-select>
        <mat-error>Choose a subject.</mat-error>
      </mat-form-field>

      <div class="file">
        <button mat-stroked-button type="button" (click)="picker.click()" aria-describedby="file-rules">
          <mat-icon>attach_file</mat-icon>
          Choose file
        </button>
        <span data-testid="file-name">{{ file()?.name ?? 'No file chosen' }}</span>
        <input #picker type="file" [accept]="accept" hidden (change)="choose(picker.files)" data-testid="file-input" />
      </div>
      <p id="file-rules" class="muted">PDF or text files, up to 10 MB</p>
      <p class="muted" data-testid="ai-notice">Your notes are processed by an external AI service.</p>

      @if (fileError()) {
        <p class="form-error" role="alert" data-testid="file-error">{{ fileError() }}</p>
      }
      <div class="form-actions">
        <button mat-flat-button type="submit" [disabled]="busy()" data-testid="upload">
          {{ busy() ? 'Uploading…' : 'Upload note' }}
        </button>
      </div>
    </form>
  `,
  styles: `
    .subject {
      width: min(100%, 320px);
    }

    .file {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.75rem;
      overflow-wrap: anywhere;
    }

    .muted {
      margin: 0.5rem 0 0;
    }
  `,
})
export class UploadFormComponent {
  readonly subjects = input.required<Subject[]>();
  readonly busy = input(false);
  readonly upload = output<Upload>();

  protected readonly accept = TYPES.join(',');
  protected readonly form = new FormGroup({
    subject: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
  });
  protected readonly file = signal<File | null>(null);
  protected readonly fileError = signal<string | null>(null);
  private readonly picker = viewChild.required<ElementRef<HTMLInputElement>>('picker');

  protected choose(files: FileList | null): void {
    const file = files?.[0];
    if (!file) return; // the file window was closed without choosing one
    this.file.set(file);
    this.fileError.set(problemWith(file));
  }

  protected submit(): void {
    this.form.markAllAsTouched();
    const file = this.file();
    this.fileError.set(file ? problemWith(file) : 'Choose a file.');
    if (!file || this.fileError() || this.form.invalid) return;
    this.upload.emit({ subjectId: this.form.controls.subject.value, file });
  }

  /** Clears the file but keeps the subject, for uploading several notes in a row. */
  clearFile(): void {
    this.file.set(null);
    this.picker().nativeElement.value = '';
  }
}

function problemWith(file: File): string | null {
  if (!TYPES.some((type) => file.name.toLowerCase().endsWith(type))) {
    return 'This type of file is not supported. Choose a PDF or a .txt file.';
  }
  if (file.size > MAX_MB * 1024 * 1024) return `This file is too big. The limit is ${MAX_MB} MB.`;
  return file.size === 0 ? 'This file is empty.' : null;
}
