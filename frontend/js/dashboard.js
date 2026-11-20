/* Dashboard Module */

async function loadDashboard() {
    if (!isAuthenticated()) {
        showPage('login');
        return;
    }

    const role = getCurrentUserRole();

    // Hide all dashboards
    document.getElementById('studentDashboard').style.display = 'none';
    document.getElementById('counselorDashboard').style.display = 'none';
    document.getElementById('adminDashboard').style.display = 'none';

    try {
        if (role === 'student') {
            document.getElementById('studentDashboard').style.display = 'block';
            await loadStudentDashboard();
        } else if (role === 'counselor') {
            document.getElementById('counselorDashboard').style.display = 'block';
            await loadCounselorDashboard();
        } else if (role === 'admin') {
            document.getElementById('adminDashboard').style.display = 'block';
            await loadAdminDashboard();
        }
    } catch (error) {
        console.error('Failed to load dashboard:', error);
    }
}

async function loadStudentDashboard() {
    try {
        // Load current mental health prediction
        const prediction = await api.getCurrentPrediction();
        
        // Update status indicator
        const statusIndicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');
        
        const riskLevel = prediction.overall_risk_level || 'not_assessed';
        statusIndicator.className = `status-indicator ${riskLevel}`;
        statusIndicator.textContent = getRiskEmoji(riskLevel);
        statusText.textContent = riskLevel === 'not_assessed'
            ? 'No risk prediction has been generated yet.'
            : `Current Risk Level: ${riskLevel.toUpperCase()}`;

        // Load latest assessment
        const assessments = await api.getAssessmentHistory();
        const latestDiv = document.getElementById('latestAssessment');
        
        if (assessments.length > 0) {
            const latest = assessments[0];
            latestDiv.innerHTML = `
                <p><strong>${latest.assessment_type}</strong></p>
                <p>Score: ${latest.score}</p>
                <p>Risk Level: ${latest.risk_level}</p>
                <p>Date: ${new Date(latest.assessment_date).toLocaleDateString()}</p>
            `;
        } else {
            latestDiv.innerHTML = '<p>No assessments yet. Take one to get started!</p>';
        }

        // Load recommendations
        const recList = document.getElementById('recommendationsList');
        recList.innerHTML = '';
        if (prediction.recommended_action) {
            const recommendations = prediction.recommended_action.split('; ');
            recommendations.forEach(rec => {
                const li = document.createElement('li');
                li.textContent = rec;
                recList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.textContent = 'Keep maintaining healthy habits and reach out for support when needed.';
            recList.appendChild(li);
        }

    } catch (error) {
        console.error('Failed to load student dashboard:', error);
    }
}

async function loadCounselorDashboard() {
    try {
        // Load assigned students
        const students = await api.getCounselorStudents();
        const studentsList = document.getElementById('studentsList');
        studentsList.innerHTML = '';
        
        students.slice(0, 10).forEach(student => {
            const li = document.createElement('li');
            li.innerHTML = `
                <strong>${student.first_name} ${student.last_name}</strong>
                <br><small>${student.student_id || 'No ID'}</small>
            `;
            studentsList.appendChild(li);
        });

        // Load upcoming sessions
        const sessions = await api.getSessions();
        const sessionsList = document.getElementById('sessionsList');
        sessionsList.innerHTML = sessions.length
            ? sessions.map(session => `
                <li>
                    <strong>${escapeDashboardHtml(session.student_name)}</strong><br>
                    <small>${new Date(session.session_date).toLocaleString()} · ${session.duration_minutes} minutes</small>
                </li>
            `).join('')
            : '<li>No sessions scheduled</li>';

        // Load high-risk students
        const highRiskStudents = await api.getHighRiskStudents();
        const highRiskList = document.getElementById('highRiskList');
        highRiskList.innerHTML = highRiskStudents.length
            ? highRiskStudents.map(student => `
                <li>
                    <strong>${escapeDashboardHtml(`${student.first_name} ${student.last_name}`)}</strong><br>
                    <small>${student.overall_risk_level.toUpperCase()} · Human review required</small>
                </li>
            `).join('')
            : '<li>No high-risk students in the latest predictions.</li>';

    } catch (error) {
        console.error('Failed to load counselor dashboard:', error);
    }
}

async function loadAdminDashboard() {
    try {
        const dashboard = await api.getAdminDashboard();

        // Update statistics
        document.getElementById('totalStudents').textContent = dashboard.total_students;
        document.getElementById('atRiskStudents').textContent = dashboard.at_risk_students;

        // Load recent assessments
        const assessmentsList = document.getElementById('adminAssessmentsList');
        assessmentsList.innerHTML = '';
        dashboard.recent_assessments.forEach(assessment => {
            const li = document.createElement('li');
            li.innerHTML = `
                <strong>${assessment.first_name} ${assessment.last_name}</strong>
                <br>${assessment.assessment_type}: ${assessment.score}
                <br><small>${new Date(assessment.assessment_date).toLocaleDateString()}</small>
            `;
            assessmentsList.appendChild(li);
        });

        // Load upcoming sessions
        const sessionsList = document.getElementById('adminSessionsList');
        sessionsList.innerHTML = '';
        dashboard.upcoming_sessions.forEach(session => {
            const li = document.createElement('li');
            li.innerHTML = `
                <strong>${session.first_name} ${session.last_name}</strong>
                <br>Counselor: ${session.counselor_first_name}
                <br><small>${new Date(session.session_date).toLocaleString()}</small>
            `;
            sessionsList.appendChild(li);
        });

    } catch (error) {
        console.error('Failed to load admin dashboard:', error);
    }
}

async function loadAdminUsers() {
    if (!isAdmin()) return;

    const tableBody = document.getElementById('userAccountsBody');
    const message = document.getElementById('usersMessage');
    tableBody.innerHTML = '<tr><td colspan="6">Loading accounts…</td></tr>';
    message.className = 'message';
    message.textContent = '';

    try {
        const users = await api.getAdminUsers();
        const activeCount = users.filter(user => user.is_active).length;
        document.getElementById('userAccountCount').textContent = `${users.length} account${users.length === 1 ? '' : 's'}`;
        document.getElementById('activeAccountCount').textContent = `${activeCount} active`;
        tableBody.innerHTML = '';

        if (!users.length) {
            tableBody.innerHTML = '<tr><td colspan="6">No user accounts found.</td></tr>';
            return;
        }

        users.forEach(user => {
            const row = document.createElement('tr');
            const values = [
                `${user.first_name || ''} ${user.last_name || ''}`.trim() || '—',
                user.username,
                user.email
            ];

            values.forEach(value => {
                const cell = document.createElement('td');
                cell.textContent = value;
                row.appendChild(cell);
            });

            const roleCell = document.createElement('td');
            const roleBadge = document.createElement('span');
            roleBadge.className = 'role-badge';
            roleBadge.textContent = user.role;
            roleCell.appendChild(roleBadge);
            row.appendChild(roleCell);

            const statusCell = document.createElement('td');
            const statusBadge = document.createElement('span');
            statusBadge.className = `account-status ${user.is_active ? 'active' : 'inactive'}`;
            statusBadge.textContent = user.is_active ? 'Active' : 'Inactive';
            statusCell.appendChild(statusBadge);
            row.appendChild(statusCell);

            const actionCell = document.createElement('td');
            const actionButton = document.createElement('button');
            actionButton.type = 'button';
            actionButton.className = `btn account-status-button ${user.is_active ? 'deactivate' : 'activate'}`;
            actionButton.textContent = user.is_active ? 'Deactivate' : 'Activate';
            actionButton.disabled = user.is_current && user.is_active;
            if (actionButton.disabled) {
                actionButton.title = 'You cannot deactivate your own account';
            } else {
                actionButton.addEventListener('click', () => changeUserStatus(user, !user.is_active));
            }
            actionCell.appendChild(actionButton);
            row.appendChild(actionCell);
            tableBody.appendChild(row);
        });
    } catch (error) {
        tableBody.innerHTML = '<tr><td colspan="6">Unable to load user accounts.</td></tr>';
        message.className = 'message error';
        message.textContent = error.message;
    }
}

async function changeUserStatus(user, isActive) {
    const action = isActive ? 'activate' : 'deactivate';
    if (!confirm(`Are you sure you want to ${action} ${user.username}'s account?`)) return;

    const message = document.getElementById('usersMessage');
    try {
        message.className = 'message info';
        message.textContent = `${isActive ? 'Activating' : 'Deactivating'} ${user.username}…`;
        const result = await api.updateUserStatus(user.id, isActive);
        await loadAdminUsers();
        message.className = 'message success';
        message.textContent = result.message;
    } catch (error) {
        message.className = 'message error';
        message.textContent = error.message;
    }
}

async function generateReport(reportType) {
    try {
        const report = await api.generateReport(reportType);
        
        let reportContent = `<h3>${reportType.replace(/_/g, ' ')}</h3>`;
        
        if (reportType === 'mental_health_overview') {
            reportContent += '<p>Mental Health Risk Distribution:</p>';
            reportContent += '<ul>';
            for (const [level, count] of Object.entries(report.risk_distribution)) {
                reportContent += `<li>${level}: ${count} students</li>`;
            }
            reportContent += '</ul>';
        } else if (reportType === 'counselor_workload') {
            reportContent += '<table><tr><th>Counselor</th><th>Sessions</th></tr>';
            report.counselor_workload.forEach(counselor => {
                reportContent += `<tr><td>${counselor.first_name} ${counselor.last_name}</td><td>${counselor.session_count}</td></tr>`;
            });
            reportContent += '</table>';
        }

        document.getElementById('reportModalTitle').textContent = reportType.replace(/_/g, ' ');
        document.getElementById('reportContent').innerHTML = reportContent;
        const modal = document.getElementById('reportModal');
        modal.style.display = 'block';
        modal.setAttribute('aria-hidden', 'false');

    } catch (error) {
        alert('Failed to generate report: ' + error.message);
    }
}

async function scheduleSession() {
    const modal = document.getElementById('sessionModal');
    const counselorSelect = document.getElementById('sessionCounselor');
    const message = document.getElementById('sessionMessage');
    message.className = 'message';
    message.textContent = '';

    try {
        const counselors = await api.getCounselors();
        counselorSelect.innerHTML = counselors.length
            ? counselors.map(counselor => {
                const label = `${counselor.first_name} ${counselor.last_name}${counselor.specialization ? ` · ${counselor.specialization}` : ''}`;
                return `<option value="${counselor.id}">${escapeDashboardHtml(label)}</option>`;
            }).join('')
            : '<option value="">No counselors are currently available</option>';
        document.querySelector('#sessionForm button[type="submit"]').disabled = counselors.length === 0;

        const dateInput = document.getElementById('sessionDate');
        const minimum = new Date(Date.now() + 30 * 60 * 1000);
        dateInput.min = toLocalDateTimeInput(minimum);
        if (!dateInput.value) dateInput.value = toLocalDateTimeInput(new Date(Date.now() + 24 * 60 * 60 * 1000));

        modal.style.display = 'block';
        modal.setAttribute('aria-hidden', 'false');
    } catch (error) {
        showNotification(`Unable to load counselors: ${error.message}`, 'error');
    }
}

function closeSessionModal() {
    const modal = document.getElementById('sessionModal');
    modal.style.display = 'none';
    modal.setAttribute('aria-hidden', 'true');
}

function closeReportModal() {
    const modal = document.getElementById('reportModal');
    modal.style.display = 'none';
    modal.setAttribute('aria-hidden', 'true');
}

document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('sessionForm');
    if (!form) return;
    form.addEventListener('submit', async event => {
        event.preventDefault();
        const message = document.getElementById('sessionMessage');
        const submitButton = form.querySelector('button[type="submit"]');
        const sessionDate = document.getElementById('sessionDate').value;
        if (!form.checkValidity() || !sessionDate) {
            form.reportValidity();
            return;
        }

        try {
            submitButton.disabled = true;
            message.className = 'message info';
            message.textContent = 'Submitting your request…';
            await api.requestSession({
                counselor_id: Number(document.getElementById('sessionCounselor').value),
                session_date: new Date(sessionDate).toISOString(),
                duration_minutes: Number(document.getElementById('sessionDuration').value)
            });
            message.className = 'message success';
            message.textContent = 'Your counseling session was requested successfully.';
            setTimeout(closeSessionModal, 900);
        } catch (error) {
            message.className = 'message error';
            message.textContent = error.message;
        } finally {
            submitButton.disabled = false;
        }
    });
});

function toLocalDateTimeInput(date) {
    const offset = date.getTimezoneOffset();
    return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 16);
}

function escapeDashboardHtml(value) {
    const div = document.createElement('div');
    div.textContent = value ?? '';
    return div.innerHTML;
}

function getRiskEmoji(level) {
    const emojis = {
        'low': '✅',
        'moderate': '⚠️',
        'high': '🚨',
        'severe': '🆘'
        ,'not_assessed': '—'
    };
    return emojis[level] || '❓';
}
