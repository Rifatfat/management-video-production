const more = document.querySelector(".home-more");
if (more) {
  document.addEventListener("click", event => {
    if (!more.contains(event.target)) more.open = false;
  });
  more.addEventListener("focusout", event => {
    // Di Safari, fokus bisa hilang sebelum klik tautan diproses.
    if (event.relatedTarget && !more.contains(event.relatedTarget)) more.open = false;
  });
  more.addEventListener("keydown", event => {
    if (event.key === "Escape" && more.open) {
      more.open = false;
      more.querySelector("summary").focus();
    }
  });
}

const reduceStudioMotion = matchMedia("(prefers-reduced-motion: reduce)");
const desktopStudio = matchMedia("(min-width: 900px)");
const sidebarNav = document.querySelector(".liquid-sidebar-nav");
const sidebarPositionKey = "prevSidebarTop";

if (sidebarNav) {
  const links = [...sidebarNav.querySelectorAll(":scope > a")];
  const mainPill = sidebarNav.querySelector(".pill-main");
  const trailPill = sidebarNav.querySelector(".pill-trail");
  let sidebarFrame;

  function clearSidebarPosition() {
    try { sessionStorage.removeItem(sidebarPositionKey); } catch {}
  }

  function prepareSidebar() {
    cancelAnimationFrame(sidebarFrame);
    sidebarNav.classList.remove("liquid-animating");
    let previousTop = NaN;
    try {
      previousTop = Number.parseFloat(sessionStorage.getItem(sidebarPositionKey));
    } catch {
      // Navigation still works when browser storage is unavailable.
    }

    const active = sidebarNav.querySelector(":scope > a[aria-current]");
    sidebarNav.classList.toggle("liquid-ready", Boolean(
      active && desktopStudio.matches && !reduceStudioMotion.matches && CSS.supports("filter", "url(#liquid-gooey)")
    ));
    if (!sidebarNav.classList.contains("liquid-ready")) {
      clearSidebarPosition();
      return;
    }

    const currentTop = active.offsetTop;
    const height = active.offsetHeight;
    const items = links.map(link => ({ link, top: link.offsetTop, center: link.offsetTop + link.offsetHeight / 2 }));
    const startTop = items.some(item => item.top === previousTop) ? previousTop : currentTop;
    sidebarNav.classList.add("liquid-static");
    sidebarNav.style.setProperty("--liquid-top", `${startTop}px`);
    sidebarNav.style.setProperty("--liquid-height", `${height}px`);
    trailPill.style.removeProperty("--liquid-reach");
    items.forEach(({link, top}) => link.classList.toggle("liquid-ink", top === startTop));
    if (startTop === currentTop) {
      clearSidebarPosition();
      return;
    }

    sidebarFrame = requestAnimationFrame(() => {
      sidebarFrame = requestAnimationFrame(() => {
        sidebarNav.classList.remove("liquid-static");
        sidebarNav.classList.add("liquid-animating");
        sidebarNav.style.setProperty("--liquid-top", `${currentTop}px`);
        clearSidebarPosition();
        const finish = performance.now() + 600;

        function followPills(now) {
          const main = mainPill.getBoundingClientRect();
          const trail = trailPill.getBoundingClientRect();
          const navTop = sidebarNav.getBoundingClientRect().top;
          const moving = trailPill.getAnimations ? trailPill.getAnimations().length > 0 : now < finish;
          // The trail extends toward the main pill so distant items remain connected.
          const distance = (main.top + main.height / 2) - (trail.top + trail.height / 2);
          trailPill.style.setProperty("--liquid-reach", distance / 0.85);
          const top = Math.min(main.top, trail.top) - navTop;
          const bottom = Math.max(main.bottom, trail.bottom) - navTop;
          for (const {link, center} of items) {
            link.classList.toggle("liquid-ink", center >= top && center <= bottom);
          }
          if (moving) sidebarFrame = requestAnimationFrame(followPills);
          else {
            sidebarNav.classList.remove("liquid-animating");
            trailPill.style.removeProperty("--liquid-reach");
          }
        }

        sidebarFrame = requestAnimationFrame(followPills);
      });
    });
  }

  sidebarNav.addEventListener("click", event => {
    if (!sidebarNav.classList.contains("liquid-ready") || event.defaultPrevented || event.button !== 0 ||
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const target = event.target.closest("a");
    const active = sidebarNav.querySelector(":scope > a[aria-current]");
    if (!target || target.parentElement !== sidebarNav || !active || target === active || target.target) return;
    try {
      sessionStorage.setItem(sidebarPositionKey, active.offsetTop);
    } catch {
      // Follow the link normally without restoring the previous position.
    }
  });

  document.addEventListener("DOMContentLoaded", prepareSidebar);
  window.addEventListener("pageshow", event => {
    if (event.persisted) prepareSidebar();
  });
  desktopStudio.addEventListener("change", prepareSidebar);
  reduceStudioMotion.addEventListener("change", prepareSidebar);
}

const gooTiming = { duration: 500, easing: "cubic-bezier(0.68, -0.55, 0.265, 1.55)", fill: "both" };

document.querySelectorAll(".studio-goo-nav").forEach(nav => {
  nav.addEventListener("click", event => {
    if (reduceStudioMotion.matches || event.defaultPrevented || event.button !== 0 ||
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey ||
        !Element.prototype.animate || !CSS.supports("filter", 'url("#studio-nav-goo")') ||
        nav.classList.contains("studio-goo-moving")) return;

    const target = event.target.closest("a");
    const active = nav.querySelector(":scope > a[aria-current], :scope > .home-more > .studio-current-section");
    if (!target || target.parentElement !== nav || !active || target === active ||
        target.target || target.hasAttribute("download") || target.origin !== location.origin) return;

    // Mulai navigasi langsung. Kapsul dilanjutkan di halaman tujuan.
    try {
      sessionStorage.setItem("mobileGooStart", JSON.stringify({
        href: target.href, left: active.offsetLeft, top: active.offsetTop,
        width: active.offsetWidth, height: active.offsetHeight
      }));
    } catch {}
    return;

  });
});

try {
  const saved = JSON.parse(sessionStorage.getItem("mobileGooStart"));
  sessionStorage.removeItem("mobileGooStart");
  const nav = document.querySelector(".home-tabs.studio-goo-nav");
  const active = nav?.querySelector('a[aria-current="page"]');
  if (saved?.href === location.href && nav && active && !reduceStudioMotion.matches) {
    const layer = document.createElement("div");
    layer.className = "studio-goo-layer";
    layer.setAttribute("aria-hidden", "true");
    nav.prepend(layer);
    nav.classList.add("studio-goo-moving");
    const animations = [55, 0].map(delay => {
      const shape = document.createElement("span");
      shape.className = "studio-goo-shape";
      shape.style.width = saved.width + "px";
      shape.style.height = saved.height + "px";
      layer.append(shape);
      return shape.animate([
        {transform: `translate(${saved.left}px, ${saved.top}px)`},
        {transform: `translate(${active.offsetLeft}px, ${active.offsetTop}px) scale(${active.offsetWidth / saved.width}, ${active.offsetHeight / saved.height})`}
      ], {...gooTiming, delay});
    });
    Promise.allSettled(animations.map(a => a.finished)).then(() => {
      layer.remove();
      nav.classList.remove("studio-goo-moving");
    });
  }
} catch {}

document.addEventListener("click", event => {
  const input = event.target.closest('input[type="date"], input[type="month"]');
  if (!input || input.disabled || input.readOnly || !input.showPicker) return;
  try { input.showPicker(); } catch {}
});

window.addEventListener("pageshow", event => {
  if (!event.persisted) return;
  document.querySelectorAll(".studio-goo-moving").forEach(nav => {
    nav.classList.remove("studio-goo-moving");
    nav.querySelector(".studio-goo-layer")?.remove();
  });
});
