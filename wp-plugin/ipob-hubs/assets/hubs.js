/* IPO Bulletin hubs: "Newest first" toggle for the story-so-far list (no dependencies). */
(function () {
  document.querySelectorAll('[data-ipob-toggle]').forEach(function (btn) {
    var section = btn.closest('.ipob-hub-posts');
    var list = section && section.querySelector('[data-ipob-list]');
    if (!list) { return; }
    btn.addEventListener('click', function () {
      var items = Array.prototype.slice.call(list.children).reverse();
      items.forEach(function (li) { list.appendChild(li); });
      var newest = btn.getAttribute('aria-pressed') !== 'true';
      btn.setAttribute('aria-pressed', newest ? 'true' : 'false');
      btn.textContent = newest ? 'Oldest first' : 'Newest first';
    });
  });
})();
