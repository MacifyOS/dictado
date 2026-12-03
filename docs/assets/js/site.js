// Dictado website: header state, menu, reveal animations, demo, install tabs,
// copy buttons and the release list from GitHub. No dependencies, no tracking.
"use strict";

const REPO = "MacifyOS/dictado";
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* Header: glass background once the page scrolls ------------------------------ */
function setupHeader() {
  const header = document.querySelector(".site-header");
  const update = () => header.classList.toggle("scrolled", window.scrollY > 8);
  update();
  window.addEventListener("scroll", update, { passive: true });
}

/* Mobile menu ------------------------------------------------------------------- */
function setupMenu() {
  const toggle = document.querySelector(".menu-toggle");
  const links = document.getElementById("nav-links");
  const close = () => {
    links.classList.remove("open");
    toggle.setAttribute("aria-expanded", "false");
  };
  toggle.addEventListener("click", () => {
    const open = links.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
  links.querySelectorAll("a").forEach(a => a.addEventListener("click", close));
  document.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
}

/* Active section in the navigation ---------------------------------------------- */
function setupActiveLink() {
  const links = [...document.querySelectorAll(".nav-links a")];
  const sections = links.map(a => document.querySelector(a.getAttribute("href"))).filter(Boolean);
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      links.forEach(a => a.classList.toggle("active", a.getAttribute("href") === `#${entry.target.id}`));
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  sections.forEach(s => observer.observe(s));
}

/* Reveal on scroll, and one-shot effects --------------------------------------- */
function onceVisible(element, callback, threshold = 0.2) {
  if (!element) return;
  const observer = new IntersectionObserver(entries => {
    if (entries.some(e => e.isIntersecting)) {
      observer.disconnect();
      callback();
    }
  }, { threshold });
  observer.observe(element);
}

function setupReveal() {
  document.querySelectorAll(".reveal").forEach(el => onceVisible(el, () => el.classList.add("show"), 0.12));

  const bars = document.getElementById("bars");
  bars.querySelectorAll(".bar-fill").forEach(bar => bar.style.setProperty("--w", bar.dataset.w));
  onceVisible(bars, () => bars.classList.add("show"), 0.4);

  const lines = document.querySelectorAll("#transcript .line");
  onceVisible(document.getElementById("transcript"), () => {
    lines.forEach((line, i) => setTimeout(() => line.classList.add("show"), reducedMotion ? 0 : i * 700));
  }, 0.4);
}

/* Hero demo: listening, then the text appears ------------------------------------ */
const PHRASES = [
  "Tomorrow I'll review the sign-up form and push the changes.",
  "Hola, la reunión empieza a las tres.",
  "Remind me to call Ana after lunch.",
];

function setupDemo() {
  const typed = document.getElementById("typed");
  const pill = document.getElementById("listening");
  if (reducedMotion) {
    typed.textContent = PHRASES[0];
    return;
  }
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  (async () => {
    for (let i = 0; ; i = (i + 1) % PHRASES.length) {
      typed.textContent = "";
      pill.classList.remove("idle");
      await wait(1900);                       // speaking
      pill.classList.add("idle");
      for (const char of PHRASES[i]) {        // the text arrives quickly, like a paste
        typed.textContent += char;
        await wait(18);
      }
      await wait(2600);
    }
  })();
}

/* Install tabs ------------------------------------------------------------------- */
function setupTabs() {
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const select = tab => {
    tabs.forEach(t => {
      const active = t === tab;
      t.setAttribute("aria-selected", String(active));
      document.getElementById(t.getAttribute("aria-controls")).hidden = !active;
    });
  };
  tabs.forEach(tab => tab.addEventListener("click", () => select(tab)));
}

/* Copy buttons --------------------------------------------------------------------- */
function setupCopy() {
  document.querySelectorAll(".copy").forEach(button => {
    button.addEventListener("click", async () => {
      const text = button.parentElement.querySelector("code").textContent;
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = "Copied";
        button.classList.add("done");
      } catch {
        button.textContent = "Select it";
      }
      setTimeout(() => { button.textContent = "Copy"; button.classList.remove("done"); }, 1600);
    });
  });
}

/* Releases from GitHub (no innerHTML from the network: built with DOM nodes) ------- */
function inlineMarkdown(parent, text) {
  // **bold** and `code` only.
  for (const part of text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)) {
    if (!part) continue;
    if (part.startsWith("**")) parent.append(Object.assign(document.createElement("b"), { textContent: part.slice(2, -2) }));
    else if (part.startsWith("`")) parent.append(Object.assign(document.createElement("code"), { textContent: part.slice(1, -1) }));
    else parent.append(part);
  }
}

function releaseCard(release, latest) {
  const card = document.createElement("article");
  card.className = "card release";
  const header = document.createElement("header");
  const title = document.createElement("h3");
  title.textContent = release.name || release.tag_name;
  if (latest) title.append(Object.assign(document.createElement("span"), { className: "badge-latest", textContent: "Latest" }));
  const date = document.createElement("time");
  date.dateTime = release.published_at;
  date.textContent = new Date(release.published_at).toLocaleDateString("en", { year: "numeric", month: "short", day: "numeric" });
  header.append(title, date);
  card.append(header);

  const items = (release.body || "").split("\n").map(l => l.trim()).filter(l => /^[-*] /.test(l)).slice(0, 5);
  if (items.length) {
    const list = document.createElement("ul");
    items.forEach(item => {
      const li = document.createElement("li");
      inlineMarkdown(li, item.slice(2));
      list.append(li);
    });
    card.append(list);
  }
  return card;
}

// Releases since Dictado joined MacifyOS, then the earlier ones from the
// original repository, so the history is always complete.
const SOURCES = [
  { repo: REPO, label: "" },
  { repo: "jdswe/dictado", label: "Before Macify OS" },
];

async function fetchReleases(repo) {
  const response = await fetch(`https://api.github.com/repos/${repo}/releases?per_page=6`);
  if (!response.ok) throw new Error(response.statusText);
  return (await response.json()).filter(r => !r.draft && !r.prerelease);
}

function groupLabel(text) {
  return Object.assign(document.createElement("p"), { className: "release-group", textContent: text });
}

async function loadReleases() {
  const list = document.getElementById("release-list");
  const version = document.getElementById("version");
  const results = await Promise.allSettled(SOURCES.map(s => fetchReleases(s.repo)));
  const nodes = [];
  let first = true;
  results.forEach((result, i) => {
    if (result.status !== "fulfilled" || !result.value.length) return;
    if (SOURCES[i].label) nodes.push(groupLabel(SOURCES[i].label));
    result.value.forEach(release => {
      nodes.push(releaseCard(release, first));
      if (first) version.textContent = release.tag_name;
      first = false;
    });
  });
  if (nodes.length) {
    list.replaceChildren(...nodes);
    return;
  }
  version.textContent = "on GitHub";
  const card = document.createElement("div");
  card.className = "card";
  const link = Object.assign(document.createElement("a"), {
    href: `https://github.com/${REPO}/releases`, textContent: "GitHub Releases",
  });
  card.append("See every version on ", link, ".");
  list.replaceChildren(card);
}

document.addEventListener("DOMContentLoaded", () => {
  setupHeader();
  setupMenu();
  setupActiveLink();
  setupReveal();
  setupDemo();
  setupTabs();
  setupCopy();
  loadReleases();
});
