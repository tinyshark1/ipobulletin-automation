/**
 * IPOB Reader Accounts & Moderation Script
 */
(function() {
  'use strict';

  document.addEventListener('DOMContentLoaded', function() {
    var modal = document.getElementById('ipob-auth-modal');
    var closeBtn = document.getElementById('ipob-modal-close-btn');
    var step1 = document.getElementById('ipob-auth-step-1');
    var step2 = document.getElementById('ipob-auth-step-2');
    var requestForm = document.getElementById('ipob-request-otp-form');
    var verifyForm = document.getElementById('ipob-verify-otp-form');
    var reqNotice = document.getElementById('ipob-request-notice');
    var verNotice = document.getElementById('ipob-verify-notice');
    var targetEmailSpan = document.getElementById('ipob-target-email-display');
    var otpInput = document.getElementById('ipob-otp-input');
    var currentEmail = '';

    window.ipobTurnstileToken = '';
    window.ipobTurnstileSiteKey = '';
    window.ipobTurnstileWidgetId = null;

    // Dynamically load Turnstile API script if needed
    function loadTurnstileScript(cb) {
      if (window.turnstile) {
        return cb();
      }
      var existing = document.getElementById('ipob-turnstile-script');
      if (existing) {
        existing.addEventListener('load', cb);
        return;
      }
      var script = document.createElement('script');
      script.id = 'ipob-turnstile-script';
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.async = true;
      script.defer = true;
      script.onload = cb;
      document.head.appendChild(script);
    }

    // Uncached config loader: loads fresh nonce and Turnstile site key via REST
    function loadAuthModalConfig(cb) {
      var configUrl = (typeof ipobAccountsSettings !== 'undefined' && ipobAccountsSettings.restConfigUrl) ?
                      ipobAccountsSettings.restConfigUrl : '/wp-json/ipob-accounts/v1/config';

      fetch(configUrl, { cache: 'no-store' })
        .then(function(r) { return r.json(); })
        .then(function(data) {
          if (data && data.nonce && typeof ipobAccountsSettings !== 'undefined') {
            ipobAccountsSettings.nonce = data.nonce;
          }
          if (data && data.turnstile_site_key) {
            window.ipobTurnstileSiteKey = data.turnstile_site_key;
            renderDynamicTurnstile(data.turnstile_site_key);
          } else {
            window.ipobTurnstileSiteKey = '';
            var submitBtn = document.getElementById('ipob-btn-send-otp');
            if (submitBtn) submitBtn.disabled = false;
          }
          if (cb) cb(data);
        })
        .catch(function(err) {
          // Fallback to localized key/nonce if REST fails
          if (typeof ipobAccountsSettings !== 'undefined' && ipobAccountsSettings.turnstileKey) {
            window.ipobTurnstileSiteKey = ipobAccountsSettings.turnstileKey;
            renderDynamicTurnstile(ipobAccountsSettings.turnstileKey);
          }
          if (cb) cb(null);
        });
    }

    // Render Turnstile explicitly into the dynamic container
    function renderDynamicTurnstile(siteKey) {
      var container = document.getElementById('ipob-turnstile-container');
      var submitBtn = document.getElementById('ipob-btn-send-otp');
      if (!container || !siteKey) return;

      // Keep button disabled until verification callback fires
      if (submitBtn) {
        submitBtn.disabled = true;
      }
      window.ipobTurnstileToken = '';

      loadTurnstileScript(function() {
        if (!window.turnstile || typeof window.turnstile.render !== 'function') return;

        // If widget already rendered, reset it
        if (window.ipobTurnstileWidgetId !== null) {
          try {
            window.turnstile.reset(window.ipobTurnstileWidgetId);
            return;
          } catch(e) {}
        }

        container.innerHTML = '';
        try {
          window.ipobTurnstileWidgetId = window.turnstile.render(container, {
            sitekey: siteKey,
            theme: 'auto',
            callback: function(token) {
              window.ipobTurnstileToken = token;
              var btn = document.getElementById('ipob-btn-send-otp');
              if (btn) btn.disabled = false;
              if (reqNotice) reqNotice.style.display = 'none';
            },
            'error-callback': function() {
              window.ipobTurnstileToken = '';
              var btn = document.getElementById('ipob-btn-send-otp');
              if (btn) btn.disabled = true;
              showNotice(reqNotice, 'Security verification failed to load. Please refresh.', 'error');
            },
            'expired-callback': function() {
              window.ipobTurnstileToken = '';
              var btn = document.getElementById('ipob-btn-send-otp');
              if (btn) btn.disabled = true;
            }
          });
        } catch(e) {}
      });
    }

    // Modal controls
    window.ipobOpenAuthModal = function() {
      if (modal) {
        modal.classList.add('is-active');
        if (step1 && step2) {
          step1.style.display = 'block';
          step2.style.display = 'none';
        }
        var emailInp = document.getElementById('ipob-auth-email');
        if (emailInp) setTimeout(function() { emailInp.focus(); }, 150);
        // Refresh uncached config (nonce + Turnstile key) immediately when modal opens
        loadAuthModalConfig();
      }
    };

    window.ipobCloseAuthModal = function() {
      if (modal) modal.classList.remove('is-active');
    };

    if (closeBtn) closeBtn.addEventListener('click', window.ipobCloseAuthModal);

    // Close when clicking backdrop
    if (modal) {
      modal.addEventListener('click', function(e) {
        if (e.target === modal) window.ipobCloseAuthModal();
      });
    }

    // Attach to any open buttons
    var openBtns = document.querySelectorAll('.js-ipob-open-auth');
    openBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        window.ipobOpenAuthModal();
      });
    });

    // 1. Submit Request OTP Form
    if (requestForm && typeof ipobAccountsSettings !== 'undefined') {
      requestForm.addEventListener('submit', function(e) {
        e.preventDefault();
        var email = document.getElementById('ipob-auth-email').value.trim();
        var displayName = document.getElementById('ipob-auth-name') ? document.getElementById('ipob-auth-name').value.trim() : '';
        var consent = document.getElementById('ipob-auth-consent');
        var newsletter = document.getElementById('ipob-auth-newsletter');
        var submitBtn = document.getElementById('ipob-btn-send-otp');

        if (!consent || !consent.checked) {
          showNotice(reqNotice, 'Please agree to the Terms of Service and Privacy Policy.', 'error');
          return;
        }

        var turnstileToken = window.ipobTurnstileToken || '';
        var cfInput = requestForm.querySelector('[name="cf-turnstile-response"]');
        if (!turnstileToken && cfInput) turnstileToken = cfInput.value;

        // If Turnstile is active but token is empty, strictly require verification
        if (window.ipobTurnstileSiteKey && !turnstileToken) {
          showNotice(reqNotice, 'Please complete the security check.', 'error');
          submitBtn.disabled = true;
          return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = 'Sending Code...';
        showNotice(reqNotice, '', '');

        var fd = new FormData();
        fd.append('action', 'ipob_request_otp');
        fd.append('email', email);
        fd.append('display_name', displayName);
        fd.append('turnstile_token', turnstileToken);
        fd.append('newsletter_opt_in', newsletter && newsletter.checked ? '1' : '0');
        fd.append('consent', consent && consent.checked ? '1' : '0');
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.text(); })
          .then(function(text) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Send Verification Code';
            if (window.turnstile && window.ipobTurnstileWidgetId !== null) {
              try { window.turnstile.reset(window.ipobTurnstileWidgetId); } catch(e) {}
            }
            window.ipobTurnstileToken = '';
            if (window.ipobTurnstileSiteKey) {
              submitBtn.disabled = true;
            }
            if (text === '-1' || text === '0') {
              // Expired nonce: fetch fresh nonce and ask user to retry
              loadAuthModalConfig(function() {
                showNotice(reqNotice, 'Security token refreshed. Please click Send Verification Code again.', 'error');
              });
              return;
            }
            try {
              var resp = JSON.parse(text);
              if (resp.success) {
                currentEmail = email;
                if (targetEmailSpan) targetEmailSpan.textContent = email;
                step1.style.display = 'none';
                step2.style.display = 'block';
                if (otpInput) {
                  otpInput.value = '';
                  otpInput.focus();
                }
                showNotice(verNotice, resp.data.message || 'Verification code sent!', 'success');
              } else {
                showNotice(reqNotice, resp.data.message || 'Failed to send verification code.', 'error');
              }
            } catch (err) {
              showNotice(reqNotice, 'Server returned unexpected response. Please try again.', 'error');
            }
          })
          .catch(function() {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Send Verification Code';
            if (window.turnstile && typeof window.turnstile.reset === 'function') {
              try { window.turnstile.reset(); } catch(e) {}
            }
            showNotice(reqNotice, 'Network error. Please try again.', 'error');
          });
      });
    }

    // 2. Submit Verify OTP Form
    if (verifyForm && typeof ipobAccountsSettings !== 'undefined') {
      verifyForm.addEventListener('submit', function(e) {
        e.preventDefault();
        var otpCode = otpInput ? otpInput.value.replace(/\D/g, '') : '';
        var verifyBtn = document.getElementById('ipob-btn-verify-otp');

        if (otpCode.length !== 6) {
          showNotice(verNotice, 'Please enter all 6 digits.', 'error');
          return;
        }

        verifyBtn.disabled = true;
        verifyBtn.textContent = 'Verifying...';

        var fd = new FormData();
        fd.append('action', 'ipob_verify_otp');
        fd.append('email', currentEmail);
        fd.append('otp', otpCode);
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.text(); })
          .then(function(text) {
            if (text === '-1' || text === '0') {
              verifyBtn.disabled = false;
              verifyBtn.textContent = 'Verify & Log In';
              refreshNonce(function() {
                showNotice(verNotice, 'Security token refreshed. Please click Verify & Log In again.', 'error');
              });
              return;
            }
            try {
              var resp = JSON.parse(text);
              if (resp.success) {
                showNotice(verNotice, 'Authenticated! Redirecting...', 'success');
                setTimeout(function() {
                  window.location.reload();
                }, 800);
              } else {
                verifyBtn.disabled = false;
                verifyBtn.textContent = 'Verify & Log In';
                showNotice(verNotice, resp.data.message || 'Invalid code.', 'error');
              }
            } catch (err) {
              verifyBtn.disabled = false;
              verifyBtn.textContent = 'Verify & Log In';
              showNotice(verNotice, 'Server error verifying code. Please try again.', 'error');
            }
          })
          .catch(function() {
            verifyBtn.disabled = false;
            verifyBtn.textContent = 'Verify & Log In';
            showNotice(verNotice, 'Network error. Please try again.', 'error');
          });
      });
    }

    // Helper: Refresh security nonce if cached page expired
    function refreshNonce(cb) {
      fetch(ipobAccountsSettings.ajaxUrl + '?action=ipob_get_auth_nonce')
        .then(function(r) { return r.json(); })
        .then(function(resp) {
          if (resp && resp.success && resp.data && resp.data.nonce) {
            ipobAccountsSettings.nonce = resp.data.nonce;
            if (cb) cb(resp.data.nonce);
          }
        })
        .catch(function() {});
    }

    // Helper: Show notice
    function showNotice(el, msg, type) {
      if (!el) return;
      if (!msg) {
        el.style.display = 'none';
        return;
      }
      el.className = 'ipob-notice ' + (type === 'success' ? 'ipob-notice-success' : 'ipob-notice-error');
      el.textContent = msg;
      el.style.display = 'block';
    }

    // 3. Profile actions (Display name, Alerts, Account deletion)
    var nameForm = document.getElementById('ipob-update-name-form');
    if (nameForm && typeof ipobAccountsSettings !== 'undefined') {
      nameForm.addEventListener('submit', function(e) {
        e.preventDefault();
        var input = document.getElementById('ipob-display-name-input');
        var msg = document.getElementById('name-feedback-msg');
        var btn = document.getElementById('btn-save-name');
        if (!input) return;

        btn.disabled = true;
        var fd = new FormData();
        fd.append('action', 'ipob_update_display_name');
        fd.append('display_name', input.value.trim());
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            btn.disabled = false;
            if (resp.success) {
              showNotice(msg, resp.data.message, 'success');
            } else {
              showNotice(msg, resp.data.message, 'error');
            }
          })
          .catch(function() {
            btn.disabled = false;
            showNotice(msg, 'Network error. Could not update name.', 'error');
          });
      });
    }

    var alertsToggle = document.getElementById('ipob-alerts-toggle');
    if (alertsToggle && typeof ipobAccountsSettings !== 'undefined') {
      alertsToggle.addEventListener('change', function() {
        var msg = document.getElementById('alerts-feedback-msg');
        var fd = new FormData();
        fd.append('action', 'ipob_toggle_email_alerts');
        fd.append('enabled', alertsToggle.checked ? '1' : '0');
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            if (resp.success) {
              showNotice(msg, resp.data.message, 'success');
              setTimeout(function() { if (msg) msg.style.display = 'none'; }, 3000);
            }
          });
      });
    }

    // Delete Modal controls
    var openDelBtn = document.getElementById('btn-open-delete-modal');
    var delModal = document.getElementById('ipob-delete-modal');
    var cancelDelBtn = document.getElementById('btn-cancel-delete');
    var confirmDelBtn = document.getElementById('btn-confirm-delete');

    if (openDelBtn && delModal) {
      openDelBtn.addEventListener('click', function() {
        delModal.style.display = 'flex';
      });
    }

    if (cancelDelBtn && delModal) {
      cancelDelBtn.addEventListener('click', function() {
        delModal.style.display = 'none';
      });
    }

    if (confirmDelBtn && typeof ipobAccountsSettings !== 'undefined') {
      confirmDelBtn.addEventListener('click', function() {
        var confirmInput = document.getElementById('ipob-delete-confirm-input');
        var confirmVal = confirmInput ? confirmInput.value.trim() : '';

        if (confirmVal !== 'DELETE') {
          alert('Please type DELETE in the confirmation box to permanently delete your account.');
          if (confirmInput) confirmInput.focus();
          return;
        }

        confirmDelBtn.disabled = true;
        confirmDelBtn.textContent = 'Deleting Account...';

        var fd = new FormData();
        fd.append('action', 'ipob_delete_account');
        fd.append('confirm', 'DELETE');
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            if (resp.success) {
              window.location.href = resp.data.redirect_url || '/';
            } else {
              alert(resp.data.message || 'Could not delete account.');
              confirmDelBtn.disabled = false;
              confirmDelBtn.textContent = 'Yes, Delete Everything';
            }
          })
          .catch(function() {
            alert('Network error while deleting account.');
            confirmDelBtn.disabled = false;
            confirmDelBtn.textContent = 'Yes, Delete Everything';
          });
      });
    }

    // 4. Report comment handler
    var reportBtns = document.querySelectorAll('.js-ipob-report-comment');
    reportBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        var commentId = btn.getAttribute('data-comment-id');
        if (!commentId) return;

        if (!confirm('Flag this comment for editorial moderation?')) return;

        var fd = new FormData();
        fd.append('action', 'ipob_report_comment');
        fd.append('comment_id', commentId);
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            alert(resp.data.message || 'Report submitted.');
          });
      });
    });

    // 5. Report avatar handler
    var avatarReportBtns = document.querySelectorAll('.js-ipob-report-avatar');
    avatarReportBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        var commentId = btn.getAttribute('data-comment-id');
        var userId = btn.getAttribute('data-user-id');
        if (!commentId && !userId) return;

        if (!confirm('Flag this user profile picture for editorial moderation?')) return;

        var fd = new FormData();
        fd.append('action', 'ipob_report_avatar');
        if (commentId) fd.append('comment_id', commentId);
        if (userId) fd.append('target_user_id', userId);
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            alert(resp.data.message || 'Avatar report submitted.');
          });
      });
    });

    // 5. Built-in avatar selection
    var avatarBtns = document.querySelectorAll('.ipob-avatar-option-btn');
    var avatarMsg = document.getElementById('avatar-pick-feedback-msg');
    var currentAvatarImg = document.getElementById('profile-current-avatar-img');

    avatarBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        var avatarId = btn.getAttribute('data-avatar-id');
        if (!avatarId) return;

        avatarBtns.forEach(function(b) { b.classList.remove('is-selected'); });
        btn.classList.add('is-selected');

        var fd = new FormData();
        fd.append('action', 'ipob_select_builtin_avatar');
        fd.append('avatar_id', avatarId);
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            if (resp.success) {
              if (currentAvatarImg && resp.data.avatar_url) currentAvatarImg.src = resp.data.avatar_url;
              showNotice(avatarMsg, resp.data.message || 'Avatar updated!', 'success');
              setTimeout(function() { if (avatarMsg) avatarMsg.style.display = 'none'; }, 3000);
            } else {
              showNotice(avatarMsg, resp.data.message || 'Could not update avatar.', 'error');
            }
          })
          .catch(function() {
            showNotice(avatarMsg, 'Network error updating avatar.', 'error');
          });
      });
    });

    // 6. Custom avatar photo upload
    var uploadForm = document.getElementById('ipob-avatar-upload-form');
    var uploadInput = document.getElementById('ipob-avatar-file-input');
    var uploadBtn = document.getElementById('btn-upload-photo');
    var uploadMsg = document.getElementById('upload-feedback-msg');

    if (uploadForm && uploadInput && typeof ipobAccountsSettings !== 'undefined') {
      uploadForm.addEventListener('submit', function(e) {
        e.preventDefault();
        if (!uploadInput.files || uploadInput.files.length === 0) {
          showNotice(uploadMsg, 'Please select an image file first.', 'error');
          return;
        }

        var file = uploadInput.files[0];
        if (file.size > 2097152) {
          showNotice(uploadMsg, 'Image exceeds 2 MB limit.', 'error');
          return;
        }

        uploadBtn.disabled = true;
        uploadBtn.textContent = 'Uploading...';
        showNotice(uploadMsg, '', '');

        var fd = new FormData();
        fd.append('action', 'ipob_upload_avatar');
        fd.append('avatar_photo', file);
        fd.append('nonce', ipobAccountsSettings.nonce);

        fetch(ipobAccountsSettings.ajaxUrl, { method: 'POST', body: fd })
          .then(function(r) { return r.json(); })
          .then(function(resp) {
            uploadBtn.disabled = false;
            uploadBtn.textContent = 'Upload Photo';
            if (resp.success) {
              if (currentAvatarImg && resp.data.avatar_url) currentAvatarImg.src = resp.data.avatar_url;
              showNotice(uploadMsg, resp.data.message, 'success');
              avatarBtns.forEach(function(b) { b.classList.remove('is-selected'); });
            } else {
              showNotice(uploadMsg, resp.data.message || 'Upload failed.', 'error');
            }
          })
          .catch(function() {
            uploadBtn.disabled = false;
            uploadBtn.textContent = 'Upload Photo';
            showNotice(uploadMsg, 'Network error during upload.', 'error');
          });
      });
    }
  });
})();
