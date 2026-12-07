const homeMotion = matchMedia("(prefers-reduced-motion: reduce)");

// Keep the server-rendered amount in the layout and accessible during the count.
function animateSummary() {
  if (homeMotion.matches) return;
  const formatter = new Intl.NumberFormat("id-ID");
  const counts = [...document.querySelectorAll(".summary-count")].map(element => {
    const current = element.querySelector(".count-current");
    const { count, prefix } = element.dataset;
    current.textContent = prefix + "0";
    element.classList.add("counting");
    return { element, current, value: BigInt(count), prefix };
  });
  if (!counts.length) return;

  let start;
  function tick(now) {
    start ??= now + 110;
    const progress = Math.min(1, Math.max(0, (now - start) / 750));
    const finished = progress === 1 || homeMotion.matches;
    const eased = BigInt(Math.round((1 - (1 - progress) ** 2) * 10000));
    for (const { element, current, value, prefix } of counts) {
      if (finished) {
        element.classList.remove("counting");
        current.textContent = "";
      } else {
        current.textContent = prefix + formatter.format((value * eased + 5000n) / 10000n);
      }
    }
    if (!finished) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

animateSummary();
