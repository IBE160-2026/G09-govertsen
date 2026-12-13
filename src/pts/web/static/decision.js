// The change view's decision dialogs (UX: initial focus on Avbryt, Esc closes, focus
// returns to the opening button). <dialog> gives Esc and the focus trap; the autofocus
// attribute puts the focus on Avbryt. No text lives here.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("button[data-opens]").forEach((opener) => {
    const dialog = document.getElementById(opener.dataset.opens);
    if (!dialog) {
      return;
    }
    const confirm = dialog.querySelector('button[type="submit"]');
    opener.addEventListener("click", () => {
      confirm.disabled = false;
      dialog.showModal();
    });
    dialog.querySelector("[data-closes]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => opener.focus());
    // One decision per confirmation, also on a double click.
    dialog.querySelector("form").addEventListener("submit", () => {
      confirm.disabled = true;
    });
  });
});
