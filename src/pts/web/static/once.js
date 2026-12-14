// One submit per form marked data-once, also on a double click. Without a script the
// server still refuses the second one. No text lives here.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("form[data-once]").forEach((form) => {
    const button = form.querySelector('button[type="submit"]');
    form.addEventListener("submit", () => {
      button.disabled = true;
    });
    // Coming back with the browser's back button shows the page from its cache.
    window.addEventListener("pageshow", () => {
      button.disabled = false;
    });
  });
});
