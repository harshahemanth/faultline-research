// Stable links for individual paired starts on the research site.
(() => {
  const select = document.getElementById("case");
  const detail = document.getElementById("detail");

  function attachLink() {
    const title = detail.querySelector(".casehead");
    if (!title || title.querySelector(".case-link") || !select.value) return;
    const link = document.createElement("a");
    link.className = "case-link";
    link.href = "#case-" + select.value;
    link.textContent = "Link to this start";
    title.append(link);
  }

  function openStart() {
    const key = /^#case-(t[0-9]{2}-r[0-9]{2})$/.exec(location.hash);
    if (!key) return;
    const marker = document.getElementById(key[1]);
    if (!marker || !marker.classList.contains("mark")) return;
    marker.click();
    detail.focus({preventScroll: true});
    document.getElementById("inspect").scrollIntoView({block: "start"});
  }

  detail.tabIndex = -1;
  new MutationObserver(attachLink).observe(detail, {childList: true});
  attachLink();
  window.addEventListener("load", () => setTimeout(openStart, 0), {once: true});
  window.addEventListener("hashchange", openStart);
})();
