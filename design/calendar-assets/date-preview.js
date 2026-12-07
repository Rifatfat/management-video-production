function bindDatePreview(grid, panel, renderDay) {
  if (!panel.showPopover) return;

  let trigger;
  let timer;

  function close() {
    clearTimeout(timer);
    if (!trigger) return;
    trigger.classList.remove("is-previewed");
    trigger.removeAttribute("aria-keyshortcuts");
    trigger = null;
    panel.hidePopover();
  }

  function position() {
    const anchor = trigger.closest("[data-preview-cell]").getBoundingClientRect();
    if (anchor.bottom <= 0 || anchor.top >= innerHeight) {
      close();
      return;
    }
    const left = Math.max(12, Math.min(anchor.left, innerWidth - panel.offsetWidth - 12));
    const top = anchor.bottom + panel.offsetHeight <= innerHeight - 12
      ? anchor.bottom
      : Math.max(12, Math.min(anchor.top - panel.offsetHeight, innerHeight - panel.offsetHeight - 12));
    panel.style.left = left + "px";
    panel.style.top = top + "px";
  }

  function show(next) {
    clearTimeout(timer);
    if (trigger === next) return;
    close();
    trigger = next;
    next.classList.add("is-previewed");
    next.setAttribute("aria-keyshortcuts", "ArrowDown");
    panel.querySelector("h2").textContent = next.dataset.previewDate;
    renderDay(next, panel.querySelector(".date-preview-body"));
    panel.showPopover();
    position();
  }

  function leave() {
    clearTimeout(timer);
    if (!panel.contains(document.activeElement)) timer = setTimeout(close, 150);
  }

  grid.addEventListener("keydown", event => {
    if (event.key !== "ArrowDown" || event.target !== trigger) return;
    const first = panel.querySelector("a, button");
    if (!first) return;
    event.preventDefault();
    first.focus();
  });

  grid.addEventListener("pointerover", event => {
    if (event.pointerType === "touch") return;
    const cell = event.target.closest("[data-preview-cell]");
    if (cell?.contains(event.relatedTarget)) return;
    const date = cell?.querySelector("[data-preview-date]");
    clearTimeout(timer);
    if (date === trigger) return;
    close();
    if (date) timer = setTimeout(() => show(date), 1000);
  });
  grid.addEventListener("pointerout", event => {
    const cell = event.target.closest("[data-preview-cell]");
    if (cell && !cell.contains(event.relatedTarget)) leave();
  });
  panel.addEventListener("pointerenter", () => clearTimeout(timer));
  panel.addEventListener("pointerleave", leave);
  grid.addEventListener("focusin", event => {
    if (event.target.matches("[data-preview-date]:focus-visible")) show(event.target);
    else close();
  });
  grid.addEventListener("focusout", event => {
    if (event.target === trigger && !panel.contains(event.relatedTarget)) close();
  });
  panel.addEventListener("focusout", event => {
    if (!panel.contains(event.relatedTarget) && event.relatedTarget !== trigger) close();
  });
  document.addEventListener("pointerdown", event => {
    if (!panel.contains(event.target)) close();
  });
  panel.addEventListener("click", event => {
    if (event.target.closest("a, button")) close();
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    if (trigger) {
      if (panel.contains(document.activeElement)) trigger.focus();
      event.preventDefault();
    }
    close();
  });
  window.addEventListener("resize", close);
  window.addEventListener("scroll", () => {
    if (trigger) position();
  }, {passive: true});
  return close;
}
