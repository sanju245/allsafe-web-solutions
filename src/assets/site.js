const menuButton = document.querySelector('.menu-toggle');
const mobileMenu = document.querySelector('#mobile-navigation');

function closeMobileMenu(restoreFocus = false) {
  if (!menuButton || !mobileMenu) return;
  menuButton.setAttribute('aria-expanded', 'false');
  mobileMenu.hidden = true;
  if (restoreFocus) menuButton.focus();
}

if (menuButton && mobileMenu) {
  // Keep this breakpoint in sync with the navigation styles in site-base.css.
  const mobileViewport = window.matchMedia('(max-width: 54rem)');
  mobileViewport.addEventListener('change', ({ matches }) => {
    if (!matches) closeMobileMenu();
  });

  menuButton.addEventListener('click', () => {
    const isOpen = menuButton.getAttribute('aria-expanded') === 'true';
    menuButton.setAttribute('aria-expanded', String(!isOpen));
    mobileMenu.hidden = isOpen;
  });

  mobileMenu.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => closeMobileMenu());
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && menuButton.getAttribute('aria-expanded') === 'true') {
      closeMobileMenu(true);
    }
  });
}

const form = document.querySelector('.request-form');
const status = form?.querySelector('.form-status');
const submitButton = form?.querySelector('button[type="submit"]');
const description = form?.querySelector('#message');

if (form && status && submitButton && description) {
  const ajaxUrl = new URL(form.action);
  ajaxUrl.pathname = '/ajax' + ajaxUrl.pathname;

  function showStatus(message, state) {
    status.textContent = message;
    status.dataset.state = state;
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (submitButton.disabled) return;

    const fields = new FormData(form);
    const submittedSnapshot = new URLSearchParams(fields).toString();
    const values = Object.fromEntries(Array.from(fields, ([name, value]) => [name, value.trim()]));
    if (!values['Website description']) {
      description.setCustomValidity('Please describe what you’d like on your website.');
      description.reportValidity();
      return;
    }
    if (!values['Current website']) delete values['Current website'];
    if (!values['Mobile number']) delete values['Mobile number'];
    values._subject = 'AllSafe demo request: ' + values['Business name'];

    submitButton.disabled = true;
    showStatus('Sending your request…', 'sending');
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 15000);

    try {
      const response = await fetch(ajaxUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(values),
        signal: controller.signal,
      });
      const result = await response.json();
      if (!response.ok || (result.success !== true && result.success !== 'true')) {
        throw new Error('Form receipt was not confirmed.');
      }

      // A visitor may have updated fields while the request was in flight.
      // Only reset when the current values still match the submitted snapshot.
      if (new URLSearchParams(new FormData(form)).toString() === submittedSnapshot) {
        form.reset();
        showStatus('Request sent. I’ll review your details and follow up by email.', 'success');
      } else {
        showStatus('Your original request was sent. Your newer edits are still here and have not been sent.', 'success');
      }
    } catch {
      showStatus('I couldn’t confirm your request was sent. Please try again or email Sanjay directly.', 'error');
    } finally {
      window.clearTimeout(timeout);
      submitButton.disabled = false;
    }
  });

  form.addEventListener('input', () => {
    description.setCustomValidity('');
    if (!submitButton.disabled) showStatus('', '');
  });
}
