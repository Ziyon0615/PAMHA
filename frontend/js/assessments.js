/* Assessments Module */

const ASSESSMENTS = {
    'phq-9': {
        title: 'PHQ-9: Depression Screening',
        questions: [
            "Little interest or pleasure in doing things",
            "Feeling down, depressed, or hopeless",
            "Trouble falling or staying asleep, or sleeping too much",
            "Feeling tired or having little energy",
            "Poor appetite or overeating",
            "Feeling bad about yourself - or that you are a failure or have let your family down",
            "Trouble concentrating on things, such as reading the newspaper or watching television",
            "Moving or speaking so slowly that other people could have noticed? Or the opposite - being so fidgety or restless that you have been moving around a lot more than usual",
            "Thoughts that you would be better off dead or of hurting yourself in some way"
        ],
        options: [
            { value: 0, label: 'Not at all' },
            { value: 1, label: 'Several days' },
            { value: 2, label: 'More than half the days' },
            { value: 3, label: 'Nearly every day' }
        ],
        endpoint: 'submitPHQ9'
    },
    'gad-7': {
        title: 'GAD-7: Anxiety Screening',
        questions: [
            "Feeling nervous, anxious, or on edge",
            "Not being able to stop or control worrying",
            "Worrying too much about different things",
            "Trouble relaxing",
            "Being so restless that it is hard to sit still",
            "Becoming easily annoyed or irritable",
            "Feeling afraid as if something awful might happen"
        ],
        options: [
            { value: 0, label: 'Not at all' },
            { value: 1, label: 'Several days' },
            { value: 2, label: 'More than half the days' },
            { value: 3, label: 'Nearly every day' }
        ],
        endpoint: 'submitGAD7'
    },
    'dass-21': {
        title: 'DASS-21: Depression, Anxiety, Stress Scale',
        questions: [
            "I found it hard to wind down",
            "I was aware of dryness of my mouth",
            "I couldn't seem to experience any positive feeling at all",
            "I experienced breathing difficulty (eg, excessively rapid breathing, breathlessness in the absence of physical exertion)",
            "I found it difficult to work up the initiative to do things",
            "I tended to over-react to situations",
            "I experienced trembling (eg, in the hands)",
            "I felt that I was using a lot of nervous energy",
            "I was worried about situations in which I might panic and make a fool of myself",
            "I felt that I had nothing to look forward to",
            "I found myself getting agitated",
            "I found it difficult to relax",
            "I felt down-hearted and blue",
            "I was intolerant of anything that kept me from getting on with what I was doing",
            "I felt I was close to panic",
            "I couldn't get enthusiastic about anything",
            "I felt I wasn't worth much as a person",
            "I felt that I was rather touchy",
            "I was aware of the action of my heart in the absence of physical exertion (eg, sense of heart rate increase, heart missing a beat)",
            "I felt scared without any good reason",
            "I felt that life was meaningless"
        ],
        options: [
            { value: 0, label: 'Did not apply to me at all' },
            { value: 1, label: 'Applied to me to some degree' },
            { value: 2, label: 'Applied to me a considerable degree' },
            { value: 3, label: 'Applied to me very much' }
        ],
        endpoint: 'submitDASSP21'
    }
};

function startAssessment(assessmentType) {
    if (!isStudent()) {
        showNotification('Assessments are available to student accounts only.', 'error');
        showPage('dashboard');
        return;
    }

    const assessment = ASSESSMENTS[assessmentType];
    
    if (!assessment) {
        alert('Assessment type not found');
        return;
    }

    const modal = document.getElementById('assessmentModal');
    const title = document.getElementById('assessmentTitle');
    const questionsDiv = document.getElementById('assessmentQuestions');
    const resultDiv = document.getElementById('assessmentResult');

    // Clear previous content
    questionsDiv.innerHTML = '';
    resultDiv.innerHTML = '';
    title.textContent = assessment.title;

    const timeframe = document.createElement('p');
    timeframe.className = 'modal-intro';
    timeframe.textContent = assessmentType === 'dass-21'
        ? 'Please consider how much each statement applied to you over the past week.'
        : 'Please consider how often each statement applied to you over the past two weeks.';
    questionsDiv.appendChild(timeframe);

    // Create question inputs
    assessment.questions.forEach((question, index) => {
        const questionFieldset = document.createElement('fieldset');
        questionFieldset.className = 'assessment-question';

        let optionsHTML = `<legend><span class="question-number">${index + 1}</span>${question}</legend><div class="assessment-options">`;

        assessment.options.forEach(option => {
            optionsHTML += `
                <label class="assessment-option">
                    <input type="radio" name="q${index}" value="${option.value}" required>
                    <span>${option.label}</span>
                </label>
            `;
        });

        optionsHTML += '</div>';

        questionFieldset.innerHTML = optionsHTML;
        questionsDiv.appendChild(questionFieldset);
    });

    // Update form submission
    document.getElementById('assessmentForm').onsubmit = async (e) => {
        await submitAssessment(e, assessmentType, assessment);
    };

    // Show modal
    modal.style.display = 'block';
    modal.setAttribute('aria-hidden', 'false');
}

