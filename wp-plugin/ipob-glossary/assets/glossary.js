/**
 * IPO Bulletin Glossary — card logic (v1.1.0)
 *
 * Uses data-term (not aria-describedby) to find short text.
 * Entity terms render a badge. Card max 280px, compact on mobile.
 */
(function () {
	'use strict';

	var isMobile = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;

	// Build the card once.
	var card = document.createElement('div');
	card.className = 'ipob-glossary-card';
	card.setAttribute('role', 'tooltip');
	card.setAttribute('aria-hidden', 'true');
	card.innerHTML =
		'<div class="ipob-card-inner">' +
		'  <button type="button" class="ipob-card-close" aria-label="Close" tabindex="-1">&times;</button>' +
		'  <div class="ipob-card-title"></div>' +
		'  <div class="ipob-card-badge"></div>' +
		'  <div class="ipob-card-short"></div>' +
		'  <div class="ipob-card-footer"></div>' +
		'</div>';
	document.body.appendChild(card);

	var currentTerm = null;

	function findData(termSlug) {
		return document.querySelector('.ipob-term-data[data-term="' + termSlug + '"]');
	}

	function positionCard(link) {
		var rect = link.getBoundingClientRect();
		var cardRect = card.getBoundingClientRect();
		var scrollTop = window.pageYOffset || document.documentElement.scrollTop;
		var scrollLeft = window.pageXOffset || document.documentElement.scrollLeft;

		var top = rect.bottom + scrollTop + 6;
		if (top + cardRect.height > window.innerHeight + scrollTop - 20 && rect.top > cardRect.height + 20) {
			top = rect.top + scrollTop - cardRect.height - 6;
		}
		var left = rect.left + scrollLeft;
		if (left + cardRect.width > window.innerWidth - 10) {
			left = window.innerWidth - cardRect.width - 10;
		}
		card.style.left = Math.max(10, left) + 'px';
		card.style.top = top + 'px';
	}

	function showCard(link) {
		var termSlug = link.getAttribute('data-term');
		var kind = link.getAttribute('data-kind') || 'term';
		var data = findData(termSlug);
		var title = link.textContent.trim();
		var shortText = '';
		var badgeText = '';

		if (data) {
			title = data.getAttribute('data-title') || title;
			var shortEl = data.querySelector('.ipob-term-short');
			shortText = shortEl ? shortEl.textContent : '';
		}

		if (kind === 'entity') {
			badgeText = 'Entity';
		} else if (kind === 'phase') {
			badgeText = 'Phase';
		} else if (kind === 'category') {
			badgeText = 'Category';
		}

		card.querySelector('.ipob-card-title').textContent = title;
		card.querySelector('.ipob-card-short').textContent = shortText;
		var badge = card.querySelector('.ipob-card-badge');
		if (badgeText) {
			badge.textContent = badgeText;
			badge.style.display = '';
		} else {
			badge.style.display = 'none';
		}

		var footer = card.querySelector('.ipob-card-footer');
		footer.innerHTML = '<a href="' + link.getAttribute('href') + '" class="ipob-card-readmore">Read full entry &rarr;</a>';

		positionCard(link);
		card.setAttribute('aria-hidden', 'false');
		currentTerm = termSlug;
	}

	function hideCard() {
		card.setAttribute('aria-hidden', 'true');
		currentTerm = null;
	}

	function isCardOrLink(target) {
		return card.contains(target) || target.classList.contains('ipob-term');
	}

	document.addEventListener('mouseover', function (e) {
		if (e.target && e.target.classList.contains('ipob-term')) {
			if (currentTerm === e.target.getAttribute('data-term')) return;
			showCard(e.target);
		} else if (!isCardOrLink(e.target) && !isMobile) {
			hideCard();
		}
	}, true);

	document.addEventListener('focusin', function (e) {
		if (e.target && e.target.classList.contains('ipob-term') && !isMobile) {
			showCard(e.target);
		}
	});

	document.addEventListener('click', function (e) {
		if (e.target && e.target.classList.contains('ipob-term')) {
			if (isMobile) {
				e.preventDefault();
				if (currentTerm === e.target.getAttribute('data-term')) {
					hideCard();
				} else {
					showCard(e.target);
				}
			}
		} else if (!isCardOrLink(e.target)) {
			hideCard();
		}
	}, true);

	card.querySelector('.ipob-card-close').addEventListener('click', function (e) {
		e.stopPropagation();
		hideCard();
	});

	document.addEventListener('keydown', function (e) {
		if (e.key === 'Escape' && card.getAttribute('aria-hidden') === 'false') {
			hideCard();
		}
	});

	window.addEventListener('scroll', function () {
		if (isMobile && card.getAttribute('aria-hidden') === 'false') {
			hideCard();
		}
	}, { passive: true });
})();
