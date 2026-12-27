// Firebase Google sign-in using a full-page redirect (no popup to block/close).
import { initializeApp } from 'https://www.gstatic.com/firebasejs/13.2.0/firebase-app.js';
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
} from 'https://www.gstatic.com/firebasejs/13.2.0/firebase-auth.js';

const firebaseConfig = {
  apiKey: 'AIzaSyCxNoaPRhdSCQf2gf_WQE44_Rg-Z2zTYaY',
  authDomain: 'marget-2010d.firebaseapp.com',
  projectId: 'marget-2010d',
  storageBucket: 'marget-2010d.firebasestorage.app',
  messagingSenderId: '880933051327',
  appId: '1:880933051327:web:13c693ffb6362f13525f0a',
  measurementId: 'G-Q1YSQB4ZGX',
};

const auth = getAuth(initializeApp(firebaseConfig));
const provider = new GoogleAuthProvider();
provider.setCustomParameters({ prompt: 'select_account' });

function setBusy(busy) {
  const btn = document.getElementById('google-signin-btn');
  if (!btn) return;
  if (busy) {
    btn.dataset.originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = 'Connecting to Google…';
  } else {
    btn.disabled = false;
    btn.textContent = btn.dataset.originalText || btn.textContent;
  }
}

function showError(error) {
  console.error('[Firebase Auth]', error);
  const errorEl = document.getElementById('google-signin-error');
  const code = error?.code || '';
  let message = error?.message || 'Google sign-in could not be completed. Please try again.';
  if (code === 'auth/unauthorized-domain') {
    message = 'This website domain is not authorized in Firebase Authentication settings.';
  } else if (code === 'auth/operation-not-allowed' || code === 'auth/configuration-not-found') {
    message = 'Google sign-in is not enabled for this Firebase project.';
  } else if (code === 'auth/network-request-failed') {
    message = 'A network error interrupted Google sign-in. Check your connection and try again.';
  } else if (code === 'auth/redirect-cancelled-by-user') {
    message = 'Google sign-in was cancelled before it finished. Please try again.';
  }
  if (errorEl) {
    errorEl.textContent = message;
    errorEl.style.display = 'block';
  }
  setBusy(false);
}

function getCsrfToken() {
  const cookie = document.cookie.split('; ').find((part) => part.startsWith('csrftoken='));
  return cookie ? decodeURIComponent(cookie.slice('csrftoken='.length)) : '';
}

async function finishSignIn(user) {
  const idToken = await user.getIdToken();
  const response = await fetch('/auth/firebase/', {
    method: 'POST',
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCsrfToken(),
    },
    body: JSON.stringify({ id_token: idToken }),
  });

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error('The site returned an unreadable response. Please try again.');
  }
  if (!response.ok || !data.success || !data.redirect) {
    throw new Error(data.error || 'The site could not create your account session.');
  }
  window.location.assign(data.redirect);
}



async function signInWithGoogle() {
  const errorEl = document.getElementById('google-signin-error');

  if (errorEl) {
    errorEl.textContent = '';
    errorEl.style.display = 'none';
  }

  setBusy(true);

  try {
    const result = await signInWithPopup(auth, provider);

    await finishSignIn(result.user);

  } catch (error) {
    showError(error);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const btn = document.getElementById('google-signin-btn');

  if (btn) {
    btn.addEventListener('click', signInWithGoogle);
  }
});