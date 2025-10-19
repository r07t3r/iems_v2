/* ============================================
   I.E.M.S Frontend - Main JavaScript
   API Integration & Animations
   ============================================ */

// ============================================
// CONFIGURATION
// ============================================

const CONFIG = {
    API_BASE_URL: 'http://localhost:5000/api/v1',
    TOKEN_KEY: 'iems_access_token',
    REFRESH_KEY: 'iems_refresh_token',
    USER_KEY: 'iems_user',
};

// ============================================
// API CLIENT
// ============================================

class APIClient {
    constructor() {
        this.baseURL = CONFIG.API_BASE_URL;
        this.token = localStorage.getItem(CONFIG.TOKEN_KEY);
    }

    setToken(token) {
        this.token = token;
        localStorage.setItem(CONFIG.TOKEN_KEY, token);
    }

    clearToken() {
        this.token = null;
        localStorage.removeItem(CONFIG.TOKEN_KEY);
        localStorage.removeItem(CONFIG.REFRESH_KEY);
        localStorage.removeItem(CONFIG.USER_KEY);
    }

    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers,
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Request failed');
            }

            return { success: true, data };
        } catch (error) {
            console.error('API Error:', error);
            return { success: false, error: error.message };
        }
    }

    // Authentication
    async register(userData) {
        return this.request('/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData),
        });
    }

    async login(credentials) {
        const result = await this.request('/auth/login', {
            method: 'POST',
            body: JSON.stringify(credentials),
        });

        if (result.success) {
            this.setToken(result.data.access_token);
            localStorage.setItem(CONFIG.REFRESH_KEY, result.data.refresh_token);
            localStorage.setItem(CONFIG.USER_KEY, JSON.stringify(result.data.user));
        }

        return result;
    }

    async logout() {
        await this.request('/auth/logout', { method: 'POST' });
        this.clearToken();
    }

    async getCurrentUser() {
        return this.request('/auth/me');
    }

    // Students
    async getStudents(schoolId, filters = {}) {
        const params = new URLSearchParams(filters);
        return this.request(`/students/school/${schoolId}?${params}`);
    }

    async createStudent(studentData) {
        return this.request('/students', {
            method: 'POST',
            body: JSON.stringify(studentData),
        });
    }

    async getStudent(studentId) {
        return this.request(`/students/${studentId}`);
    }

    // Attendance
    async markAttendance(attendanceData) {
        return this.request('/attendance/mark', {
            method: 'POST',
            body: JSON.stringify(attendanceData),
        });
    }

    async getStudentAttendance(studentId, dateRange = {}) {
        const params = new URLSearchParams(dateRange);
        return this.request(`/attendance/student/${studentId}?${params}`);
    }

    async getClassAttendance(classId, date) {
        return this.request(`/attendance/class/${classId}?date=${date}`);
    }

    // Grades
    async enterGrades(gradesData) {
        return this.request('/grades/entry', {
            method: 'POST',
            body: JSON.stringify(gradesData),
        });
    }

    async getStudentGrades(studentId, filters = {}) {
        const params = new URLSearchParams(filters);
        return this.request(`/grades/student/${studentId}?${params}`);
    }

    async getClassGrades(classId, filters = {}) {
        const params = new URLSearchParams(filters);
        return this.request(`/grades/class/${classId}?${params}`);
    }

    // Classes
    async createClass(classData) {
        return this.request('/classes', {
            method: 'POST',
            body: JSON.stringify(classData),
        });
    }

    async getClass(classId) {
        return this.request(`/classes/${classId}`);
    }

    async enrollStudent(classId, studentId) {
        return this.request(`/classes/${classId}/enroll`, {
            method: 'POST',
            body: JSON.stringify({ student_id: studentId }),
        });
    }

    async getClassStudents(classId) {
        return this.request(`/classes/${classId}/students`);
    }

    async getClassTimetable(classId) {
        return this.request(`/classes/${classId}/timetable`);
    }

    // Messages
    async sendMessage(messageData) {
        return this.request('/messages', {
            method: 'POST',
            body: JSON.stringify(messageData),
        });
    }

    async getInbox(page = 1, perPage = 20) {
        return this.request(`/messages/inbox?page=${page}&per_page=${perPage}`);
    }

    // Events
    async createEvent(eventData) {
        return this.request('/events', {
            method: 'POST',
            body: JSON.stringify(eventData),
        });
    }

    async getEvents(schoolId, dateRange = {}) {
        const params = new URLSearchParams(dateRange);
        return this.request(`/events/school/${schoolId}?${params}`);
    }
}

// Initialize API Client
const api = new APIClient();

