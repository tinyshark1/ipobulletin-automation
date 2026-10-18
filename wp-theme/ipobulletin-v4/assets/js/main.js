/**
 * IPO Bulletin v4 Main Client Script
 * Handles dark mode toggle, mobile navigation, and Option B feedback AJAX.
 */
document.addEventListener('DOMContentLoaded', function () {
  // 1. Dark Mode Toggle
  var themeToggle = document.getElementById('theme-toggle');
  var currentTheme = localStorage.getItem('ipob_theme') || 'light';
  document.documentElement.setAttribute('data-theme', currentTheme);

  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      var nextTheme = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', nextTheme);
      localStorage.setItem('ipob_theme', nextTheme);
    });
  }

  // 2. Mobile Menu Toggle
  var menuBtn = document.getElementById('mobile-menu-btn');
  var nav = document.querySelector('.header-nav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () {
      nav.style.display = (nav.style.display === 'flex') ? 'none' : 'flex';
      nav.style.flexDirection = 'column';
      nav.style.position = 'absolute';
      nav.style.top = '64px';
      nav.style.left = '0';
      nav.style.right = '0';
      nav.style.background = 'var(--bg-surface)';
      nav.style.padding = '16px';
      nav.style.borderBottom = '1px solid var(--border-color)';
    });
  }

  // 3. Option B Feedback Handlers (Was this helpful?)
  var feedbackWidget = document.getElementById('article-feedback-widget');
  if (feedbackWidget && typeof ipobSettings !== 'undefined') {
    var postId = feedbackWidget.getAttribute('data-post-id');
    var btnYes = document.getElementById('feedback-yes-btn');
    var btnNo = document.getElementById('feedback-no-btn');
    var statusMsg = document.getElementById('feedback-status-msg');

    function sendVote(vote) {
      var data = new FormData();
      data.append('action', 'ipob_article_feedback');
      data.append('post_id', postId);
      data.append('vote', vote);
      data.append('nonce', ipobSettings.nonce);

      fetch(ipobSettings.ajaxUrl, { method: 'POST', body: data })
        .then(function (r) { return r.json(); })
        .then(function (resp) {
          if (resp.success) {
            btnYes.disabled = true;
            btnNo.disabled = true;
            statusMsg.textContent = '✓ ' + (resp.data && resp.data.message ? resp.data.message : 'Thank you for your feedback!');
            statusMsg.style.color = 'var(--brand-accent)';
            statusMsg.style.display = 'inline';
          } else {
            statusMsg.textContent = resp.data && resp.data.message ? resp.data.message : 'Feedback error.';
            statusMsg.style.color = '#ef4444';
            statusMsg.style.display = 'inline';
          }
        })
        .catch(function () {});
    }

    if (btnYes) btnYes.addEventListener('click', function () { sendVote('yes'); });
    if (btnNo) btnNo.addEventListener('click', function () { sendVote('no'); });

    // Question form submission
    var submitQBtn = document.getElementById('submit-question-btn');
    var qEmail = document.getElementById('question-email');
    var qText = document.getElementById('question-text');
    var qStatus = document.getElementById('question-status-msg');

    if (submitQBtn && qText) {
      submitQBtn.addEventListener('click', function () {
        var questionVal = qText.value.trim();
        if (!questionVal) {
          qText.focus();
          return;
        }

        var qData = new FormData();
        qData.append('action', 'ipob_ask_question');
        qData.append('post_id', postId);
        qData.append('email', qEmail ? qEmail.value.trim() : '');
        qData.append('question', questionVal);
        qData.append('nonce', ipobSettings.nonce);

        fetch(ipobSettings.ajaxUrl, { method: 'POST', body: qData })
          .then(function (r) { return r.json(); })
          .then(function (resp) {
            if (resp.success) {
              qText.value = '';
              submitQBtn.disabled = true;
              qStatus.textContent = resp.data && resp.data.message ? resp.data.message : 'Thanks — we read every question; answers may appear in a future update.';
              qStatus.style.color = 'var(--brand-accent)';
              qStatus.style.display = 'inline';
            } else {
              qStatus.textContent = resp.data && resp.data.message ? resp.data.message : 'Submission failed.';
              qStatus.style.color = '#ef4444';
              qStatus.style.display = 'inline';
            }
          })
          .catch(function () {});
      });
    }
  }
});
