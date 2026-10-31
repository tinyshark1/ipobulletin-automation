(function () {
'use strict';
var isMobile = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;
var currentTerm = null;
var hideTimer = null;
var card = document.createElement('div');
card.className = 'ipob-glossary-card';
card.setAttribute('role', 'tooltip');
card.setAttribute('aria-hidden', 'true');
card.innerHTML =
'<div class="ipob-card-inner">' +
'  <button type="button" class="ipob-card-close" aria-label="Close" tabindex="0">&times;</button>' +
'  <div class="ipob-card-title"></div>' +
'  <div class="ipob-card-badge" style="display:none;"></div>' +
'  <div class="ipob-card-short"></div>' +
'  <div class="ipob-card-footer"></div>' +
'</div>';
document.body.appendChild(card);
function findData(slug) {
var el = document.querySelector('.ipob-term-data[data-term="' + slug + '"]');
if (el) {
var shortEl = el.querySelector('.ipob-term-short');
return { title: el.getAttribute('data-title') || '', shortText: shortEl ? shortEl.textContent : '', kind: el.getAttribute('data-kind') || 'term' };
}
if (window.IPOB_GLOSSARY_TERMS && window.IPOB_GLOSSARY_TERMS[slug]) {
var it = window.IPOB_GLOSSARY_TERMS[slug];
return { title: it.title || '', shortText: it.short || '', kind: it.kind || 'term', url: it.url || '' };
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
var u = link.getAttribute('href') || (d && d.url) || '#';
card.querySelector('.ipob-card-footer').innerHTML = '<a href="' + u + '" class="ipob-card-readmore">Read full entry &rarr;</a>';
card.setAttribute('aria-hidden', 'false');
positionCard(link);
currentTerm = slug;
}
function hideCard() { card.setAttribute('aria-hidden', 'true'); currentTerm = null; }
function cancelHide() { if (hideTimer) { clearTimeout(hideTimer); hideTimer = null; } }
function scheduleHide() { cancelHide(); hideTimer = setTimeout(hideCard, 180); }
card.addEventListener('mouseenter', cancelHide);
card.addEventListener('mouseleave', function () { if (!isMobile) scheduleHide(); });
document.addEventListener('mouseover', function (e) {
var l = e.target && e.target.closest ? e.target.closest('.ipob-term, [data-term], a[href*="/glossary/"]') : null;
if (l) {
cancelHide();
var slug = l.getAttribute('data-term');
if (currentTerm === slug && card.getAttribute('aria-hidden') === 'false') return;
showCard(l);
} else if (!card.contains(e.target) && !isMobile) scheduleHide();
}, true);
document.addEventListener('focusin', function (e) {
var l = e.target && e.target.closest ? e.target.closest('.ipob-term, [data-term], a[href*="/glossary/"]') : null;
if (l) { cancelHide(); showCard(l); }
});
document.addEventListener('focusout', function (e) {
setTimeout(function () {
if (!card.contains(document.activeElement) && (!document.activeElement || !document.activeElement.closest('.ipob-term, [data-term]'))) hideCard();
}, 20);
});
function handleTapOrClick(e) {
var l = e.target && e.target.closest ? e.target.closest('.ipob-term, [data-term]') : null;
if (l && (isMobile || e.type === 'touchend')) {
var s = l.getAttribute('data-term');
if (currentTerm !== s || card.getAttribute('aria-hidden') !== 'false') {
if (e.cancelable) e.preventDefault();
showCard(l);
}
} else if (!card.contains(e.target)) hideCard();
}
document.addEventListener('touchend', handleTapOrClick, { passive: false });
document.addEventListener('click', handleTapOrClick, true);
card.querySelector('.ipob-card-close').addEventListener('click', function (e) { e.stopPropagation(); hideCard(); });
document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && card.getAttribute('aria-hidden') === 'false') hideCard(); });
window.addEventListener('scroll', function () { if (isMobile && card.getAttribute('aria-hidden') === 'false') hideCard(); }, { passive: true });
})();
