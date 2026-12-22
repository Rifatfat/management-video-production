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
const agendaSources = new Map([...document.querySelectorAll("li[data-agenda-url]")].map(row => [row.dataset.agendaUrl, row]));
if (monthGrid) {
  bindDatePreview(monthGrid, document.querySelector("#date-preview"), (date, body) => {
    const agenda = date.closest("[data-preview-cell]").querySelector("template");
    if (agenda) {
      if (agenda.content.querySelector("ul")) {
        body.replaceChildren(agenda.content.cloneNode(true));
        return;
      }
      const list = document.createElement("ul");
      list.className = "entries agenda-list";
      for (const ref of agenda.content.querySelectorAll("[data-agenda-url]")) {
        const source = agendaSources.get(ref.dataset.agendaUrl);
        if (!source) continue;
        const copy = source.cloneNode(true);
        if (copy.dataset.previewNote) {
          const note = document.createElement("div");
          note.className = "date-preview-note";
          const label = document.createElement("strong");
          label.textContent = "Catatan";
          note.append(label, " " + copy.dataset.previewNote);
          copy.querySelector(".agenda-info").append(note);
        }
        list.append(copy);
      }
      body.replaceChildren(list);
    } else {
      const empty = document.createElement("p");
      empty.textContent = "Belum ada kegiatan atau deadline.";
      body.replaceChildren(empty);
    }
  });
}
