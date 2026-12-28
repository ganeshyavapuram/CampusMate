import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, TestRequest, provideHttpClientTesting } from '@angular/common/http/testing';
import { Provider, Type } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { provideRouter } from '@angular/router';
import { Subject, of } from 'rxjs';

import { environment } from '../../../environments/environment';

/** Renders a page for a unit test, with the API, dialogs and snack bar replaced by ones the test controls. */
export class PageHarness<T> {
  /** Every snack bar message shown so far. */
  readonly messages: string[] = [];
  /** Fires the button of the last snack bar. */
  readonly snackBarAction = new Subject<void>();
  private readonly recordMessage = (message: string) => {
    this.messages.push(message);
    return { onAction: () => this.snackBarAction };
  };
  /** The data of every dialog opened so far. */
  readonly dialogs: unknown[] = [];
  /** What the next dialogs close with: true confirms. */
  dialogResult: unknown = true;

  readonly fixture: ComponentFixture<T>;
  readonly http: HttpTestingController;

  constructor(component: Type<T>, options: { providers?: Provider[]; inputs?: Record<string, unknown> } = {}) {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: MatSnackBar, useValue: { open: this.recordMessage } },
        {
          provide: MatDialog,
          useValue: {
            open: (_: unknown, config?: { data?: unknown }) => {
              this.dialogs.push(config?.data);
              return { afterClosed: () => of(this.dialogResult) };
            },
          },
        },
        ...(options.providers ?? []),
      ],
    });
    this.http = TestBed.inject(HttpTestingController);
    this.fixture = TestBed.createComponent(component);
    for (const [name, value] of Object.entries(options.inputs ?? {})) this.fixture.componentRef.setInput(name, value);
    this.fixture.detectChanges();
  }

  get element(): HTMLElement {
    return this.fixture.nativeElement;
  }

  /** The visible text, with runs of white space made single spaces. */
  text(testId?: string): string {
    const element = testId ? this.get(testId) : this.element;
    return (element.textContent ?? '').replace(/\s+/g, ' ').trim();
  }

  all<E extends HTMLElement = HTMLElement>(testId: string): E[] {
    return [...this.element.querySelectorAll<E>(`[data-testid="${testId}"]`)];
  }

  get<E extends HTMLElement = HTMLElement>(testId: string, index = 0): E {
    const found = this.all<E>(testId)[index];
    if (!found) throw new Error(`No [data-testid="${testId}"] number ${index}. Page text: ${this.text()}`);
    return found;
  }

  click(testId: string, index = 0): void {
    const element = this.get(testId, index);
    // Material wraps the real control: a checkbox or switch reacts to the input or button inside it.
    (element.querySelector<HTMLElement>('input, button[role="switch"]') ?? element).click();
    this.fixture.detectChanges();
  }

  type(testId: string, value: string): void {
    const field = this.get<HTMLInputElement>(testId);
    field.value = value;
    field.dispatchEvent(new Event('input'));
    field.dispatchEvent(new Event('change'));
    this.fixture.detectChanges();
  }

  submit(testId: string): void {
    this.get(testId).dispatchEvent(new Event('submit'));
    this.fixture.detectChanges();
  }

  /** Answers the one waiting request to `path` (such as "/subjects"), and returns it for checks. */
  reply(method: string, path: string, body: unknown, status = 200): TestRequest {
    const url = environment.apiBaseUrl + path;
    const request = this.http.expectOne((r) => r.method === method && r.urlWithParams === url, `${method} ${path}`);
    if (status === 0) request.error(new ProgressEvent('error'));
    else request.flush(body as object, { status, statusText: String(status) });
    this.fixture.detectChanges();
    return request;
  }

  expectNoRequests(): void {
    this.http.verify();
  }
}
