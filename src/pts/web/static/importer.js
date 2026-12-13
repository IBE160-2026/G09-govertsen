// Importer: the upload button is disabled while no file is chosen and while the chosen
// file is sent and read, with a progress indicator (UX state patterns). Without
// JavaScript the form works as is. No text lives here: the message comes from the page.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("upload-form");
  const input = document.getElementById("field-file");
  const button = document.getElementById("upload-button");
  const progress = document.getElementById("upload-progress");
  const hint = document.getElementById("upload-hint"); // why the button is disabled
  if (!form || !input || !button || !progress) {
    return;
  }

  const hasFile = () => input.files !== null && input.files.length > 0;

  const ready = () => {
    progress.replaceChildren();
    progress.classList.remove("upload-progress-active");
    button.disabled = !hasFile();
    if (hint) {
      hint.hidden = hasFile();
    }
  };

  input.addEventListener("change", ready);

  form.addEventListener("submit", (event) => {
    if (!hasFile()) {
      event.preventDefault();
      ready();
      return;
    }
    // Disabled after the submit has started, so the form is still sent.
    button.disabled = true;
    const bar = document.createElement("progress");
    bar.setAttribute("aria-hidden", "true");
    const text = document.createElement("span");
    text.textContent = progress.dataset.message;
    progress.replaceChildren(bar, text);
    progress.classList.add("upload-progress-active");
  });

  // Coming back with the browser's back button shows the page from its cache.
  window.addEventListener("pageshow", ready);
  ready();
});
