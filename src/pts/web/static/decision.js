// The change view's decision dialogs (UX: initial focus on Avbryt, Esc closes, focus
// returns to the opening button). <dialog> gives Esc and the focus trap; the autofocus
// attribute puts the focus on Avbryt. No text lives here.
"use strict";

// Coming back with the back button must not show a decided import's old view.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) {
    window.location.reload();
  }
});

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("button[data-opens]").forEach((opener) => {
    const dialog = document.getElementById(opener.dataset.opens);
    if (!dialog) {
      return;
    }
    const confirm = dialog.querySelector('button[type="submit"]');
    // Without this script the button stays disabled, with the reason beside it.
    opener.disabled = false;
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

  // Approval uses the saved conflict choices: it waits while the screen shows others.
  const unsaved = document.getElementById("unsaved-choices");
  const approve = document.querySelector('button[data-opens="approve-dialog"]');
  if (unsaved && approve && !approve.disabled) {
    const radios = [...document.querySelectorAll('#conflicts input[type="radio"]')];
    const check = () => {
      const changed = radios.some((radio) => radio.checked !== radio.defaultChecked);
      unsaved.hidden = !changed;
      approve.disabled = changed;
    };
    radios.forEach((radio) => radio.addEventListener("change", check));
    check(); // the browser may restore choices on reload
  }
});
