/**
 * Client-side Authentication Handlers
 */

function initLogin() {
    const form = document.getElementById('login-form');
    const errorBox = document.getElementById('auth-error');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const identity = document.getElementById('identity').value.trim();
        const password = document.getElementById('password').value;

        // Clear error box
        errorBox.classList.add('hidden');
        errorBox.textContent = '';

        try {
            const response = await fetch('/api/auth/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ identity, password })
            });

            const data = await response.json();

            if (response.ok) {
                // Success: Redirect to dashboard home
                window.location.href = '/';
            } else {
                // Show error message
                errorBox.textContent = data.error || 'Login failed. Please try again.';
                errorBox.classList.remove('hidden');
            }
        } catch (err) {
            console.error('Error logging in:', err);
            errorBox.textContent = 'A connection error occurred. Please try again.';
            errorBox.classList.remove('hidden');
        }
    });
}

function initSignup() {
    const form = document.getElementById('signup-form');
    const errorBox = document.getElementById('auth-error');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const username = document.getElementById('username').value.trim();
        const email = document.getElementById('email').value.trim();
        const password = document.getElementById('password').value;

        errorBox.classList.add('hidden');
        errorBox.textContent = '';

        // No client-side minimum password length enforced per user preference

        try {
            const response = await fetch('/api/auth/signup', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ username, email, password })
            });

            const data = await response.json();

            if (response.ok) {
                // Success: server auto-authenticated the user, redirect to home
                window.location.href = '/';
            } else {
                errorBox.textContent = data.error || 'Signup failed. Please try again.';
                errorBox.classList.remove('hidden');
            }
        } catch (err) {
            console.error('Error signing up:', err);
            errorBox.textContent = 'A connection error occurred. Please try again.';
            errorBox.classList.remove('hidden');
        }
    });
}

async function logoutUser() {
    try {
        await fetch('/api/auth/logout', { method: 'POST' });
        window.location.href = '/login';
    } catch (err) {
        console.error('Error logging out:', err);
        // Fallback redirect
        window.location.href = '/login';
    }
}
