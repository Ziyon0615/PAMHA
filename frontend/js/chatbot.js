/* Chatbot Module */

let currentSessionId = null;
let chatbotInitialized = false;

function initializeChatbot() {
    if (!currentSessionId) {
        currentSessionId = `session_${Date.now()}`;
    }

    const chatForm = document.getElementById('chatForm');
    const chatMessages = document.getElementById('chatMessages');

    if (chatForm && !chatbotInitialized) {
        chatForm.addEventListener('submit', handleChatSubmit);
        chatbotInitialized = true;
    }

    if (chatMessages && chatMessages.children.length === 0) {
        if (typeof isAuthenticated === 'function' && isAuthenticated()) {
            loadChatHistory();
        } else {
            addMessageToChat(
                "Welcome! Please log in first, then I can support your mental health journey.",
                'bot'
            );
        }
    }
}

async function handleChatSubmit(e) {
    e.preventDefault();

    const input = document.getElementById('chatInput');
    const message = input.value.trim();

    if (!message) return;

    if (typeof isAuthenticated === 'function' && !isAuthenticated()) {
        addMessageToChat('Please log in before using chat support.', 'bot', 'error');
        return;
    }

    // Add user message to chat
    addMessageToChat(message, 'user');
    input.value = '';

    try {
        // Show typing indicator
        showTypingIndicator();

        // Send message to API
        const response = await api.sendChatMessage(message, currentSessionId);

        // Remove typing indicator
        removeTypingIndicator();

        // Add bot response
        addMessageToChat(
            response.response,
            'bot',
            response.sentiment,
            response.emotion_detected
        );

        // Update session ID
        currentSessionId = response.session_id;

    } catch (error) {
        removeTypingIndicator();
        const errorMessage = error.message || 'Please try again.';
        addMessageToChat(
            `Sorry, I encountered an error: ${errorMessage}`,
            'bot',
            'error'
        );
        console.error('Chat error:', error);
    }
}

function addMessageToChat(text, sender, sentiment = null, emotion = null) {
    const messagesDiv = document.getElementById('chatMessages');
    if (!messagesDiv) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    
    let contentHTML = `<div class="message-content">${escapeHtml(text)}</div>`;

    if (sender === 'bot' && (sentiment || emotion)) {
        contentHTML += '<div class="message-meta">';
        if (sentiment) {
            contentHTML += `<span class="sentiment-badge ${sentiment}">${sentiment}</span>`;
        }
        if (emotion) {
            contentHTML += `<span class="emotion-badge">${emotion}</span>`;
        }
        contentHTML += '</div>';
    }

    messageDiv.innerHTML = contentHTML;
    messagesDiv.appendChild(messageDiv);

    // Scroll to bottom
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function showTypingIndicator() {
    const messagesDiv = document.getElementById('chatMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot typing-indicator';
    typingDiv.id = 'typing-indicator';
    typingDiv.innerHTML = `
        <div class="message-content">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    messagesDiv.appendChild(typingDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeTypingIndicator() {
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

async function loadChatHistory() {
    try {
        const history = await api.getChatHistory(currentSessionId);
        const messagesDiv = document.getElementById('chatMessages');
        
        // Clear existing messages
        messagesDiv.innerHTML = '';

        history.forEach(conv => {
            // Add user message
            addMessageToChat(conv.message, 'user');
            // Add bot response
            addMessageToChat(
                conv.response,
                'bot',
                conv.sentiment,
                conv.emotion_detected
            );
        });

    } catch (error) {
        console.error('Failed to load chat history:', error);
        // Initialize with welcome message
        addMessageToChat(
            "Welcome! I'm here to support your mental health journey. How are you feeling today?",
            'bot'
        );
    }
}

function clearChatHistory() {
    if (confirm('Are you sure you want to clear the chat history?')) {
        document.getElementById('chatMessages').innerHTML = '';
        currentSessionId = `session_${Date.now()}`;
        addMessageToChat(
            "Chat history cleared. How can I help you today?",
            'bot'
        );
    }
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Quick suggestion buttons
function sendQuickSuggestion(suggestion) {
    const input = document.getElementById('chatInput');
    input.value = suggestion;
    document.getElementById('chatForm').dispatchEvent(new Event('submit'));
}
