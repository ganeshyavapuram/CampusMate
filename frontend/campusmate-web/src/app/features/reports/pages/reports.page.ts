import { Component, OnInit, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatTabsModule } from '@angular/material/tabs';
import { RouterLink } from '@angular/router';
import { EMPTY, Subject as Stream, catchError, switchMap } from 'rxjs';

import { EmptyStateComponent } from '../../../shared/components/empty-state/empty-state.component';
import { LoadStateComponent } from '../../../shared/components/load-state/load-state.component';
import { WeekNavComponent } from '../../../shared/components/week-nav/week-nav.component';
import { Subject } from '../../../shared/models/subject.model';
import { SubjectsService } from '../../../shared/services/subjects.service';
import { apiErrorMessage } from '../../../shared/utils/api-error';
import { dateKey, mondayOf } from '../../../shared/utils/dates';
import { ReportTable } from '../models/reports.model';
import { ReportFilter, ReportName, ReportsService } from '../services/reports.service';

/** The four reports, one per tab. The tab is in the address, /reports/:name (US-039 to US-042). */
@Component({
  selector: 'app-reports-page',
  imports: [
    RouterLink,
    MatButtonModule,
    MatFormFieldModule,
    MatIconModule,
    MatSelectModule,
    MatTabsModule,
    LoadStateComponent,
    WeekNavComponent,
    EmptyStateComponent,
  ],
  templateUrl: './reports.page.html',
  styleUrl: './reports.page.css',
})
export class ReportsPage implements OnInit {
  private readonly reports = inject(ReportsService);
  private readonly subjectsService = inject(SubjectsService);
  private readonly snackBar = inject(MatSnackBar);
  private readonly requested = new Stream<void>();

  /** From the address. */
  readonly name = input.required<ReportName>();

  protected readonly tabs: { name: ReportName; label: string; title: string }[] = [
    { name: 'weekly', label: 'Weekly', title: 'Weekly productivity' },
    { name: 'attendance', label: 'Attendance', title: 'Attendance' },
    { name: 'assignments', label: 'Assignments', title: 'Assignment status' },
    { name: 'notes', label: 'Notes', title: 'Notes and summaries' },
  ];
  protected readonly title = computed(() => this.tabs.find((tab) => tab.name === this.name())?.title ?? '');
  protected readonly hasSubjectFilter = computed(() => this.name() === 'assignments' || this.name() === 'notes');

  protected readonly monday = signal(mondayOf(new Date()));
  protected readonly subjectId = signal('');
  protected readonly subjects = signal<Subject[]>([]);
  protected readonly table = signal<ReportTable | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly downloading = signal(false);

  constructor() {
    // switchMap drops the reply for a tab, week or subject the student has already left.
    this.requested
      .pipe(
        switchMap(() =>
          this.reports.table(this.name(), this.filter()).pipe(
            catchError((error) => {
              this.loadError.set(apiErrorMessage(error, "Couldn't load the report. Please try again."));
              return EMPTY;
            }),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((table) => this.table.set(table));

    // The same page stays open when only the tab changes.
    effect(() => {
      this.name();
      untracked(() => this.load());
    });
  }

  ngOnInit(): void {
    // Only for the filter: without them the reports still show every subject.
    this.subjectsService.list().subscribe({
      next: (subjects) => this.subjects.set(subjects),
      error: () => undefined,
    });
  }

  protected load(): void {
    this.table.set(null);
    this.loadError.set(null);
    this.requested.next();
  }

  protected showWeek(monday: Date): void {
    this.monday.set(monday);
    this.load();
  }

  protected showSubject(id: string): void {
    this.subjectId.set(id);
    this.load();
  }

  protected print(): void {
    window.print();
  }

  protected download(): void {
    this.downloading.set(true);
    const file = [this.name(), 'report', ...(this.name() === 'weekly' ? [dateKey(this.monday())] : [])].join('-');
    this.reports.csv(this.name(), this.filter()).subscribe({
      next: (blob) => {
        this.downloading.set(false);
        saveAs(blob, `${file}.csv`);
      },
      error: () => {
        this.downloading.set(false);
        this.snackBar.open("Couldn't download the report. Please try again.", 'OK', { duration: 6000 });
      },
    });
  }

  private filter(): ReportFilter {
    if (this.name() === 'weekly') return { week_start: dateKey(this.monday()) };
    return this.hasSubjectFilter() && this.subjectId() ? { subject_id: this.subjectId() } : {};
  }
}

function saveAs(blob: Blob, name: string): void {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  // Freed a little later: some browsers start reading the file only after the click has been handled.
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}
