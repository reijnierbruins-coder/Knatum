(() => {
  "use strict";
  const entries = [
    { label: "Datum", href: "/datum/", logo: "/knatum-assets/logos/datum.jpg", alt: "Datum" },
    { label: "Wallet", href: "/wallet#watch", logo: "/knatum-assets/logos/watch-only.webp", alt: "Watch-only wallet" },
    { label: "Signer", href: "/wallet#signer", logo: "/knatum-assets/logos/offline-signer.webp", alt: "Offline signer" }
  ];
  const baseLabels = ["Home", "Insights", "Settings"];
  const clean = value => (value || "").replace(/\s+/g, " ").trim();
  const labelOf = item => clean(item && (item.innerText || item.textContent));
  const controls = root => Array.from(root.querySelectorAll("a,button,[role=tab]"));

  function findNavigation() {
    for (const root of document.querySelectorAll("nav,[role=navigation],[role=tablist]")) {
      const labels = controls(root).map(labelOf);
      if (baseLabels.every(label => labels.includes(label))) return root;
    }
    const items = controls(document);
    const anchors = baseLabels.map(label => items.find(item => labelOf(item) === label));
    if (anchors.some(item => !item)) return null;
    let parent = anchors[0].parentElement;
    for (let depth = 0; parent && depth < 6; depth++, parent = parent.parentElement) {
      if (!anchors.every(item => parent.contains(item))) continue;
      const style = getComputedStyle(parent);
      const hint = /nav|tab|bottom|footer/i.test(String(parent.className || ""));
      if (hint || (style.position === "fixed" && parent.getBoundingClientRect().bottom >= innerHeight - 8)) return parent;
    }
    return null;
  }

  function makeItem(template, entry) {
    let link = template.cloneNode(true);
    if (link.tagName !== "A") {
      const anchor = document.createElement("a");
      anchor.className = link.className || "";
      anchor.innerHTML = link.innerHTML;
      link.replaceWith(anchor);
      link = anchor;
    }
    link.href = entry.href;
    link.setAttribute("aria-label", entry.label);
    link.removeAttribute("aria-current");
    link.removeAttribute("aria-selected");
    link.dataset.knatumNativeTab = entry.label.toLowerCase();
    link.classList.remove("active", "selected", "is-active");
    link.querySelectorAll(".active,.selected,.is-active").forEach(node => node.classList.remove("active", "selected", "is-active"));

    const icon = link.querySelector("svg,[role=img],img");
    const image = document.createElement("img");
    image.src = entry.logo;
    image.alt = entry.alt;
    image.width = 22;
    image.height = 22;
    image.decoding = "async";
    image.style.objectFit = "contain";
    if (icon) { image.className = icon.className || ''; icon.replaceWith(image); }
    else link.insertBefore(image, link.firstChild);

    const labelNode = Array.from(link.querySelectorAll("span,small,p")).find(node => ["Home", "Insights", "Settings"].includes(labelOf(node)));
    if (labelNode) labelNode.textContent = entry.label;
    else {
      const walker = document.createTreeWalker(link, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        if (["Home", "Insights", "Settings"].includes(clean(node.nodeValue))) {
          node.nodeValue = entry.label;
          break;
        }
      }
    }
    return link;
  }

  function enhance() {
    const root = findNavigation();
    if (!root) return false;
    const items = controls(root);
    const settings = items.find(item => labelOf(item) === "Settings");
    if (!settings) return false;
    let after = settings;
    for (const entry of entries) {
      if (root.querySelector('[data-knatum-native-tab="' + entry.label.toLowerCase() + '"]')) continue;
      const item = makeItem(settings, entry);
      after.parentElement.insertBefore(item, after.nextSibling);
      after = item;
    }
    root.dataset.knatumBottomNavigation = "enhanced";
    return true;
  }

  function start() {
    if (enhance()) return;
    const observer = new MutationObserver(() => {
      if (enhance()) observer.disconnect();
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
    document.addEventListener("DOMContentLoaded", enhance, { once: true });
  }
  start();
})();