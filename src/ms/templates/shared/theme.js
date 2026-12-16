(function () {
  var root = document.documentElement;
  try { var t = localStorage.getItem('theme'); if (t) root.dataset.theme = t; } catch (e) {}
  // follows the OS until toggled, then remembered
  document.addEventListener('DOMContentLoaded', function () {
    var btn = document.getElementById('toggle-theme');
    if (!btn) return;
    btn.onclick = function () {
      var dark = root.dataset.theme ? root.dataset.theme === 'dark'
                                    : window.matchMedia('(prefers-color-scheme: dark)').matches;
      root.dataset.theme = dark ? 'light' : 'dark';
      try { localStorage.setItem('theme', root.dataset.theme); } catch (e) {}
    };
  });
})();