async function submitAssessment(e, assessmentType, assessment) {
    e.preventDefault();

    const responses = [];
    const questions = assessment.questions;

    for (let i = 0; i < questions.length; i++) {
        const selected = document.querySelector(`input[name="q${i}"]:checked`);
        if (!selected) {
            alert('Please answer all questions');
            return;
        }
        responses.push(parseInt(selected.value));
    }

    try {
        const resultDiv = document.getElementById('assessmentResult');
        resultDiv.innerHTML = '<p>Analyzing your responses...</p>';

        // Call appropriate API endpoint
        let result;
        if (assessmentType === 'phq-9') {
            result = await api.submitPHQ9(responses);
        } else if (assessmentType === 'gad-7') {
            result = await api.submitGAD7(responses);
        } else if (assessmentType === 'dass-21') {
            result = await api.submitDASSP21(responses);
        }

        // Display result
        const subscaleResults = result.scores ? `
            <ul>
                <li>Depression: ${result.scores.depression} (${result.scores.depression_severity})</li>
                <li>Anxiety: ${result.scores.anxiety} (${result.scores.anxiety_severity})</li>
                <li>Stress: ${result.scores.stress} (${result.scores.stress_severity})</li>
            </ul>
        ` : '';

        let resultHTML = `
            <div class="alert alert-info">
                <h4>${assessment.title} Results</h4>
                <p><strong>Score:</strong> ${result.score}</p>
                <p><strong>Severity:</strong> ${result.severity}</p>
                ${subscaleResults}
                <p><strong>Recommendation:</strong> ${result.recommendation}</p>
                ${result.requires_follow_up ? '<p><strong>A private follow-up with qualified guidance personnel is recommended.</strong></p>' : ''}
            </div>
        `;

        resultDiv.innerHTML = resultHTML;

        // Reload assessment history after 2 seconds
        setTimeout(() => {
            loadAssessmentHistory();
        }, 2000);

    } catch (error) {
        document.getElementById('assessmentResult').innerHTML = `
            <div class="alert alert-danger">
                <p>Error submitting assessment: ${error.message}</p>
            </div>
        `;
    }
}

function closeAssessmentModal() {
    const modal = document.getElementById('assessmentModal');
    modal.style.display = 'none';
    modal.setAttribute('aria-hidden', 'true');
}

async function loadAssessmentHistory() {
    if (!isAuthenticated() || !isStudent()) return;

    try {
        const assessments = await api.getAssessmentHistory();
        const tbody = document.getElementById('assessmentHistoryBody');
        tbody.innerHTML = '';

        if (assessments.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4">No assessments yet</td></tr>';
            return;
        }

        assessments.forEach(assessment => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${assessment.assessment_type}</td>
                <td>${assessment.score}</td>
                <td><span class="sentiment-badge ${assessment.risk_level}">${assessment.risk_level}</span></td>
                <td>${new Date(assessment.assessment_date).toLocaleDateString()}</td>
            `;
            tbody.appendChild(row);
        });

    } catch (error) {
        console.error('Failed to load assessment history:', error);
    }
}

// Close modal when clicking outside
window.addEventListener('click', (event) => {
    const modal = document.getElementById('assessmentModal');
    if (event.target == modal) {
        modal.style.display = 'none';
    }
});
