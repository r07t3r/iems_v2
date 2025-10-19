/* ============================================
   DASHBOARD JAVASCRIPT
   ============================================ */

// Check authentication on load
const currentUser = window.IEMS.redirectIfNotAuthenticated();

// ============================================
// SIDEBAR TOGGLE
// ============================================

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('show');
}

// ============================================
// USER MENU TOGGLE
// ============================================

function toggleUserMenu() {
    const dropdown = document.getElementById('userDropdown');
    dropdown.classList.toggle('show');
}

// Close user menu when clicking outside
document.addEventListener('click', (e) => {
    const userMenu = document.querySelector('.user-menu');
    const dropdown = document.getElementById('userDropdown');
    
    if (dropdown && !userMenu.contains(e.target)) {
        dropdown.classList.remove('show');
    }
});

// ============================================
// LOGOUT HANDLER
// ============================================

async function handleLogout() {
    if (confirm('Are you sure you want to logout?')) {
        try {
            await window.IEMS.api.logout();
            window.IEMS.showToast('Logged out successfully', 'success');
            setTimeout(() => {
                window.location.href = 'login.html';
            }, 1000);
        } catch (error) {
            console.error('Logout error:', error);
            // Clear tokens anyway
            window.IEMS.api.clearToken();
            window.location.href = 'login.html';
        }
    }
}

// ============================================
// LOAD USER INFO
// ============================================

async function loadUserInfo() {
    try {
        const result = await window.IEMS.api.getCurrentUser();
        
        if (result.success) {
            const user = result.data.user;
            
            // Update user display
            document.getElementById('userName').textContent = user.name;
            document.getElementById('userRole').textContent = user.role;
            
            // Update avatar if exists
            if (user.avatar_url) {
                const avatar = document.getElementById('userAvatar');
                avatar.innerHTML = `<img src="${user.avatar_url}" alt="${user.name}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">`;
            }
        }
    } catch (error) {
        console.error('Error loading user info:', error);
    }
}

// ============================================
// LOAD DASHBOARD STATS
// ============================================

async function loadDashboardStats() {
    try {
        const user = JSON.parse(localStorage.getItem('iems_user'));
        
        // Get school ID (you'll need to implement school selection for proprietors)
        const schoolId = user.school_id || 'default-school-id';
        
        // Load students count
        const studentsResult = await window.IEMS.api.getStudents(schoolId, { page: 1, per_page: 1 });
        if (studentsResult.success) {
            const totalStudents = studentsResult.data.pagination?.total || 0;
            animateCounter(document.getElementById('totalStudents'), totalStudents);
        }
        
        // Load attendance rate (mock for now)
        animateCounter(document.getElementById('attendanceRate'), 94, '%');
        
        // Load active classes (mock)
        animateCounter(document.getElementById('activeClasses'), 12);
        
        // Load upcoming events (mock)
        animateCounter(document.getElementById('upcomingEvents'), 5);
        
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
        
        // Set default values on error
        document.getElementById('totalStudents').textContent = '0';
        document.getElementById('attendanceRate').textContent = '0%';
        document.getElementById('activeClasses').textContent = '0';
        document.getElementById('upcomingEvents').textContent = '0';
    }
}

// ============================================
// ANIMATE COUNTER
// ============================================

function animateCounter(element, target, suffix = '') {
    if (!element) return;
    
    const duration = 1500;
    const increment = target / (duration / 16);
    let current = 0;

    const updateCounter = () => {
        current += increment;
        if (current < target) {
            element.textContent = Math.floor(current) + suffix;
            requestAnimationFrame(updateCounter);
        } else {
            element.textContent = target + suffix;
        }
    };

    updateCounter();
}

// ============================================
// LOAD RECENT ACTIVITY
// ============================================

