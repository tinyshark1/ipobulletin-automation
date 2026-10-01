/*
 * IPO Bulletin hub previews for the market ticker.
 * Hover (or keyboard focus) on a ticker item shows a small popover with our latest posts for that index,
 * stock or IPO and a link to its hub. On touch screens a tap opens a bottom sheet instead.
 * Nothing is fetched until a visitor interacts; a term with no posts, an error or a timeout shows nothing.
 * Config: window.ipobHubsTicker = { endpoint, selector, itemSelector, bases, home } (see includes/ticker.php).
 */
(function () {
	'use strict';
	var cfg = window.ipobHubsTicker;
	if (!cfg || !cfg.endpoint || !document.querySelector) { return; }

	var OPEN_DELAY = 120, CLOSE_DELAY = 220;
	var cache = {};
	var pop = null, backdrop = null, current = null, openTimer = null, closeTimer = null, seq = 0;
	var coarse = window.matchMedia && window.matchMedia('(hover: none), (pointer: coarse)');

	function isTouch() { return !!(coarse && coarse.matches); }

	function container(el) { return el && el.closest ? el.closest(cfg.selector) : null; }

	// Ticker item under `el` and the key used to look it up: "tax:slug" or "name:<label>".
	function itemFor(el) {
		var box = container(el);
		if (!box) { return null; }
		var item = el.closest('[data-ipob-term]');
		if (item && box.contains(item)) { return { el: item, key: 'term:' + item.getAttribute('data-ipob-term') }; }
		var a = el.closest('a[href]');
		if (a && box.contains(a)) {
			var k = hubKeyFromUrl(a.getAttribute('href'));
			if (k) { return { el: a, key: 'term:' + k }; }
		}
		item = cfg.itemSelector ? el.closest(cfg.itemSelector) : null;
		if (item && box.contains(item) && item !== box) {
			var label = item.getAttribute('data-ipob-name') || item.textContent || '';
			label = label.replace(/\s+/g, ' ').trim();
			if (label && label.length <= 120) { return { el: item, key: 'name:' + label }; }
		}
		return null;
	}

	function hubKeyFromUrl(href) {
		try {
			var u = new URL(href, window.location.href);
			if (u.host !== window.location.host) { return null; }
			var path = u.pathname;
			var home = cfg.home || '/';
			if (path.indexOf(home) !== 0) { return null; }
			var m = path.slice(home.length).match(/^([a-z]+)\/([a-z0-9-]+)\/?$/);
			return m && cfg.bases[m[1]] ? cfg.bases[m[1]] + ':' + m[2] : null;
		} catch (e) { return null; }
	}

	function load(key) {
		if (!cache[key]) {
			var q = key.indexOf('term:') === 0 ? 'term=' + encodeURIComponent(key.slice(5)) : 'name=' + encodeURIComponent(key.slice(5));
			var ctrl = window.AbortController ? new AbortController() : null;
			if (ctrl) { setTimeout(function () { ctrl.abort(); }, 5000); }           // slow API -> no popover
			cache[key] = fetch(cfg.endpoint + (cfg.endpoint.indexOf('?') < 0 ? '?' : '&') + q,
				{ credentials: 'omit', headers: { Accept: 'application/json' }, signal: ctrl ? ctrl.signal : undefined })
				.then(function (r) { return r.ok ? r.json() : null; })
				.then(function (d) { return d && d.url && d.name && d.posts && d.posts.length ? d : null; })   // empty -> no popover
				.catch(function () { return null; });
		}
		return cache[key];
	}

	function el(tag, cls, text) {
		var n = document.createElement(tag);
		if (cls) { n.className = cls; }
		if (text) { n.textContent = text; }
		return n;
	}

	function build(data, sheet) {
		if (!pop) {
			pop = el('div', 'ipob-hubpop');
			pop.id = 'ipob-hubpop';
			pop.setAttribute('role', 'dialog');
			pop.addEventListener('mouseenter', cancelClose);
			pop.addEventListener('mouseleave', scheduleClose);
			pop.addEventListener('keydown', onPopKey);
			document.body.appendChild(pop);
			backdrop = el('div', 'ipob-hubpop-backdrop');
			backdrop.addEventListener('click', function () { close(true); });
			document.body.appendChild(backdrop);
		}
		pop.textContent = '';
		pop.classList.toggle('ipob-hubpop--sheet', !!sheet);
		pop.setAttribute('aria-modal', sheet ? 'true' : 'false');
		var head = el('div', 'ipob-hubpop-head');
		var title = el('p', 'ipob-hubpop-title');
		title.id = 'ipob-hubpop-title';
		title.appendChild(el('span', 'ipob-hubpop-kind', data.kind));
		title.appendChild(document.createTextNode(' ' + data.name));
		head.appendChild(title);
		if (sheet) {
			var x = el('button', 'ipob-hubpop-close', '×');
			x.type = 'button';
			x.setAttribute('aria-label', 'Close');
			x.addEventListener('click', function () { close(true); });
			head.appendChild(x);
		}
		pop.appendChild(head);
		pop.setAttribute('aria-labelledby', 'ipob-hubpop-title');
		if (data.posts.length) {
			var ul = el('ul', 'ipob-hubpop-list');
			data.posts.slice(0, 5).forEach(function (p) {
				var li = el('li'), a = el('a', null, p.title);
				a.href = p.url;
				li.appendChild(a);
				if (p.date) { li.appendChild(el('span', 'ipob-hubpop-date', p.date)); }
				ul.appendChild(li);
			});
			pop.appendChild(ul);
		}
		var more = el('a', 'ipob-hubpop-more', 'Open ' + data.name + ' hub →');
		more.href = data.url;
		pop.appendChild(more);
	}

	function place(anchor) {
		pop.style.left = pop.style.top = '';
		if (pop.classList.contains('ipob-hubpop--sheet')) { return; }
		var r = anchor.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
		var vw = document.documentElement.clientWidth, vh = window.innerHeight;
		var left = Math.max(8, Math.min(r.left, vw - w - 8));
		var top = r.bottom + 6;
		if (top + h > vh - 8 && r.top - h - 6 > 8) { top = r.top - h - 6; }
		pop.style.left = left + 'px';
		pop.style.top = top + 'px';
	}

	function open(item, opts) {
		opts = opts || {};
		var my = ++seq;
		return load(item.key).then(function (data) {
			if (my !== seq || !data) { return; }
			if (current && current.el !== item.el) { release(); }
			current = item;
			var sheet = !!opts.sheet;
			build(data, sheet);
			pop.classList.add('is-open');
			backdrop.classList.toggle('is-open', sheet);
			item.el.setAttribute('aria-expanded', 'true');
			item.el.setAttribute('aria-controls', 'ipob-hubpop');
			var box = container(item.el);
			if (box) { box.classList.add('ipob-ticker-paused'); }
			place(item.el);
			if (sheet || opts.focus) {
				var first = pop.querySelector('a, button');
				if (first) { first.focus(); }
			}
		});
	}

	function release() {
		if (!current) { return; }
		current.el.setAttribute('aria-expanded', 'false');
		var box = container(current.el);
		if (box) { box.classList.remove('ipob-ticker-paused'); }
	}

	function close(returnFocus) {
		seq++;
		clearTimeout(openTimer);
		clearTimeout(closeTimer);
		if (!pop || !pop.classList.contains('is-open')) { release(); current = null; return; }
		var was = current;
		pop.classList.remove('is-open');
		backdrop.classList.remove('is-open');
		release();
		current = null;
		if (returnFocus && was && was.el.focus) { was.el.focus({ preventScroll: true }); }
	}

	function scheduleOpen(item, opts) {
		clearTimeout(openTimer);
		cancelClose();
		if (current && current.el === item.el && pop && pop.classList.contains('is-open')) { return; }
		openTimer = setTimeout(function () { open(item, opts); }, OPEN_DELAY);
	}

	function scheduleClose() {
		clearTimeout(openTimer);
		clearTimeout(closeTimer);
		closeTimer = setTimeout(function () { close(false); }, CLOSE_DELAY);
	}

	function cancelClose() { clearTimeout(closeTimer); }

	function focusables(root) {
		return Array.prototype.filter.call(
			root.querySelectorAll('a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"])'),
			function (n) { return !n.disabled && n.offsetParent !== null && !pop.contains(n); });
	}

	function onPopKey(e) {
		if (e.key === 'Escape') { e.preventDefault(); close(true); return; }
		if (e.key !== 'Tab' || !current) { return; }
		var links = pop.querySelectorAll('a, button');
		var first = links[0], last = links[links.length - 1];
		if (pop.classList.contains('ipob-hubpop--sheet')) {          // modal sheet: keep focus inside
			if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
			else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
			return;
		}
		if (e.shiftKey && document.activeElement === first) { e.preventDefault(); close(true); return; }
		if (!e.shiftKey && document.activeElement === last) {     // leave the popover to what follows the item
			e.preventDefault();
			var anchor = current.el, all = focusables(document), i = all.indexOf(anchor);
			close(false);
			var next = i >= 0 ? all[i + 1] : null;
			(next || anchor).focus();
		}
	}

	// Make name-only items reachable by keyboard and announce the popup.
	function prepare(item) {
		var n = item.el;
		if (n.getAttribute('aria-haspopup')) { return; }
		n.setAttribute('aria-haspopup', 'dialog');
		n.setAttribute('aria-expanded', 'false');
		if (!n.matches('a[href], button, [tabindex]') && !n.closest('[aria-hidden="true"]')) { n.setAttribute('tabindex', '0'); }
	}

	document.addEventListener('pointerover', function (e) {
		if (e.pointerType === 'touch' || isTouch()) { return; }
		var item = itemFor(e.target);
		if (item) { prepare(item); scheduleOpen(item); }
	});
	document.addEventListener('pointerout', function (e) {
		if (!current && !openTimer) { return; }
		var to = e.relatedTarget;
		if (to && pop && pop.contains(to)) { return; }
		var item = itemFor(e.target);
		if (item && (!to || !item.el.contains(to))) { scheduleClose(); }
	});
	document.addEventListener('focusin', function (e) {
		if (pop && pop.contains(e.target)) { cancelClose(); return; }
		var item = itemFor(e.target);
		if (item && !isTouch()) { prepare(item); scheduleOpen(item); }
		else if (current && pop && pop.classList.contains('is-open') && !pop.classList.contains('ipob-hubpop--sheet')) { close(false); }
	});
	document.addEventListener('keydown', function (e) {
		if (!current) {
			if ((e.key === 'Enter' || e.key === ' ') && !e.target.matches('a, button')) {
				var it = itemFor(e.target);
				if (it) { e.preventDefault(); prepare(it); open(it, { focus: true }); }
			}
			return;
		}
		if (e.key === 'Escape') { e.preventDefault(); close(true); return; }
		if (e.key === 'Tab' && !e.shiftKey && e.target === current.el && pop && pop.classList.contains('is-open')) {
			var first = pop.querySelector('a, button');
			if (first) { e.preventDefault(); first.focus(); }
		}
	});
	document.addEventListener('click', function (e) {
		if (pop && pop.contains(e.target)) { return; }
		var item = itemFor(e.target);
		if (item && isTouch()) {
			if (current && current.el === item.el && pop && pop.classList.contains('is-open')) { return; }
			e.preventDefault();                                       // first tap previews, the sheet links onward
			prepare(item);
			open(item, { sheet: true });
			return;
		}
		if (current && !(item && item.el === current.el)) { close(false); }
	}, true);
	window.addEventListener('resize', function () { if (current && pop) { place(current.el); } });
	window.addEventListener('scroll', function () { if (current && pop && !pop.classList.contains('ipob-hubpop--sheet')) { close(false); } }, { passive: true });
})();
