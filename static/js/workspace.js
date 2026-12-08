(function () {
  "use strict";
  document.documentElement.classList.add("js");

  document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("gen-form");
    const panel = document.getElementById("preview");
    if (!form || !panel) return;

    const previewUrl = form.dataset.previewUrl;
    const emptyTemplate = document.getElementById("empty-preview");
    let timer = null;
    let controller = null;
    let sequence = 0;

    function syncReadouts() {
      form.querySelectorAll("[data-color-for]").forEach(function (out) {
        const input = document.getElementById(out.dataset.colorFor);
        if (input) out.textContent = input.value.toUpperCase();
      });
      form.querySelectorAll("[data-range-for]").forEach(function (out) {
        const input = document.getElementById(out.dataset.rangeFor);
        if (input) out.textContent = input.value + "%";
      });
    }

    function clearErrors() {
      form.querySelectorAll("[data-error-for]").forEach(function (el) {
        el.hidden = true;
        el.textContent = "";
      });
      form.querySelectorAll(".has-error").forEach(function (el) { el.classList.remove("has-error"); });
      form.querySelectorAll("[aria-invalid]").forEach(function (el) { el.removeAttribute("aria-invalid"); });
    }

    function showErrors(errors) {
      Object.keys(errors).forEach(function (name) {
        const box = form.querySelector('[data-error-for="' + name + '"]');
        if (!box) return;
        box.textContent = errors[name].join(" ");
        box.hidden = false;
        const field = box.closest(".field");
        if (field) field.classList.add("has-error");
        const input = form.querySelector('[name="' + name + '"]');
        if (input) input.setAttribute("aria-invalid", "true");
      });
    }

    function activeScope() {
      const type = form.querySelector('input[name="content_type"]:checked');
      return form.querySelector('[data-group="' + (type ? type.value : "data") + '"]');
    }

    function hasContent() {
      const scope = activeScope();
      if (!scope) return true;
      return Array.prototype.some.call(
        scope.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"], textarea'),
        function (el) { return el.value.trim() !== ""; }
      );
    }

    function showEmpty() {
      sequence += 1;
      if (controller) controller.abort();
      clearErrors();
      panel.classList.remove("is-stale", "is-loading");
      if (emptyTemplate) panel.innerHTML = emptyTemplate.innerHTML;
    }

    async function refresh() {
      if (!hasContent()) { showEmpty(); return; }
      const id = ++sequence;
      if (controller) controller.abort();
      controller = new AbortController();
      panel.classList.add("is-loading");
      try {
        const response = await fetch(previewUrl, {
          method: "POST",
          body: new FormData(form),
          signal: controller.signal,
          headers: { "X-Requested-With": "fetch" },
        });
        const data = await response.json();
        if (id !== sequence) return;
        clearErrors();
        if (data.ok) {
          panel.innerHTML = data.html;
          panel.classList.remove("is-stale");
        } else {
          showErrors(data.errors || {});
          panel.classList.add("is-stale");
        }
      } catch (err) {
        if (err.name === "AbortError" || id !== sequence) return;
        showErrors({ __all__: ["The preview could not be updated. Check your connection and try again."] });
        panel.classList.add("is-stale");
      } finally {
        if (id === sequence) panel.classList.remove("is-loading");
      }
    }

    function schedule(delay) {
      clearTimeout(timer);
      timer = setTimeout(refresh, delay);
    }

    form.addEventListener("input", function (event) {
      syncReadouts();
      if (event.target.type === "file") return;
      const quick = event.target.type === "radio" || event.target.type === "checkbox";
      schedule(quick ? 40 : 300);
    });
    form.addEventListener("change", function (event) {
      if (event.target.type === "file" || event.target.tagName === "SELECT") schedule(40);
    });

    form.addEventListener("submit", function (event) {
      if (event.submitter && event.submitter.name === "download") return;
      event.preventDefault();
      refresh();
    });

    const zoom = document.getElementById("zoom");
    panel.addEventListener("click", function (event) {
      if (!event.target.closest("[data-enlarge]") || !zoom) return;
      const img = panel.querySelector(".specimen img");
      if (!img) return;
      zoom.querySelector("img").src = img.src;
      zoom.showModal();
    });
    if (zoom) {
      zoom.addEventListener("click", function (event) {
        if (event.target === zoom) zoom.close();
      });
    }

    form.addEventListener("click", function (event) {
      const button = event.target.closest("[data-example]");
      if (!button) return;
      const input = form.querySelector('[name="data"]');
      input.value = button.dataset.example;
      input.focus();
      schedule(0);
    });

    syncReadouts();
    if (form.querySelector(".has-error")) panel.classList.add("is-stale");
  });
})();
