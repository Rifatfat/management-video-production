const calendarSwitch = document.querySelector('.calendar-switch[data-mode=""]');
if (calendarSwitch) {
  const desktop = matchMedia("(min-width: 900px)");
  function markCurrentView() {
    const active = desktop.matches ? "bulan" : "agenda";
    for (const link of calendarSwitch.querySelectorAll("[data-view]")) {
      if (link.dataset.view === active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
  }
  markCurrentView();
  desktop.addEventListener("change", markCurrentView);
}

const monthGrid = document.querySelector(".calendar-grid");
if (monthGrid) {
  bindDatePreview(monthGrid, document.querySelector("#date-preview"), (date, body) => {
    const agenda = date.closest("[data-preview-cell]").querySelector("template");
    if (agenda) {
      body.replaceChildren(agenda.content.cloneNode(true));
    } else {
      const empty = document.createElement("p");
      empty.textContent = "Belum ada kegiatan atau deadline.";
      body.replaceChildren(empty);
    }
  });
}
