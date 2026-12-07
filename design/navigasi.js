const navIcons = {
  Beranda: '<path d="m3 10 9-7 9 7v10H3Z M9 20v-7h6v7"/>',
  Project: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 5V3h8v2M3 10h18"/>',
  Kalender: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 11h18m-13 5h3"/>',
  Pekerja: '<circle cx="9" cy="8" r="3"/><path d="M3 21v-3a6 6 0 0 1 12 0v3m1-15a3 3 0 0 1 0 6m3 9v-3a6 6 0 0 0-2-4"/>',
  Rekap: '<path d="M4 3h16v18H4Zm4 5h8m-8 4h8m-8 4h5"/>',
  Riwayat: '<path d="M3 12a9 9 0 1 0 3-7M3 3v5h5m4-1v6l4 2"/>',
  Lainnya: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
};

const navMotion = matchMedia('(prefers-reduced-motion: reduce)');

function swapPage(update) {
  if (navMotion.matches) {
    update();
    return;
  }
  if (document.startViewTransition) {
    const transition = document.startViewTransition(update);
    transition.ready.then(animateSummary, () => {});
    return;
  }
  update();
  animateSummary();
  fadeInContent(document.querySelector('#auth:not([hidden]) .auth-card, #main'));
}

function summaryCount(value, prefix = '') {
  const formatted = prefix + value.toLocaleString('id-ID');
  return value > 0 ? `<span class="summary-count" data-count="${value}" data-prefix="${prefix}">
    <span>${formatted}</span><span class="count-current" aria-hidden="true"></span>
  </span>` : formatted;
}

function animateSummary() {
  if (navMotion.matches) return;
  const formatter = new Intl.NumberFormat('id-ID');
  const counts = [...document.querySelectorAll('main .summary-count:not(.counting)')].map(element => {
    const current = element.querySelector('.count-current');
    const { count, prefix } = element.dataset;
    current.textContent = prefix + '0';
    element.classList.add('counting');
    return { element, current, value: Number(count), prefix };
  });
  if (!counts.length) return;

  let start;
  function tick(now) {
    start ??= now + 110;
    const progress = Math.min(1, Math.max(0, (now - start) / 750));
    const finished = progress === 1 || navMotion.matches;
    const eased = 1 - (1 - progress) ** 2;
    let running = false;
    for (const { element, current, value, prefix } of counts) {
      if (!element.isConnected) continue;
      if (finished) {
        element.classList.remove('counting');
        current.textContent = '';
      } else {
        const amount = prefix + formatter.format(Math.round(value * eased));
        if (current.textContent !== amount) current.textContent = amount;
        running = true;
      }
    }
    if (running) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function fadeInContent(content) {
  if (!content || navMotion.matches) return;
  content.getAnimations().filter(animation => animation.id === 'nav-content').forEach(animation => animation.cancel());
  content.animate([
    { opacity: .45, filter: 'blur(4px)', transform: 'translateY(5px)' },
    { opacity: 1, filter: 'blur(0)', transform: 'translateY(0)' },
  ], { duration: 220, easing: 'ease-out', id: 'nav-content' });
}

function paintNavigation(nav, items, current) {
  const previousButton = nav.querySelector('[aria-current]');
  const previous = previousButton?.dataset.nav ?? new URLSearchParams(location.search).get('dari');
  const running = nav.querySelector('.moving-indicator');
  const runningClip = running ? getComputedStyle(running).clipPath : '';
  if (nav.dataset.items !== items.join(',')) {
    nav.dataset.items = items.join(',');
    nav.innerHTML = items.map(name => `<button data-nav="${name}"><span class="nav-label"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${navIcons[name]}</svg>${name}</span></button>`).join('');
  }
  const buttons = [...nav.querySelectorAll('button')];
  const next = buttons.find(button => button.dataset.nav === current);
  const prior = buttons.find(button => button.dataset.nav === previous)
    ?? buttons.find(button => button.dataset.nav === 'Lainnya' && ['Pekerja', 'Rekap'].includes(previous));
  if (next === nav.querySelector('[aria-current]')) return;
  running?.getAnimations().forEach(animation => animation.cancel());
  running?.remove();
  nav.classList.remove('nav-in-motion');
  buttons.forEach(button => {
    button.removeAttribute('aria-current');
  });
  next?.setAttribute('aria-current', 'page');
  if (!next || !nav.clientWidth || navMotion.matches || previous === current) return;
  if (!prior || prior === next) return;

  const bounds = nav.getBoundingClientRect();
  const origin = { x: bounds.left + nav.clientLeft, y: bounds.top + nav.clientTop };
  const from = prior.getBoundingClientRect();
  const to = next.getBoundingClientRect();
  const horizontal = nav.id === 'mobile-nav';
  const axisStart = horizontal ? 'left' : 'top';
  const axisEnd = horizontal ? 'right' : 'bottom';
  const trailingEdge = to[axisStart] >= from[axisStart] ? axisStart : axisEnd;
  const indicator = document.createElement('span');
  indicator.className = 'moving-indicator';
  indicator.setAttribute('aria-hidden', 'true');
  // Clip dark copies of the labels to the capsule so each label stays legible as it passes.
  for (const button of buttons) {
    const rect = button.getBoundingClientRect();
    const label = button.querySelector('.nav-label').cloneNode(true);
    Object.assign(label.style, {
      position: 'absolute',
      left: `${rect.left - origin.x}px`,
      top: `${rect.top - origin.y}px`,
      width: `${rect.width}px`,
      height: `${rect.height}px`,
      padding: getComputedStyle(button).padding,
    });
    indicator.append(label);
  }
  nav.prepend(indicator);
  nav.classList.add('nav-in-motion');
  const indicatorBounds = indicator.getBoundingClientRect();
  const localClip = rect => `inset(${rect.top - indicatorBounds.top}px ${indicatorBounds.right - rect.right}px ${indicatorBounds.bottom - rect.bottom}px ${rect.left - indicatorBounds.left}px round 24px)`;
  // The fixed overlay covers the menu. Only its clip moves.
  const start = runningClip && runningClip !== 'none' ? runningClip : localClip(from);
  const middle = { left: to.left, top: to.top, right: to.right, bottom: to.bottom };
  middle[trailingEdge] = from[trailingEdge] + (to[trailingEdge] - from[trailingEdge]) * .33;
  const final = localClip(to);
  const animation = indicator.animate([
    { clipPath: start, easing: 'cubic-bezier(.2,.8,.24,1)' },
    { clipPath: localClip(middle), offset: 180 / 280, easing: 'ease-out' },
    { clipPath: final },
  ], { duration: 280, fill: 'both' });
  animation.onfinish = () => {
    if (!indicator.isConnected) return;
    indicator.remove();
    nav.classList.remove('nav-in-motion');
  };
}
