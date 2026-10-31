(function () {
'use strict';

var activeLink = null;
var activeSlug = null;
var scrollStartY = 0;

var card = document.createElement('div');
card.className = 'ipob-glossary-card';
card.setAttribute('role', 'dialog');
card.setAttribute('aria-modal', 'false');
card.setAttribute('aria-labelledby', 'ipob-card-title');
card.setAttribute('aria-hidden', 'true');
card.innerHTML =
'<div class="ipob-card-inner">' +
'  <button type="button" class="ipob-card-close" aria-label="Close popover" tabindex="0">&times;</button>' +
'  <div class="ipob-card-title" id="ipob-card-title"></div>' +
'  <div class="ipob-card-badge" style="display:none;"></div>' +
'  <div class="ipob-card-short"></div>' +
'  <div class="ipob-card-footer"></div>' +
'</div>';
document.body.appendChild(card);

function findData(slug) {
  var el = document.querySelector('.ipob-term-data[data-term="' + slug + '"]');
  if (el) {
    var shortEl = el.querySelector('.ipob-term-short');
    return {
      title: el.getAttribute('data-title') || '',
      shortText: shortEl ? shortEl.textContent : '',
      kind: el.getAttribute('data-kind') || 'term'
    };
  }
  if (window.IPOB_GLOSSARY_TERMS && window.IPOB_GLOSSARY_TERMS[slug]) {
    var it = window.IPOB_GLOSSARY_TERMS[slug];
    return {
      title: it.title || '',
      shortText: it.short || '',
      kind: it.kind || 'term',
      url: it.url || ''
    };
  }
  return null;
}

function positionCard(link) {
  var rect = link.getBoundingClientRect();
  var cardRect = card.getBoundingClientRect();
  var top = rect.bottom + 6;
  if (top + cardRect.height > window.innerHeight - 10 && rect.top > cardRect.height + 20) {
    top = rect.top - cardRect.height - 6;
  }
  var left = rect.left;
  if (left + cardRect.width > window.innerWidth - 10) {
    left = window.innerWidth - cardRect.width - 10;
  }
  card.style.left = Math.max(10, Math.round(left)) + 'px';
  card.style.top = Math.max(10, Math.round(top)) + 'px';
}

function showCard(link) {
  var slug = link.getAttribute('data-term');
  if (!slug) {
    var href = link.getAttribute('href') || '';
    var m = href.match(/\/glossary\/([a-z0-9\-]+)/i);
    if (m) slug = m[1];
  }
  if (!slug) return;

  if (activeLink && activeLink !== link) {
    activeLink.setAttribute('aria-expanded', 'false');
  }

  var d = findData(slug);
  var title = (d && d.title) ? d.title : link.textContent.trim();
  var shortText = (d && d.shortText) ? d.shortText : '';
  var kind = (d && d.kind) ? d.kind : (link.getAttribute('data-kind') || 'term');

  card.querySelector('.ipob-card-title').textContent = title;
  card.querySelector('.ipob-card-short').textContent = shortText;

  var b = card.querySelector('.ipob-card-badge');
  if (kind === 'entity') { b.textContent = 'Entity'; b.style.display = ''; }
  else if (kind === 'phase') { b.textContent = 'Phase'; b.style.display = ''; }
  else if (kind === 'category') { b.textContent = 'Category'; b.style.display = ''; }
  else { b.style.display = 'none'; }

  var u = link.getAttribute('href') || (d && d.url) || ('/glossary/' + slug + '/');
  card.querySelector('.ipob-card-footer').innerHTML = '<a href="' + u + '" class="ipob-card-readmore">Read full definition &rarr;</a>';

  card.setAttribute('aria-hidden', 'false');
  positionCard(link);

  link.setAttribute('aria-expanded', 'true');
  activeLink = link;
  activeSlug = slug;
  scrollStartY = window.scrollY || window.pageYOffset || 0;
}

function hideCard() {
  if (card.getAttribute('aria-hidden') === 'true') return;
  card.setAttribute('aria-hidden', 'true');
  if (activeLink) {
    activeLink.setAttribute('aria-expanded', 'false');
  }
  activeLink = null;
  activeSlug = null;
}

// Click/tap handler on terms and outside
document.addEventListener('click', function (e) {
  var termLink = e.target && e.target.closest ? e.target.closest('.ipob-term, [data-term]') : null;
  if (termLink) {
    e.preventDefault();
    e.stopPropagation();
    if (activeLink === termLink && card.getAttribute('aria-hidden') === 'false') {
      hideCard();
    } else {
      showCard(termLink);
    }
    return;
  }
  // Click on read full definition navigates normally (inside card)
  if (e.target && e.target.closest && e.target.closest('.ipob-card-readmore')) {
    return;
  }
  // Click inside the card does not close unless it is the close button
  if (card.contains(e.target)) {
    if (e.target.closest && e.target.closest('.ipob-card-close')) {
      e.preventDefault();
      e.stopPropagation();
      var prev = activeLink;
      hideCard();
      if (prev && typeof prev.focus === 'function') prev.focus();
    }
    return;
  }
  // Click anywhere else closes it
  hideCard();
});

// Keyboard navigation on terms and dialog
document.addEventListener('keydown', function (e) {
  var termLink = e.target && e.target.closest ? e.target.closest('.ipob-term, [data-term]') : null;
  if (termLink && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    if (activeLink === termLink && card.getAttribute('aria-hidden') === 'false') {
      hideCard();
    } else {
      showCard(termLink);
    }
    return;
  }
  if (e.key === 'Escape' && card.getAttribute('aria-hidden') === 'false') {
    var prev = activeLink;
    hideCard();
    if (prev && typeof prev.focus === 'function') prev.focus();
  }
});

// Close when scrolled by more than 10 pixels
window.addEventListener('scroll', function () {
  if (card.getAttribute('aria-hidden') === 'false') {
    var curY = window.scrollY || window.pageYOffset || 0;
    if (Math.abs(curY - scrollStartY) > 10) {
      hideCard();
    }
  }
}, { passive: true });

// Ensure terms have aria-haspopup="dialog" and aria-expanded="false" if rendered statically
document.addEventListener('DOMContentLoaded', function () {
  var terms = document.querySelectorAll('.ipob-term, [data-term]');
  for (var i = 0; i < terms.length; i++) {
    if (!terms[i].hasAttribute('aria-haspopup')) {
      terms[i].setAttribute('aria-haspopup', 'dialog');
    }
    if (!terms[i].hasAttribute('aria-expanded')) {
      terms[i].setAttribute('aria-expanded', 'false');
    }
    if (!terms[i].hasAttribute('tabindex') && terms[i].tagName !== 'A') {
      terms[i].setAttribute('tabindex', '0');
    }
  }
});
})();