async function loadRecentActivity() {
    // This would connect to your backend's activity log
    // For now, using static data as shown in HTML
    
    // Future implementation:
    /*
    try {
        const result = await window.IEMS.api.request('/activity/recent?limit=10');
        if (result.success) {
            renderActivityList(result.data.activities);
        }
    } catch (error) {
        console.error('Error loading activity:', error);
    }
    */
}

function renderActivityList(activities) {
    const container = document.getElementById('activityList');
    if (!container) return;
    
    container.innerHTML = activities.map(activity => `
        <div class="activity-item">
            <div class="activity-icon ${activity.iconBg}">
                <span class="material-icons">${activity.icon}</span>
            </div>
            <div class="activity-content">
                <p><strong>${activity.title}</strong></p>
                <span class="text-muted">${activity.description}</span>
            </div>
            <span class="activity-time">${formatTimeAgo(activity.timestamp)}</span>
        </div>
    `).join('');
}

// ============================================
// LOAD TODAY'S SCHEDULE
// ============================================

async function loadTodaySchedule() {
    try {
        const user = JSON.parse(localStorage.getItem('iems_user'));
        
        // For teachers, load their schedule
        if (user.role === 'teacher') {
            // Implementation would fetch from timetable API
            /*
            const result = await window.IEMS.api.request('/timetable/today');
            if (result.success) {
                renderSchedule(result.data.schedule);
            }
            */
        }
    } catch (error) {
        console.error('Error loading schedule:', error);
    }
}

// ============================================
// LOAD UPCOMING EVENTS
// ============================================

async function loadUpcomingEvents() {
    try {
        const user = JSON.parse(localStorage.getItem('iems_user'));
        const schoolId = user.school_id || 'default-school-id';
        
        const today = new Date().toISOString();
        const nextMonth = new Date();
        nextMonth.setMonth(nextMonth.getMonth() + 1);
        
        const result = await window.IEMS.api.getEvents(schoolId, {
            from: today,
            to: nextMonth.toISOString()
        });
        
        if (result.success) {
            renderUpcomingEvents(result.data.events);
        }
    } catch (error) {
        console.error('Error loading events:', error);
    }
}

function renderUpcomingEvents(events) {
    const container = document.getElementById('upcomingEventsList');
    if (!container || !events || events.length === 0) return;
    
    container.innerHTML = events.slice(0, 3).map(event => {
        const date = new Date(event.start_datetime);
        return `
            <div class="event-item">
                <div class="event-date">
                    <span class="date-day">${date.getDate()}</span>
                    <span class="date-month">${date.toLocaleString('default', { month: 'short' })}</span>
                </div>
                <div class="event-content">
                    <p><strong>${event.title}</strong></p>
                    <span class="text-muted">${formatEventTime(event)}</span>
                </div>
            </div>
        `;
    }).join('');
}

// ============================================
// UTILITY FUNCTIONS
// ============================================

function formatTimeAgo(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diffInSeconds = Math.floor((now - date) / 1000);
    
    if (diffInSeconds < 60) return 'Just now';
    if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)} minutes ago`;
    if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)} hours ago`;
    if (diffInSeconds < 172800) return 'Yesterday';
    return date.toLocaleDateString();
}

function formatEventTime(event) {
    const start = new Date(event.start_datetime);
    const end = new Date(event.end_datetime);
    
    return `${start.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })} - ${end.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}`;
}

// ============================================
// HANDLE QUICK ACTION CLICKS
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    // Initialize dashboard
    loadUserInfo();
    loadDashboardStats();
    loadRecentActivity();
    loadTodaySchedule();
    loadUpcomingEvents();
    
    // Auto-refresh data every 5 minutes
    setInterval(() => {
        loadDashboardStats();
        loadRecentActivity();
    }, 5 * 60 * 1000);
});

// ============================================
// EXPORT FUNCTIONS
// ============================================

window.dashboardActions = {
    toggleSidebar,
    toggleUserMenu,
    handleLogout,
    loadDashboardStats,
    loadUpcomingEvents
};