import { play } from './motion';

const animate = vi.hoisted(() => vi.fn());
vi.mock('motion/mini', () => ({ animate }));

describe('play', () => {
  const original = Element.prototype.animate;
  beforeEach(() => {
    animate.mockClear();
    Element.prototype.animate = vi.fn();
  });
  afterEach(() => {
    Element.prototype.animate = original;
    vi.unstubAllGlobals();
  });

  it.each([
    [false, 1],
    [true, 0],
  ])('when reduced motion is %s, animates %s times', async (matches, times) => {
    vi.stubGlobal('matchMedia', () => ({ matches }));
    await play(document.body, { opacity: [0, 1] }, { duration: 0.2 });
    expect(animate).toHaveBeenCalledTimes(times);
  });
});
