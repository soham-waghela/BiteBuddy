(function () {
  var root = document.documentElement;

  function systemTheme() {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function currentTheme() {
    return root.getAttribute("data-theme") || systemTheme();
  }

  function updateButton() {
    var label = document.getElementById("theme-label");
    var icon = document.getElementById("theme-icon");
    if (!label || !icon) return;
    var dark = currentTheme() === "dark";
    label.textContent = dark ? "Light" : "Dark";
    icon.textContent = dark ? "☀️" : "🌙";
  }

  try {
    var saved = localStorage.getItem("theme");
    if (saved === "light" || saved === "dark") {
      root.setAttribute("data-theme", saved);
    }
  } catch (e) {}

  document.addEventListener("DOMContentLoaded", function () {
    var button = document.getElementById("theme-toggle");
    if (!button) return;
    updateButton();
    button.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("theme", next);
      } catch (e) {}
      updateButton();
    });
  });
})();