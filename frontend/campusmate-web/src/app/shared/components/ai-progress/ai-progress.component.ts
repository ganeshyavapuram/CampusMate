import { Component, ElementRef, afterNextRender, input, viewChildren } from '@angular/core';

import { play } from '../../utils/motion';

/**
 * Shown while the AI works, which can take up to a minute (US-016): three lines of text being marked with a
 * highlighter, again and again. With reduced motion the lines stay still and the text says what is happening.
 */
@Component({
  selector: 'app-ai-progress',
  template: `
    <div class="state" role="status" data-testid="ai-progress">
      <div class="paper" aria-hidden="true">
        @for (line of [100, 80, 60]; track line) {
          <span class="line" [style.width.%]="line"><span #mark class="mark"></span></span>
        }
      </div>
      <p>{{ label() }}</p>
      <p>This can take up to a minute.</p>
    </div>
  `,
  styles: `
    .paper {
      display: grid;
      gap: 0.5rem;
      width: 6rem;
      padding: 1rem;
      border: 1px solid var(--mat-sys-outline-variant);
      border-radius: var(--cm-radius);
      background: var(--mat-sys-surface);
    }

    .line {
      height: 0.625rem;
      border-radius: var(--cm-radius-pill);
      background: var(--mat-sys-surface-container-high);
      overflow: hidden;
    }

    .mark {
      display: block;
      height: 100%;
      background: var(--mat-sys-primary);
      transform-origin: left;
    }
  `,
})
export class AiProgressComponent {
  readonly label = input.required<string>();
  private readonly marks = viewChildren<ElementRef<HTMLElement>>('mark');

  constructor() {
    afterNextRender(() =>
      this.marks().forEach((mark, i) => {
        const start = i * 0.2;
        void play(
          mark.nativeElement,
          { transform: ['scaleX(0)', 'scaleX(1)', 'scaleX(1)', 'scaleX(0)'] },
          { duration: 1.8, delay: start, repeat: Infinity },
        );
      }),
    );
  }
}
