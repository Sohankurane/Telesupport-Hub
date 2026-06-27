/* TeleSupport Hub — front-end behaviour (vanilla JS, no dependencies). */
(function () {
  "use strict";

  /* ---- Mobile sidebar toggle -------------------------------------- */
  function initSidebar() {
    var btn = document.querySelector("[data-menu-toggle]");
    var scrim = document.querySelector("[data-scrim]");
    if (btn) {
      btn.addEventListener("click", function () {
        document.body.classList.toggle("nav-open");
      });
    }
    if (scrim) {
      scrim.addEventListener("click", function () {
        document.body.classList.remove("nav-open");
      });
    }
  }

  /* ---- Live table search ------------------------------------------ */
  function initSearch() {
    document.querySelectorAll("[data-table-search]").forEach(function (input) {
      var table = document.getElementById(input.getAttribute("data-table-search"));
      if (!table) return;
      input.addEventListener("input", function () {
        var term = input.value.trim().toLowerCase();
        var shown = 0;
        table.querySelectorAll("tbody tr").forEach(function (row) {
          if (row.classList.contains("empty-row")) return;
          var match = row.textContent.toLowerCase().indexOf(term) !== -1;
          row.style.display = match ? "" : "none";
          if (match) shown++;
        });
        var note = table.parentElement.querySelector("[data-no-results]");
        if (note) note.style.display = shown === 0 ? "" : "none";
      });
    });
  }

  /* ---- Click-to-sort columns -------------------------------------- */
  function cellValue(row, index) {
    var cell = row.children[index];
    if (!cell) return "";
    return (cell.getAttribute("data-sort") || cell.textContent).trim();
  }

  function initSort() {
    document.querySelectorAll("table.data").forEach(function (table) {
      var headers = table.querySelectorAll("th");
      headers.forEach(function (th, index) {
        if (th.classList.contains("no-sort")) return;
        th.addEventListener("click", function () {
          var tbody = table.querySelector("tbody");
          var rows = Array.prototype.slice
            .call(tbody.querySelectorAll("tr"))
            .filter(function (r) { return !r.classList.contains("empty-row"); });
          var asc = !th.classList.contains("sort-asc");

          headers.forEach(function (h) { h.classList.remove("sort-asc", "sort-desc"); });
          th.classList.add(asc ? "sort-asc" : "sort-desc");

          rows.sort(function (a, b) {
            var x = cellValue(a, index);
            var y = cellValue(b, index);
            var nx = parseFloat(x), ny = parseFloat(y);
            if (!isNaN(nx) && !isNaN(ny)) return asc ? nx - ny : ny - nx;
            return asc ? x.localeCompare(y) : y.localeCompare(x);
          });
          rows.forEach(function (r) { tbody.appendChild(r); });
        });
      });
    });
  }

  /* ---- Confirm destructive actions -------------------------------- */
  function initConfirm() {
    document.querySelectorAll("[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (e) {
        if (!window.confirm(form.getAttribute("data-confirm"))) {
          e.preventDefault();
        }
      });
    });
  }

  /* ---- Auto-submit filter selects --------------------------------- */
  function initAutoFilter() {
    document.querySelectorAll("[data-autosubmit]").forEach(function (sel) {
      sel.addEventListener("change", function () {
        sel.closest("form").submit();
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initSidebar();
    initSearch();
    initSort();
    initConfirm();
    initAutoFilter();
  });
})();
