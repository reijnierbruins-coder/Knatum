(() => {
  "use strict";

  // These are external destinations, not React Router tabs. Keep them as
  // ordinary links so Radix's Home/Insights/Settings tab state is untouched.
  const entries = [
    { label: "Datum", href: "/datum/", logo: "/knatum-assets/logos/datum.jpg", alt: "Datum" },
    { label: "Wallet", href: "/wallet#watch", logo: "/knatum-assets/logos/watch-only.webp", alt: "Watch-only wallet" },
    { label: "Signer", href: "/wallet#signer", logo: "/knatum-assets/logos/offline-signer.webp", alt: "Offline signer" }
  ];
  const baseLabels = ["Home", "Insights", "Settings"];
  const clean = value => (value || "").replace(/\\s+/g, " ").trim();
  const labelOf = item => clean(item && item.textContent);

  function findDockTabList() {
    for (const root of document.querySelectorAll('[role="tablist"]')) {
      const tabs = Array.from(root.querySelectorAll(':scope > [role="tab"]'));
      const labels = tabs.map(labelOf);
      if (baseLabels.every(label => labels.includes(label))) return { root, tabs };
    }
    return null;
  }

  function makeLink(entry) {
    // Radix TabsList expects tab children. A role=none wrapper keeps the
    // external anchor out of Radix's roving-tabindex collection.
    const wrapper = document.createElement("div");
    wrapper.setAttribute("role", "none");
    wrapper.className = "cursor-pointer rounded-full py-4.5 px-3 transition-colors";
    wrapper.dataset.knatumNativeLink = entry.label.toLowerCase();

    const link = document.createElement("a");
    link.href = entry.href;
    link.className = "group relative inline-flex items-center gap-1 rounded-full text-white/60 transition-colors";
    link.setAttribute("aria-label", entry.label);
    link.setAttribute("data-knatum-native-link", entry.label.toLowerCase());

    const image = document.createElement("img");
    image.src = entry.logo;
    image.alt = entry.alt;
    image.width = 18;
    image.height = 18;
    image.decoding = "async";
    image.className = "h-[18px] w-[18px] flex-shrink-0 object-contain";

    const label = document.createElement("span");
    label.className = "text-[12px] font-[400]";
    label.textContent = entry.label;

    link.append(image, label);
    wrapper.append(link);
    return wrapper;
  }

  function enhance() {
    const found = findDockTabList();
    if (!found) return false;

    const settings = found.tabs.find(tab => labelOf(tab) === "Settings");
    if (!settings || !settings.parentElement) return false;

    let after = settings.closest('[role="none"]') || settings;
    for (const entry of entries) {
      const marker = '[data-knatum-native-link="' + entry.label.toLowerCase() + '"]';
      if (found.root.querySelector(marker)) continue;
      const item = makeLink(entry);
      after.parentElement.insertBefore(item, after.nextSibling);
      after = item;
    }
    found.root.dataset.knatumBottomNavigation = "enhanced";
    return true;
  }

  function start() {
    if (enhance()) return;
    const observer = new MutationObserver(() => {
      if (enhance()) observer.disconnect();
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
    document.addEventListener("DOMContentLoaded", () => {
      if (enhance()) observer.disconnect();
    }, { once: true });
  }

  start();
})();
