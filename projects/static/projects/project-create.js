const createProject = document.querySelector(".project-create-layout");
const createProjectForm = createProject.querySelector("form");
const previewFields = createProject.querySelectorAll("[data-preview]");
const projectDateFormat = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium", timeZone: "UTC" });

function updateProjectSummary() {
  previewFields.forEach(preview => {
    const field = createProjectForm.elements.namedItem(preview.dataset.preview);
    let value = field.value.trim();
    if (field.type === "date" && value) {
      const date = new Date(`${value}T00:00:00Z`);
      value = Number.isNaN(date.getTime()) ? "" : projectDateFormat.format(date);
    }
    preview.textContent = value || preview.dataset.empty || "—";
  });
}

createProjectForm.addEventListener("input", updateProjectSummary);
window.addEventListener("pageshow", updateProjectSummary);
updateProjectSummary();
