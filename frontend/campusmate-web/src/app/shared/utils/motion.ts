/** Moves elements with the "motion" library, which is loaded only when something is about to move. */
export async function play(
  elements: Element | Element[],
  keyframes: Record<string, (string | number)[]>,
  options: { duration: number; delay?: number; repeat?: number },
): Promise<void> {
  if (!canMove()) return;
  const { animate } = await import('motion/mini');
  animate(elements, keyframes, { ease: 'easeOut', ...options });
}

/** False when the device asks for reduced motion, and where animations don't exist, such as in unit tests. */
function canMove(): boolean {
  return (
    typeof Element.prototype.animate === 'function' &&
    !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}
