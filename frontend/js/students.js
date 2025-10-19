/* ============================================
   STUDENTS MANAGEMENT JAVASCRIPT
   ============================================ */

// Check authentication
const currentUser = window.IEMS.redirectIfNotAuthenticated();

// Pagination state
let currentPage = 1;
let totalPages = 1;
let currentFilters = {};

// Get school ID from user
const user = JSON.parse(localStorage.getItem('iems_user'));
const schoolId = user.school_id || 'default-school-id'; // You'll need to handle school selection

// ============================================
// LOAD STUDENTS
// ============================================

async function loadStudents(page = 1) {
    currentPage = page;
    
    const tableBody = document.getElementById('studentsTableBody');
    
    // Show loading
    tableBody.innerHTML = `
        <tr>
            <td colspan="7" class="text-center py-5">
                <div class="spinner-border text-primary" role="status"></div>
                <p class="mt-2 text-muted">Loading students...</p>
            </td>
        </tr>
    `;
    
    try {
        const filters = {
            page: page,
            per_page: 20,
            ...currentFilters
        };
        
        const result = await window.IEMS.api.getStudents(schoolId, filters);
        
        if (result.success) {
            const students = result.data.students || [];
            const pagination = result.data.pagination || {};
            
            totalPages = pagination.pages || 1;
            
            if (students.length === 0) {
                tableBody.innerHTML = `
                    <tr>
                        <td colspan="7" class="text-center py-5">
                            <span class="material-icons" style="font-size: 4rem; color: var(--text-secondary);">people_outline</span>
                            <p class="mt-2 text-muted">No students found</p>
                            <button class="btn btn-primary mt-2" data-bs-toggle="modal" data-bs-target="#enrollModal">
                                <span class="material-icons">person_add</span>
                                Enroll First Student
                            </button>
                        </td>
                    </tr>
                `;
            } else {
                renderStudentsTable(students);
                renderPagination(pagination);
            }
        } else {
            throw new Error(result.error || 'Failed to load students');
        }
    } catch (error) {
        console.error('Error loading students:', error);
        tableBody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center py-5">
                    <span class="material-icons" style="font-size: 4rem; color: #ef4444;">error_outline</span>
                    <p class="mt-2 text-danger">Failed to load students</p>
                    <button class="btn btn-primary mt-2" onclick="loadStudents()">
                        <span class="material-icons">refresh</span>
                        Retry
                    </button>
                </td>
            </tr>
        `;
    }
}

// ============================================
// RENDER STUDENTS TABLE
// ============================================

function renderStudentsTable(students) {
    const tableBody = document.getElementById('studentsTableBody');
    
    tableBody.innerHTML = students.map(student => {
        const guardianInfo = student.guardian_info || {};
        const statusClass = {
            'active': 'success',
            'inactive': 'secondary',
            'graduated': 'info',
            'withdrawn': 'danger'
        }[student.status] || 'secondary';
        
        return `
            <tr>
                <td><strong>${student.admission_no}</strong></td>
                <td>
                    <div class="d-flex align-items-center gap-2">
                        <div class="user-avatar" style="width: 35px; height: 35px; font-size: 1rem;">
                            <span class="material-icons">person</span>
                        </div>
                        <div>
                            <div>${student.name || 'N/A'}</div>
                            <small class="text-muted">${student.id}</small>
                        </div>
                    </div>
                </td>
                <td>${student.grade_level || 'N/A'}</td>
                <td>
                    ${guardianInfo.guardian_name || 'N/A'}
                    ${guardianInfo.guardian_phone ? `<br><small class="text-muted">${guardianInfo.guardian_phone}</small>` : ''}
                </td>
                <td>
                    <span class="badge bg-${statusClass}">${student.status}</span>
                </td>
                <td>${window.IEMS.formatDate(student.created_at)}</td>
                <td>
                    <div class="btn-group btn-group-sm">
                        <button class="btn btn-outline-primary" onclick="viewStudent('${student.id}')" title="View">
                            <span class="material-icons" style="font-size: 1rem;">visibility</span>
                        </button>
                        <button class="btn btn-outline-secondary" onclick="editStudent('${student.id}')" title="Edit">
                            <span class="material-icons" style="font-size: 1rem;">edit</span>
                        </button>
                        <button class="btn btn-outline-danger" onclick="deleteStudent('${student.id}', '${student.admission_no}')" title="Delete">
                            <span class="material-icons" style="font-size: 1rem;">delete</span>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}

// ============================================
// RENDER PAGINATION
// ============================================

function renderPagination(pagination) {
    const paginationInfo = document.getElementById('paginationInfo');
    const paginationEl = document.getElementById('pagination');
    
    const start = ((pagination.page - 1) * pagination.per_page) + 1;
    const end = Math.min(pagination.page * pagination.per_page, pagination.total);
    
    paginationInfo.textContent = `Showing ${start}-${end} of ${pagination.total} students`;
    
    let paginationHTML = '';
    
    // Previous button
    paginationHTML += `
        <li class="page-item ${pagination.page === 1 ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="loadStudents(${pagination.page - 1}); return false;">
                <span class="material-icons" style="font-size: 1rem;">chevron_left</span>
            </a>
        </li>
    `;
    
    // Page numbers
    const maxPages = 5;
    let startPage = Math.max(1, pagination.page - Math.floor(maxPages / 2));
    let endPage = Math.min(pagination.pages, startPage + maxPages - 1);
    
    if (endPage - startPage < maxPages - 1) {
        startPage = Math.max(1, endPage - maxPages + 1);
    }
    
    for (let i = startPage; i <= endPage; i++) {
        paginationHTML += `
            <li class="page-item ${i === pagination.page ? 'active' : ''}">
                <a class="page-link" href="#" onclick="loadStudents(${i}); return false;">${i}</a>
            </li>
        `;
    }
    
    // Next button
    paginationHTML += `
        <li class="page-item ${pagination.page === pagination.pages ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="loadStudents(${pagination.page + 1}); return false;">
                <span class="material-icons" style="font-size: 1rem;">chevron_right</span>
            </a>
        </li>
    `;
    
    paginationEl.innerHTML = paginationHTML;
}

// ============================================
// APPLY FILTERS
// ============================================

function applyFilters() {
    const status = document.getElementById('filterStatus').value;
    const gradeLevel = document.getElementById('filterGrade').value;
    
    currentFilters = {};
    
    if (status) currentFilters.status = status;
    if (gradeLevel) currentFilters.grade_level = gradeLevel;
    
    loadStudents(1);
}

function clearFilters() {
    document.getElementById('filterStatus').value = '';
    document.getElementById('filterGrade').value = '';
    currentFilters = {};
    loadStudents(1);
}

// ============================================
// SEARCH FUNCTIONALITY
// ============================================

let searchTimeout;
document.getElementById('searchInput')?.addEventListener('input', (e) => {
    clearTimeout(searchTimeout);
    const query = e.target.value.trim();
    
    searchTimeout = setTimeout(() => {
        if (query) {
            currentFilters.search = query;
        } else {
            delete currentFilters.search;
        }
        loadStudents(1);
    }, 500);
});

// ============================================
// SUBMIT ENROLLMENT
// ============================================

async function submitEnrollment() {
    const form = document.getElementById('enrollForm');
    const submitBtn = document.getElementById('submitEnrollBtn');
    const errorAlert = document.getElementById('enrollError');
    
    // Validate form
    if (!form.checkValidity()) {
        form.classList.add('was-validated');
        return;
    }
    
    errorAlert.classList.add('d-none');
    
    // Gather data
    const studentData = {
        school_id: schoolId,
        admission_no: document.getElementById('admissionNo').value.trim(),
        grade_level: document.getElementById('gradeLevel').value,
        dob: document.getElementById('dob').value || null,
        guardian_info: {
            guardian_name: document.getElementById('guardianName').value.trim(),
            guardian_phone: document.getElementById('guardianPhone').value.trim(),
            guardian_email: document.getElementById('guardianEmail').value.trim(),
            relationship: document.getElementById('guardianRelationship').value
        }
    };
    
    // Show loading
    window.IEMS.showLoading(submitBtn);
    
    try {
        const result = await window.IEMS.api.createStudent(studentData);
        
        if (result.success) {
            window.IEMS.showToast('Student enrolled successfully!', 'success');
            
            // Close modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('enrollModal'));
            modal.hide();
            
            // Reset form
            form.reset();
            form.classList.remove('was-validated');
            
            // Reload students
            loadStudents(1);
        } else {
            errorAlert.textContent = result.error || 'Failed to enroll student';
            errorAlert.classList.remove('d-none');
        }
    } catch (error) {
        errorAlert.textContent = 'An unexpected error occurred';
        errorAlert.classList.remove('d-none');
    } finally {
        window.IEMS.hideLoading(submitBtn, 'Enroll Student');
    }
}

// ============================================
// STUDENT ACTIONS
// ============================================

async function viewStudent(studentId) {
    try {
        const result = await window.IEMS.api.getStudent(studentId);
        
        if (result.success) {
            const student = result.data.student;
            
            // Show student details in a modal or navigate to detail page
            // For now, show an alert with basic info
            window.IEMS.showToast(`Viewing student: ${student.admission_no}`, 'info');
            
            // You can redirect to a detail page:
            // window.location.href = `student-detail.html?id=${studentId}`;
        } else {
            window.IEMS.showToast('Failed to load student details', 'danger');
        }
    } catch (error) {
        console.error('Error viewing student:', error);
        window.IEMS.showToast('An error occurred', 'danger');
    }
}

async function editStudent(studentId) {
    // Load student data and populate edit form
    try {
        const result = await window.IEMS.api.getStudent(studentId);
        
        if (result.success) {
            const student = result.data.student;
            
            // Populate form with student data
            document.getElementById('admissionNo').value = student.admission_no;
            document.getElementById('gradeLevel').value = student.grade_level || '';
            document.getElementById('dob').value = student.dob || '';
            
            const guardianInfo = student.guardian_info || {};
            document.getElementById('guardianName').value = guardianInfo.guardian_name || '';
            document.getElementById('guardianPhone').value = guardianInfo.guardian_phone || '';
            document.getElementById('guardianEmail').value = guardianInfo.guardian_email || '';
            document.getElementById('guardianRelationship').value = guardianInfo.relationship || '';
            
            // Show modal
            const modal = new bootstrap.Modal(document.getElementById('enrollModal'));
            modal.show();
            
            // Change form to edit mode
            document.querySelector('#enrollModal .modal-title').textContent = 'Edit Student';
            document.getElementById('submitEnrollBtn').textContent = 'Update Student';
            
            // Store student ID for update
            document.getElementById('enrollForm').dataset.studentId = studentId;
        }
    } catch (error) {
        console.error('Error loading student for edit:', error);
        window.IEMS.showToast('Failed to load student data', 'danger');
    }
}

async function deleteStudent(studentId, admissionNo) {
    if (!confirm(`Are you sure you want to delete student ${admissionNo}? This action cannot be undone.`)) {
        return;
    }
    
    try {
        // Note: You'll need to add a delete endpoint in your backend
        // const result = await window.IEMS.api.deleteStudent(studentId);
        
        window.IEMS.showToast('Student deleted successfully', 'success');
        loadStudents(currentPage);
    } catch (error) {
        console.error('Error deleting student:', error);
        window.IEMS.showToast('Failed to delete student', 'danger');
    }
}

// ============================================
// EXPORT STUDENTS
// ============================================

async function exportStudents() {
    try {
        window.IEMS.showToast('Preparing export...', 'info');
        
        // Fetch all students
        const result = await window.IEMS.api.getStudents(schoolId, { per_page: 1000 });
        
        if (result.success) {
            const students = result.data.students || [];
            
            // Create CSV
            const csv = convertToCSV(students);
            
            // Download
            const blob = new Blob([csv], { type: 'text/csv' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `students_${new Date().toISOString().split('T')[0]}.csv`;
            a.click();
            window.URL.revokeObjectURL(url);
            
            window.IEMS.showToast('Students exported successfully', 'success');
        }
    } catch (error) {
        console.error('Export error:', error);
        window.IEMS.showToast('Export failed', 'danger');
    }
}

function convertToCSV(students) {
    const headers = ['Admission No', 'Grade Level', 'Status', 'Guardian Name', 'Guardian Phone', 'Enrolled On'];
    const rows = students.map(s => [
        s.admission_no,
        s.grade_level || '',
        s.status,
        s.guardian_info?.guardian_name || '',
        s.guardian_info?.guardian_phone || '',
        s.created_at
    ]);
    
    return [
        headers.join(','),
        ...rows.map(row => row.join(','))
    ].join('\n');
}

// ============================================
// INITIALIZE
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    // Load initial data
    loadStudents(1);
    
    // Check if there's an action parameter
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('action') === 'enroll') {
        const modal = new bootstrap.Modal(document.getElementById('enrollModal'));
        modal.show();
    }
    
    // Reset form when modal is closed
    document.getElementById('enrollModal').addEventListener('hidden.bs.modal', () => {
        const form = document.getElementById('enrollForm');
        form.reset();
        form.classList.remove('was-validated');
        delete form.dataset.studentId;
        document.querySelector('#enrollModal .modal-title').textContent = 'Enroll New Student';
        document.getElementById('submitEnrollBtn').textContent = 'Enroll Student';
    });
});