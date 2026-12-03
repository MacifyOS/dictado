// Dictado website: header state, menu, reveal animations, demo, install tabs,
// copy buttons and the release list from GitHub. No dependencies, no tracking.
"use strict";

const REPO = "UbuntuTools/dictado";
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
  const label = document.getElementById("listening-label");
  const setState = listening => {
    pill.classList.toggle("idle", !listening);
    label.textContent = listening ? "Listening" : "Done";
  };
  if (reducedMotion) {
    typed.textContent = PHRASES[0];
    setState(false);
    return;
  }
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  (async () => {
    for (let i = 0; ; i = (i + 1) % PHRASES.length) {
      typed.textContent = "";
      setState(true);
      await wait(1900);                       // speaking
      setState(false);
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
  // Visitors on Windows see the Windows installer first.
  if (/Windows/.test(navigator.userAgent)) {
    const windows = document.getElementById("t-windows");
    if (windows) select(windows);
  }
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
  // **bold** and `code`; <kbd> tags, *italics* and links are shown as plain text.
  text = text.replace(/<\/?kbd>/g, "").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/<(https?:[^>]+)>/g, "$1").replace(/(^|[^*])\*([^*]+)\*(?!\*)/g, "$1$2");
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
  const downloads = [
    [".deb", "Ubuntu (.deb)"], [".exe", "Windows (.exe)"], [".tar.gz", "Source (.tar.gz)"],
  ].map(([suffix, label]) => {
    const asset = (release.assets || []).find(a => a.name.endsWith(suffix));
    return asset && Object.assign(document.createElement("a"), {
      className: "asset", href: asset.browser_download_url, textContent: label,
    });
  }).filter(Boolean);
  if (downloads.length) {
    const row = document.createElement("div");
    row.className = "assets";
    row.append(...downloads);
    card.append(row);
  }
  return card;
}

// Point the download buttons at the latest release's files.
function linkDownloads(release) {
  const deb = (release.assets || []).find(a => a.name.endsWith(".deb"));
  const button = document.getElementById("download-deb");
  if (deb && button) button.href = deb.browser_download_url;
}

async function loadReleases() {
  const list = document.getElementById("release-list");
  const version = document.getElementById("version");
  try {
    const response = await fetch(`https://api.github.com/repos/${REPO}/releases?per_page=4`);
    if (!response.ok) throw new Error(response.statusText);
    const releases = (await response.json()).filter(r => !r.draft && !r.prerelease);
    if (!releases.length) throw new Error("no releases");
    version.textContent = releases[0].tag_name;
    linkDownloads(releases[0]);
    list.replaceChildren(...releases.map((r, i) => releaseCard(r, i === 0)));
  } catch {
    version.textContent = "coming soon";
    const card = document.createElement("div");
    card.className = "card";
    const link = Object.assign(document.createElement("a"), {
      href: `https://github.com/${REPO}/blob/main/CHANGELOG.md`, textContent: "changelog",
    });
    card.append("The first release in Ubuntu Tools is on its way. Until then, see the ", link, ".");
    list.replaceChildren(card);
  }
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
