/* UI Module */

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeUI();
    checkAuthStatus();
});

function initializeUI() {
    // Setup page navigation
    setupSidebarListeners();
    updateRoleNavigation();
    
    // Initialize modules
    initializeChatbot();
}

function setupSidebarListeners() {
    // This is handled by onclick handlers in the nav menu
}

function showPage(pageName) {
    const role = getCurrentUserRole();
    if (pageName === 'assessments' && role !== 'student') {
        pageName = 'dashboard';
    }
    if (pageName === 'users' && role !== 'admin') {
        pageName = 'dashboard';
    }

    updateRoleNavigation();

    // Hide all pages
    const pages = document.querySelectorAll('.page');
    pages.forEach(page => {
        page.classList.remove('active');
    });

    // Show selected page
    const page = document.getElementById(pageName + 'Page');
    if (page) {
        page.classList.add('active');
        document.body.classList.toggle('auth-mode', pageName === 'login');

        // Load data based on page
        if (pageName === 'dashboard') {
            loadDashboard();
        } else if (pageName === 'chatbot') {
            initializeChatbot();
        } else if (pageName === 'profile') {
            loadProfile();
        } else if (pageName === 'assessments') {
            loadAssessmentHistory();
        } else if (pageName === 'users') {
            loadAdminUsers();
        }
    } else {
        console.error(`Page not found: ${pageName}Page`);
        showPage('dashboard');
    }
}

function updateRoleNavigation() {
    const role = getCurrentUserRole();
    const assessmentsItem = document.getElementById('assessmentsNavItem');
    const usersItem = document.getElementById('usersNavItem');

    if (assessmentsItem) assessmentsItem.hidden = role !== 'student';
    if (usersItem) usersItem.hidden = role !== 'admin';
}

async function loadProfile() {
    try {
        const profile = await api.getProfile();

        document.getElementById('profileUsername').value = profile.username;
        document.getElementById('profileEmail').value = profile.email;
        document.getElementById('profileFirstName').value = profile.first_name;
        document.getElementById('profileLastName').value = profile.last_name;
        document.getElementById('profileRole').value = profile.role;

    } catch (error) {
        console.error('Failed to load profile:', error);
        alert('Failed to load profile: ' + error.message);
    }
}

async function updateProfile() {
    try {
        const updates = {
            first_name: document.getElementById('profileFirstName').value,
            last_name: document.getElementById('profileLastName').value
        };

        await api.updateProfile(updates);
        alert('Profile updated successfully!');

    } catch (error) {
        console.error('Failed to update profile:', error);
        alert('Failed to update profile: ' + error.message);
    }
}

// Utility functions

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatDateTime(dateString) {
    return formatDate(dateString) + ' ' + formatTime(dateString);
}

// Show notification
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 1rem;
        background: white;
        border-radius: 4px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 9999;
        animation: slideIn 0.3s ease-out;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Add styles for animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }

    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// Handle window resize for responsive design
window.addEventListener('resize', () => {
    // You can add responsive behavior here if needed
});

// Prevent default form submission
document.addEventListener('submit', (e) => {
    if (e.target.id === 'chatForm' || 
        e.target.id === 'assessmentForm' ||
        e.target.id === 'loginForm' ||
        e.target.id === 'registerForm') {
        // These are handled by their specific handlers
    }
});

// Global error handler
window.addEventListener('error', (event) => {
    console.error('Global error:', event.error);
});

// Prevent logout on accidental page close
window.addEventListener('beforeunload', (e) => {
    if (isAuthenticated() && false) { // Set to true if you want confirmation
        e.preventDefault();
        e.returnValue = '';
    }
});