// ============================================
// AUTHENTICATION HELPER
// ============================================

function checkAuth() {
    const token = localStorage.getItem(CONFIG.TOKEN_KEY);
    const user = JSON.parse(localStorage.getItem(CONFIG.USER_KEY) || 'null');
    
    if (!token || !user) {
        return null;
    }
    
    return user;
}

function redirectIfNotAuthenticated() {
    const user = checkAuth();
    if (!user) {
        window.location.href = 'login.html';
    }
    return user;
}

function redirectIfAuthenticated() {
    const user = checkAuth();
    if (user) {
        window.location.href = 'dashboard.html';
    }
}

// ============================================
// NAVBAR SCROLL EFFECT
// ============================================

function initNavbar() {
    const navbar = document.querySelector('.navbar');
    
    if (!navbar) return;
    
    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    });
}

// ============================================
// COUNTER ANIMATION
// ============================================

function animateCounter(element) {
    const target = parseInt(element.getAttribute('data-count'));
    const duration = 2000;
    const increment = target / (duration / 16);
    let current = 0;

    const updateCounter = () => {
        current += increment;
        if (current < target) {
            if (target > 1000) {
                element.textContent = Math.floor(current / 1000) + 'K+';
            } else if (target === 99) {
                element.textContent = Math.floor(current) + '.9%';
            } else {
                element.textContent = Math.floor(current) + '+';
            }
            requestAnimationFrame(updateCounter);
        } else {
            if (target > 1000) {
                element.textContent = Math.floor(target / 1000) + 'K+';
            } else if (target === 99) {
                element.textContent = '99.9%';
            } else {
                element.textContent = target + '+';
            }
        }
    };

    updateCounter();
}

function initCounters() {
    const counters = document.querySelectorAll('.stat-value[data-count]');
    
    if (counters.length === 0) return;

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    counters.forEach(counter => observer.observe(counter));
}

// ============================================
// AOS (ANIMATE ON SCROLL)
// ============================================

function initAOS() {
    if (typeof AOS !== 'undefined') {
        AOS.init({
            duration: 800,
            easing: 'ease-out',
            once: true,
            offset: 100,
        });
    }
}

// ============================================
// SMOOTH SCROLL
// ============================================

function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');
            if (href === '#') return;
            
            e.preventDefault();
            const target = document.querySelector(href);
            
            if (target) {
                const offset = 80;
                const targetPosition = target.offsetTop - offset;
                
                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });
}

// ============================================
// FORM VALIDATION
// ============================================

function validateForm(formElement) {
    const inputs = formElement.querySelectorAll('input[required], textarea[required]');
    let isValid = true;

    inputs.forEach(input => {
        if (!input.value.trim()) {
            isValid = false;
            input.classList.add('is-invalid');
        } else {
            input.classList.remove('is-invalid');
        }
    });

    return isValid;
}

// ============================================
// TOAST NOTIFICATIONS
// ============================================

function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container');
    
    if (!toastContainer) {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 9999;';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `alert alert-${type} alert-dismissible fade show`;
    toast.style.cssText = 'min-width: 300px; margin-bottom: 10px;';
    toast.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    document.getElementById('toast-container').appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// ============================================
// LOADING SPINNER
// ============================================

function showLoading(element) {
    element.disabled = true;
    element.innerHTML = `
        <span class="spinner-border spinner-border-sm me-2"></span>
        Loading...
    `;
}

function hideLoading(element, originalText) {
    element.disabled = false;
    element.innerHTML = originalText;
}

// ============================================
// DATE FORMATTER
// ============================================

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

function formatDateTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// ============================================
// LOCAL STORAGE HELPERS
// ============================================

function saveToLocalStorage(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
    } catch (error) {
        console.error('Error saving to localStorage:', error);
    }
}

function getFromLocalStorage(key, defaultValue = null) {
    try {
        const item = localStorage.getItem(key);
        return item ? JSON.parse(item) : defaultValue;
    } catch (error) {
        console.error('Error reading from localStorage:', error);
        return defaultValue;
    }
}

// ============================================
// EXPORT FOR USE IN OTHER FILES
// ============================================

window.IEMS = {
    api,
    checkAuth,
    redirectIfNotAuthenticated,
    redirectIfAuthenticated,
    showToast,
    showLoading,
    hideLoading,
    formatDate,
    formatDateTime,
    validateForm,
    saveToLocalStorage,
    getFromLocalStorage,
};

// ============================================
// INITIALIZE ON DOM LOAD
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    initNavbar();
    initCounters();
    initAOS();
    initSmoothScroll();
    
    console.log('I.E.M.S Frontend Initialized');
});