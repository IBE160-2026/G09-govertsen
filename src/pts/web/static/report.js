// The print button of the progress report (PRD FR-35). Without a script the button stays
// hidden and the browser's own print command does the same.
document.querySelectorAll("[data-print]").forEach((button) => {
  button.hidden = false;
  button.addEventListener("click", () => window.print());
});
