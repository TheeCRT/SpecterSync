// Present mode for web/present.html (presentation-site Requirement 5).
// Without this script the page is a normal scrolling document. No timers, no sound.
(() => {
  "use strict";
  const slides = [...document.querySelectorAll(".slide")];
  const counter = document.getElementById("counter");
  let on = false;
  let i = 0;
  let counterHidden = false;

  const indexOf = (id) => Math.max(0, slides.findIndex((s) => s.id === id));

  function show(n) {
    i = Math.min(slides.length - 1, Math.max(0, n));
    slides.forEach((s, k) => s.classList.toggle("on", k === i));
    counter.textContent = `${i + 1} / ${slides.length}`;
    counter.hidden = counterHidden;
    history.replaceState(null, "", `#present/${slides[i].id}`);
  }

  function enter(id) {
    on = true;
    document.body.classList.add("present");
    show(id ? indexOf(id) : currentInView());
  }

  function leave() {
    on = false;
    document.body.classList.remove("present");
    slides.forEach((s) => s.classList.remove("on"));
    counter.hidden = true;
    history.replaceState(null, "", `#${slides[i].id}`);
    slides[i].scrollIntoView();
  }

  // The section nearest the top of the viewport, used when entering from normal scrolling.
  function currentInView() {
    let best = 0;
    slides.forEach((s, k) => {
      if (s.getBoundingClientRect().top <= window.innerHeight * 0.4) best = k;
    });
    return best;
  }

  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.target.closest && e.target.closest("input, textarea, select")) return;
    const k = e.key;
    if (!on) {
      if (k === "p" || k === "P") { e.preventDefault(); enter(); }
      return;
    }
    if (k === "ArrowRight" || k === "PageDown" || k === " ") { e.preventDefault(); show(i + 1); }
    else if (k === "ArrowLeft" || k === "PageUp") { e.preventDefault(); show(i - 1); }
    else if (k === "h" || k === "H") { counterHidden = !counterHidden; counter.hidden = counterHidden; }
    else if (k === "Escape") { e.preventDefault(); leave(); }
  });

  // #present or #present/<id> enters present mode on load; a reload returns to the section.
  const m = /^#present(?:\/([\w-]+))?$/.exec(location.hash);
  if (m) enter(m[1] || slides[0].id);
})();
