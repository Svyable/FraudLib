// SPDX-License-Identifier: 0BSD
// Native horizontal scrolling with optional accessible navigation. No autoplay.
(() => {
  const region = document.getElementById('findings-carousel');
  if (!region) return;
  const track = region.querySelector('.findings-track');
  const cards = [...track.querySelectorAll('.finding-card')];
  const controls = region.querySelector('.findings-controls');
  const prev = controls.querySelector('[data-finding-prev]');
  const next = controls.querySelector('[data-finding-next]');
  const status = region.querySelector('#findings-position');
  if (!cards.length) return;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const epsilon = 3;
  let updateTimer;
  const max = () => Math.max(0, track.scrollWidth - track.clientWidth);
  const offset = card => card.getBoundingClientRect().left - track.getBoundingClientRect().left + track.scrollLeft;
  const visible = () => {
    const box = track.getBoundingClientRect();
    return cards.map((card, i) => {
      const rect = card.getBoundingClientRect();
      const width = Math.max(0, Math.min(box.right, rect.right) - Math.max(box.left, rect.left));
      return width >= rect.width * .5 ? i : -1;
    }).filter(i => i >= 0);
  };
  const update = () => {
    const atStart = track.scrollLeft <= epsilon;
    const atEnd = track.scrollLeft >= max() - epsilon;
    // Keep a focused endpoint control in the tab order rather than dropping focus.
    prev.setAttribute('aria-disabled', String(atStart));
    next.setAttribute('aria-disabled', String(atEnd));
    const shown = visible();
    if (shown.length) {
      const first = shown[0] + 1, last = shown[shown.length - 1] + 1;
      const text = 'Showing ' + (first === last ? first : first + '–' + last) + ' of ' + cards.length;
      if (text !== status.textContent) status.textContent = text;
    }
  };
  const scrollTo = (left) => track.scrollTo({left: Math.min(max(), Math.max(0, left)), behavior: motion.matches ? 'auto' : 'smooth'});
  const move = direction => {
    const here = track.scrollLeft;
    if ((direction > 0 && here >= max() - epsilon) || (direction < 0 && here <= epsilon)) return;
    if (direction > 0) {
      const card = cards.find(c => offset(c) > here + epsilon);
      scrollTo(card ? offset(card) : max());
    } else {
      const card = [...cards].reverse().find(c => offset(c) < here - epsilon);
      scrollTo(card ? offset(card) : 0);
    }
  };
  const activate = (button, direction) => {
    if (button.getAttribute('aria-disabled') !== 'true') move(direction);
  };
  prev.addEventListener('click', () => activate(prev, -1));
  next.addEventListener('click', () => activate(next, 1));
  track.addEventListener('keydown', event => {
    if (event.target !== track || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'ArrowRight') { event.preventDefault(); move(1); }
    else if (event.key === 'ArrowLeft') { event.preventDefault(); move(-1); }
    else if (event.key === 'Home') { event.preventDefault(); scrollTo(0); }
    else if (event.key === 'End') { event.preventDefault(); scrollTo(max()); }
  });
  track.addEventListener('scroll', () => {
    clearTimeout(updateTimer);
    updateTimer = setTimeout(update, 110);
  }, {passive:true});
  window.addEventListener('resize', update, {passive:true});
  controls.hidden = false;
  update();
})();
