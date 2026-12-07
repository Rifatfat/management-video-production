for (const input of document.querySelectorAll(".auth-card input[type=password]")) {
  const label = input.labels[0].textContent.replace(/:\s*$/, "").toLowerCase();
  const row = document.createElement("div");
  row.className = "password-control";
  input.replaceWith(row);
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.textContent = "Lihat";
  toggle.setAttribute("aria-label", `Lihat ${label}`);
  toggle.setAttribute("aria-controls", input.id);
  toggle.addEventListener("click", () => {
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    toggle.textContent = visible ? "Sembunyikan" : "Lihat";
    toggle.setAttribute("aria-label", `${toggle.textContent} ${label}`);
  });
  row.append(input, toggle);
}
