/* Authentication Module */

// Initialize authentication on page load
document.addEventListener('DOMContentLoaded', () => {
    checkAuthStatus();
    setupAuthFormListeners();
    setupPasswordToggles();
});

function checkAuthStatus() {
    const token = localStorage.getItem('access_token');
    if (token) {
        showPage('dashboard');
        updateUserDisplay();
    } else {
        showPage('login');
    }
}

function setupAuthFormListeners() {
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');

    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }

    if (registerForm) {
        registerForm.addEventListener('submit', handleRegister);
    }
}

async function handleLogin(e) {
    e.preventDefault();

    const form = e.currentTarget;
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value;
    const messageDiv = document.getElementById('loginMessage');
    const submitButton = form.querySelector('button[type="submit"]');

    if (!form.checkValidity()) {
        form.reportValidity();
        showAuthMessage('Please complete both login fields correctly.', 'error');
        return;
    }

    try {
        setButtonLoading(submitButton, true, 'Signing in…');
        showAuthMessage('Checking your account…', 'info');

        const response = await api.login(username, password);
        
        // Store authentication data
        api.setToken(response.access_token, response.role);

        messageDiv.textContent = 'Login successful! Redirecting...';
        messageDiv.className = 'success';

        // Redirect based on role
        setTimeout(() => {
            showPage('dashboard');
            updateUserDisplay();
        }, 500);

    } catch (error) {
        showAuthMessage(error.message || 'Login failed. Please try again.', 'error');
    } finally {
        setButtonLoading(submitButton, false);
    }
}

async function handleRegister(e) {
    e.preventDefault();

    const form = e.currentTarget;
    const submitButton = form.querySelector('button[type="submit"]');
    if (!form.checkValidity()) {
        form.reportValidity();
        showAuthMessage('Please correct the highlighted registration fields.', 'error');
        return;
    }

    const password = document.getElementById('regPassword').value;
    if (!/[A-Z]/.test(password) || !/[a-z]/.test(password) || !/\d/.test(password)) {
        showAuthMessage('Password must contain uppercase, lowercase, and a number.', 'error');
        document.getElementById('regPassword').focus();
        return;
    }

    const userData = {
        username: document.getElementById('regUsername').value.trim(),
        email: document.getElementById('regEmail').value.trim().toLowerCase(),
        first_name: document.getElementById('regFirstName').value.trim(),
        last_name: document.getElementById('regLastName').value.trim(),
        password,
        role: document.getElementById('regRole').value
    };

    const messageDiv = document.getElementById('loginMessage');

    try {
        setButtonLoading(submitButton, true, 'Creating account…');
        showAuthMessage('Validating your student account…', 'info');

        await api.register(userData);

        messageDiv.textContent = 'Registration successful! Please login with your credentials.';
        messageDiv.className = 'success';

        // Clear form
        document.getElementById('registerForm').reset();

        // Switch to login tab
        setTimeout(() => {
            switchTab('login');
        }, 1500);

    } catch (error) {
        showAuthMessage(error.message || 'Registration failed. Please try again.', 'error');
    } finally {
        setButtonLoading(submitButton, false);
    }
}

function showAuthMessage(text, type) {
    const messageDiv = document.getElementById('loginMessage');
    messageDiv.textContent = text;
    messageDiv.className = `message ${type}`;
    messageDiv.style.display = 'block';
}

function setButtonLoading(button, loading, loadingLabel = 'Please wait…') {
    if (!button) return;
    if (loading) {
        button.dataset.originalLabel = button.textContent;
        button.textContent = loadingLabel;
        button.disabled = true;
    } else {
        button.textContent = button.dataset.originalLabel || button.textContent;
        button.disabled = false;
    }
}

function setupPasswordToggles() {
    document.querySelectorAll('.password-toggle').forEach(button => {
        button.addEventListener('click', () => {
            const input = document.getElementById(button.dataset.target);
            if (!input) return;
            const showing = input.type === 'text';
            input.type = showing ? 'password' : 'text';
            button.setAttribute('aria-pressed', String(!showing));
            button.setAttribute('aria-label', showing ? 'Show password' : 'Hide password');
        });
    });
}

function switchTab(tab) {
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    const buttons = document.querySelectorAll('.tab-button');

    if (tab === 'login') {
        loginForm.style.display = 'flex';
        registerForm.style.display = 'none';
        buttons[0].classList.add('active');
        buttons[1].classList.remove('active');
        buttons[0].setAttribute('aria-selected', 'true');
        buttons[1].setAttribute('aria-selected', 'false');
    } else {
        loginForm.style.display = 'none';
        registerForm.style.display = 'flex';
        buttons[0].classList.remove('active');
        buttons[0].setAttribute('aria-selected', 'false');
        buttons[1].setAttribute('aria-selected', 'true');
        buttons[1].classList.add('active');
    }

    document.getElementById('loginMessage').style.display = 'none';
}

async function updateUserDisplay() {
    try {
        const profile = await api.getProfile();
        console.log('User profile:', profile);
        // You can update user info in header if needed
    } catch (error) {
        console.error('Failed to load profile:', error);
    }
}

function logout() {
    if (confirm('Are you sure you want to logout?')) {
        api.clearAuth();
        document.getElementById('loginForm').reset();
        document.getElementById('registerForm').reset();
        showPage('login');
        switchTab('login');
    }
}

function isAuthenticated() {
    return localStorage.getItem('access_token') !== null;
}

function getCurrentUserRole() {
    return localStorage.getItem('user_role');
}

function isStudent() {
    return getCurrentUserRole() === 'student';
}

function isCounselor() {
    return getCurrentUserRole() === 'counselor';
}

function isAdmin() {
    return getCurrentUserRole() === 'admin';
}

function isTeacher() {
    return getCurrentUserRole() === 'teacher';
}
