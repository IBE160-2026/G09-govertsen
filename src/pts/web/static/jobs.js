// Jobber: group headings open and close their group, and a click anywhere on a row opens
// the job (UX). Without JavaScript all groups are open and the Job ID link opens the job.
"use strict";

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("button.group-heading").forEach((button) => {
    button.addEventListener("click", () => {
      const open = button.getAttribute("aria-expanded") === "true";
      button.setAttribute("aria-expanded", String(!open));
      button.closest("tbody").querySelectorAll("tr.job-row").forEach((row) => {
        row.hidden = open;
      });
    });
  });

  document.querySelectorAll("tr.job-row").forEach((row) => {
    row.addEventListener("click", (event) => {
      // A link handles itself, and marking text is not a click on the row.
      const modified = event.ctrlKey || event.metaKey || event.shiftKey;
      if (!modified && !event.target.closest("a") && !String(window.getSelection())) {
        window.location.assign(row.dataset.href);
      }
    });
  });
});
