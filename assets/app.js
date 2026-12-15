(() => {
  "use strict";

  const doc = document;
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const supportsObserver = "IntersectionObserver" in window;

  const $ = (selector, root = doc) => root.querySelector(selector);
  const $$ = (selector, root = doc) => [...root.querySelectorAll(selector)];

  const normalize = (value) =>
    value
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();

  const formatNumber = (value, decimals = 0) =>
    new Intl.NumberFormat("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(value);

  // -------------------------------------------------------------------------
  // Header, scroll progress, active navigation
  // -------------------------------------------------------------------------

  const header = $("#site-header");
  const progressBar = $("#scroll-progress");
  const toTopButton = $(".to-top");
  const nav = $("#site-nav");
  const navToggle = $(".nav-toggle");
  const navLinks = nav ? $$("a", nav) : [];
  const pageSections = $$("main section[id]");

  const setActiveNav = (id) => {
    navLinks.forEach((link) => {
      const isActive = link.getAttribute("href") === `#${id}`;
      link.classList.toggle("is-active", isActive);
      if (isActive) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    });
  };

  let scrollQueued = false;

  const updateScrollUI = () => {
    const y = window.scrollY || doc.documentElement.scrollTop || 0;

    if (header) {
      header.classList.toggle("is-scrolled", y > 22);
    }

    if (toTopButton) {
      toTopButton.classList.toggle("is-visible", y > 720);
    }

    if (progressBar) {
      const scrollable = doc.documentElement.scrollHeight - window.innerHeight;
      const percentage = scrollable > 0 ? Math.min((y / scrollable) * 100, 100) : 0;
      progressBar.style.width = `${percentage.toFixed(2)}%`;
    }

    let currentId = "";
    for (const section of pageSections) {
      if (section.getBoundingClientRect().top <= 160) {
        currentId = section.id;
      } else {
        break;
      }
    }
    if (currentId === "top") currentId = "";
    setActiveNav(currentId);

    scrollQueued = false;
  };

  window.addEventListener(
    "scroll",
    () => {
      if (scrollQueued) return;
      scrollQueued = true;
      window.requestAnimationFrame(updateScrollUI);
    },
    { passive: true },
  );

  window.addEventListener("resize", updateScrollUI, { passive: true });
  updateScrollUI();

  if (toTopButton) {
    toTopButton.addEventListener("click", () => {
      window.scrollTo({ top: 0, behavior: prefersReduced ? "auto" : "smooth" });
    });
  }

  // Mobile menu --------------------------------------------------------------

  const setNavOpen = (open) => {
    doc.body.classList.toggle("nav-open", open);
    if (!navToggle) return;
    navToggle.setAttribute("aria-expanded", String(open));
    const srLabel = $(".sr-only", navToggle);
    if (srLabel) srLabel.textContent = open ? "Close menu" : "Open menu";
  };

  if (navToggle) {
    navToggle.addEventListener("click", () => {
      setNavOpen(!doc.body.classList.contains("nav-open"));
    });
  }

  navLinks.forEach((link) => {
    link.addEventListener("click", () => setNavOpen(false));
  });

  doc.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setNavOpen(false);
  });

  doc.addEventListener("click", (event) => {
    if (!doc.body.classList.contains("nav-open")) return;
    if (event.target.closest(".site-nav") || event.target.closest(".nav-toggle")) return;
    setNavOpen(false);
  });

  window.addEventListener(
    "resize",
    () => {
      if (window.innerWidth > 1100) setNavOpen(false);
    },
    { passive: true },
  );

  // -------------------------------------------------------------------------
  // Tiny parallax in the hero
  // -------------------------------------------------------------------------

  const hero = $("#top");
  const heroScene = $(".hero__scene");
  const finePointer = window.matchMedia("(pointer: fine)").matches;

  if (hero && heroScene && finePointer && !prefersReduced) {
    let parallaxQueued = false;
    let pointerX = 0;
    let pointerY = 0;

    hero.addEventListener(
      "pointermove",
      (event) => {
        const rect = hero.getBoundingClientRect();
        pointerX = ((event.clientX - rect.left) / rect.width - 0.5) * 2;
        pointerY = ((event.clientY - rect.top) / rect.height - 0.5) * 2;
        if (parallaxQueued) return;
        parallaxQueued = true;
        window.requestAnimationFrame(() => {
          heroScene.style.setProperty("--mx", pointerX.toFixed(2));
          heroScene.style.setProperty("--my", pointerY.toFixed(2));
          parallaxQueued = false;
        });
      },
      { passive: true },
    );

    hero.addEventListener("pointerleave", () => {
      heroScene.style.setProperty("--mx", "0");
      heroScene.style.setProperty("--my", "0");
    });
  }

  // -------------------------------------------------------------------------
  // Sand sparkles
  // -------------------------------------------------------------------------

  const sandLayer = $("#sand-particles");

  if (sandLayer && !prefersReduced) {
    const count = window.innerWidth < 640 ? 16 : 26;
    for (let i = 0; i < count; i += 1) {
      const dot = doc.createElement("span");
      const size = (1.6 + Math.random() * 3.8).toFixed(1);
      dot.className = "sand-dot";
      dot.style.width = `${size}px`;
      dot.style.height = `${size}px`;
      dot.style.left = `${(Math.random() * 100).toFixed(2)}%`;
      dot.style.top = `${(24 + Math.random() * 64).toFixed(2)}%`;
      dot.style.setProperty("--drift", `${Math.round(-34 + Math.random() * 68)}px`);
      dot.style.animationDuration = `${(8 + Math.random() * 11).toFixed(1)}s`;
      dot.style.animationDelay = `${(-Math.random() * 16).toFixed(1)}s`;
      sandLayer.append(dot);
    }
  }

  // -------------------------------------------------------------------------
  // Reveal on scroll
  // -------------------------------------------------------------------------

  const revealElements = $$(".reveal");

  if (revealElements.length) {
    if (supportsObserver && !prefersReduced) {
      const revealObserver = new IntersectionObserver(
        (entries, observer) => {
          entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          });
        },
        { threshold: 0.06, rootMargin: "0px 0px -6% 0px" },
      );
      revealElements.forEach((element) => revealObserver.observe(element));
    } else {
      revealElements.forEach((element) => element.classList.add("is-visible"));
    }
  }

  // -------------------------------------------------------------------------
  // Animated counters
  // -------------------------------------------------------------------------

  const counters = $$("[data-count]");

  const animateCounter = (element) => {
    const target = Number.parseFloat(element.dataset.count || "0");
    const decimals = Number.parseInt(element.dataset.decimals || "0", 10);

    if (!Number.isFinite(target)) return;

    if (prefersReduced) {
      element.textContent = formatNumber(target, decimals);
      return;
    }

    const duration = 1500;
    const start = performance.now();
    element.textContent = formatNumber(0, decimals);

    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      element.textContent = formatNumber(target * eased, decimals);
      if (progress < 1) window.requestAnimationFrame(tick);
    };

    window.requestAnimationFrame(tick);
  };

  if (counters.length) {
    if (supportsObserver && !prefersReduced) {
      const counterObserver = new IntersectionObserver(
        (entries, observer) => {
          entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            animateCounter(entry.target);
            observer.unobserve(entry.target);
          });
        },
        { threshold: 0.55 },
      );
      counters.forEach((counter) => counterObserver.observe(counter));
    } else {
      counters.forEach((counter) => {
        const target = Number.parseFloat(counter.dataset.count || "0");
        const decimals = Number.parseInt(counter.dataset.decimals || "0", 10);
        if (Number.isFinite(target)) {
          counter.textContent = formatNumber(target, decimals);
        }
      });
    }
  }

  // -------------------------------------------------------------------------
  // Roll-call quick navigation
  // -------------------------------------------------------------------------

  const rollCall = $("#roll-call");

  if (rollCall) {
    const body = $(".section__body", rollCall);
    const subheadings = $$(".subheading", rollCall);

    if (body && subheadings.length > 1) {
      const subnav = doc.createElement("nav");
      subnav.className = "subnav";
      subnav.setAttribute("aria-label", "Jump to a crew group");

      subheadings.forEach((subheading) => {
        if (!subheading.id) return;
        const clone = subheading.cloneNode(true);
        $$(".heading-anchor, .subheading__count", clone).forEach((node) => node.remove());
        const link = doc.createElement("a");
        link.className = "chip";
        link.href = `#${subheading.id}`;
        link.textContent = clone.textContent.trim();
        subnav.append(link);
      });

      body.prepend(subnav);
    }
  }

  // -------------------------------------------------------------------------
  // Insight table filters
  // -------------------------------------------------------------------------

  const createEmptyMessage = (text, anchor) => {
    const message = doc.createElement("p");
    message.className = "empty-state";
    message.hidden = true;
    message.textContent = text;
    anchor.insertAdjacentElement("afterend", message);
    return message;
  };

  const setupInsightsFilter = () => {
    const section = $("#insights");
    if (!section) return;

    const table = $("#insights-table", section);
    const search = $("#insights-search", section);
    const chipContainer = $("#insights-chips", section);
    const status = $("#insights-status", section);

    if (!table || !search || !chipContainer || !status) return;

    const rows = $$("tbody tr", table);
    if (!rows.length) {
      rows.forEach((row) => row.classList.remove("is-hidden"));
      return;
    }

    const counts = new Map();
    const categories = [];

    rows.forEach((row) => {
      const category = row.dataset.category || "Other";
      if (!counts.has(category)) {
        counts.set(category, 0);
        categories.push(category);
      }
      counts.set(category, counts.get(category) + 1);
      row.dataset.searchText = normalize(row.textContent || "");
    });

    let activeCategory = "all";
    let emptyMessage = null;
    const wrap = table.closest(".table-wrap");
    if (wrap) {
      emptyMessage = createEmptyMessage(
        "No insights match that search — try another word or category.",
        wrap,
      );
    }

    const makeChip = (label, value, count) => {
      const button = doc.createElement("button");
      button.type = "button";
      button.className = "chip";
      button.dataset.category = value;
      button.setAttribute("aria-pressed", "false");
      button.innerHTML = `${label} <span>${count}</span>`;
      button.addEventListener("click", () => {
        activeCategory = value;
        updateChips();
        applyFilter();
      });
      return button;
    };

    chipContainer.append(makeChip("All", "all", rows.length));
    categories.forEach((category) => {
      chipContainer.append(makeChip(category, category, counts.get(category)));
    });

    const chipButtons = $$(".chip", chipContainer);

    const updateChips = () => {
      chipButtons.forEach((button) => {
        const isActive = button.dataset.category === activeCategory;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
      });
    };

    const applyFilter = () => {
      const query = normalize(search.value);
      let visible = 0;

      rows.forEach((row) => {
        const categoryMatch =
          activeCategory === "all" || (row.dataset.category || "Other") === activeCategory;
        const textMatch = !query || (row.dataset.searchText || "").includes(query);
        const show = categoryMatch && textMatch;
        row.classList.toggle("is-hidden", !show);
        if (show) visible += 1;
      });

      status.textContent = `Showing ${visible} of ${rows.length} insights.`;
      if (emptyMessage) emptyMessage.hidden = visible !== 0;
    };

    updateChips();
    applyFilter();
    search.addEventListener("input", applyFilter);
  };

  // -------------------------------------------------------------------------
  // Ranking table filters
  // -------------------------------------------------------------------------

  const setupRankingFilter = () => {
    const section = $("#ranking");
    if (!section) return;

    const table = $("#ranking-table", section);
    const search = $("#ranking-search", section);
    const chipContainer = $("#ranking-chips", section);
    const status = $("#ranking-status", section);

    if (!table || !search || !chipContainer || !status) return;

    const rows = $$("tbody tr[data-name]", table);
    const groupRow = $(".group-row", table);
    const chips = $$(".chip", chipContainer);
    let activeMode = "all";
    let emptyMessage = null;
    const wrap = table.closest(".table-wrap");
    if (wrap) {
      emptyMessage = createEmptyMessage(
        "No names match that search — try a different spelling or filter.",
        wrap,
      );
    }

    rows.forEach((row) => {
      row.dataset.searchText = normalize(`${row.dataset.name || ""} ${row.textContent || ""}`);
    });

    const setMode = (mode) => {
      activeMode = mode;
      chips.forEach((chip) => {
        const isActive = chip.dataset.mode === mode;
        chip.classList.toggle("is-active", isActive);
        chip.setAttribute("aria-pressed", String(isActive));
      });
      applyFilter();
    };

    const applyFilter = () => {
      const query = normalize(search.value);
      let visible = 0;
      let visibleWaiting = 0;

      rows.forEach((row) => {
        const isPlayed = row.dataset.played === "1";
        const modeMatch =
          activeMode === "all" ||
          (activeMode === "played" && isPlayed) ||
          (activeMode === "waiting" && !isPlayed);
        const textMatch = !query || (row.dataset.searchText || "").includes(query);
        const show = modeMatch && textMatch;
        row.classList.toggle("is-hidden", !show);
        if (show) {
          visible += 1;
          if (!isPlayed) visibleWaiting += 1;
        }
      });

      if (groupRow) {
        groupRow.classList.toggle("is-hidden", visibleWaiting === 0);
      }

      status.textContent = `Showing ${visible} of ${rows.length} names.`;
      if (emptyMessage) emptyMessage.hidden = visible !== 0;
    };

    chips.forEach((chip) => {
      chip.addEventListener("click", () => setMode(chip.dataset.mode || "all"));
    });

    applyFilter();
    search.addEventListener("input", applyFilter);
  };

  setupInsightsFilter();
  setupRankingFilter();
})();
