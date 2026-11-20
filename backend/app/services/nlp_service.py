"""
NLP Service for Mental Health Chatbot
Uses TextBlob, VADER, and simple pattern matching for mental health awareness
"""

import json
import re
from typing import Tuple, Optional
from textblob import TextBlob
from nltk.sentiment import SentimentIntensityAnalyzer
import nltk

# Use VADER when its local data is available. Avoid downloading at runtime so
# the app can start reliably on machines without network access.
try:
    nltk.data.find('sentiment/vader_lexicon')
    sia = SentimentIntensityAnalyzer()
except LookupError:
    sia = None

# Mental health keywords and patterns
DEPRESSION_KEYWORDS = {
    'sad', 'depressed', 'hopeless', 'worthless', 'meaningless', 'empty',
    'lonely', 'isolated', 'tired', 'exhausted', 'fatigue', 'no energy',
    'can\'t sleep', 'sleep too much', 'insomnia', 'pain', 'ache',
    'want to die', 'suicide', 'hurt', 'harm', 'give up'
}

ANXIETY_KEYWORDS = {
    'anxious', 'worried', 'nervous', 'panic', 'fear', 'afraid',
    'stress', 'stressed', 'tense', 'overwhelmed', 'racing thoughts',
    'obsessive', 'compulsive', 'can\'t stop thinking', 'dread',
    'shortness of breath', 'pounding heart', 'dizzy', 'trembling'
}

STRESS_KEYWORDS = {
    'stressed', 'overwhelmed', 'pressure', 'busy', 'workload',
    'deadline', 'exam', 'performance', 'unable to cope', 'burden'
}

# Mental health awareness questions/responses
MENTAL_HEALTH_RESPONSES = {
    'help': "I'm here to listen and provide support. What's concerning you? Remember, seeking help is a sign of strength.",
    'suicide|die|hurt myself': "If you're having thoughts of harming yourself, please reach out to a counselor or crisis hotline immediately. Your life matters.",
    'sleep problem|insomnia|can\'t sleep': "Sleep issues are common in stress and anxiety. Try a regular schedule, avoid screens before bed, and consider talking to a counselor.",
    'stress|overwhelmed|pressure': "Many students feel this way. Have you talked to a counselor? They can help develop coping strategies.",
    'lonely|isolated|alone': "Connection is important. Consider reaching out to friends, joining groups, or talking to a counselor.",
    'grades|exam|test': "Academic pressure is real. Remember, grades don't define your worth. Want to talk about study strategies or test anxiety?",
    'relationship|friend|conflict': "Relationships can be challenging. Communication and understanding are key. Consider talking it through with someone you trust.",
    'family problem': "Family issues can be stressful. A counselor can help you work through these feelings and develop coping strategies.",
}

SUPPORTIVE_RESPONSES = [
    "I understand this is difficult. You're not alone.",
    "Thank you for sharing. It takes courage to open up.",
    "That sounds really challenging. Let's talk more about it.",
    "I hear you. Many students face similar struggles.",
    "Your feelings are valid. Would you like to discuss this further or connect with a counselor?",
    "I appreciate your honesty. Remember, seeking support is a sign of strength.",
]

class NLPService:
    """Natural Language Processing service for mental health chatbot."""

    @staticmethod
    def detect_sentiment(text: str) -> Tuple[str, float]:
        """
        Detect sentiment using VADER when available, with TextBlob fallback.
        Returns: (sentiment: str, score: float)
        """
        # TextBlob sentiment
        blob = TextBlob(text)
        textblob_score = blob.sentiment.polarity  # -1 to 1

        if sia:
            scores = sia.polarity_scores(text)
            vader_score = scores['compound']  # -1 to 1
            avg_score = (vader_score + textblob_score) / 2
        else:
            avg_score = textblob_score

        # Classify
        if avg_score > 0.1:
            sentiment = "positive"
        elif avg_score < -0.1:
            sentiment = "negative"
        else:
            sentiment = "neutral"

        return sentiment, avg_score

    @staticmethod
    def detect_emotions(text: str) -> Optional[str]:
        """
        Detect emotions from text based on keywords.
        Returns: emotion string or None
        """
        text_lower = text.lower()

        # Check for depression indicators
        if any(keyword in text_lower for keyword in DEPRESSION_KEYWORDS):
            return "depressed"

        # Check for anxiety indicators
        if any(keyword in text_lower for keyword in ANXIETY_KEYWORDS):
            return "anxious"

        # Check for stress indicators
        if any(keyword in text_lower for keyword in STRESS_KEYWORDS):
            return "stressed"

        # Check for positive emotions
        positive_words = {'happy', 'good', 'great', 'wonderful', 'excellent', 'love', 'enjoy', 'fun'}
        if any(word in text_lower for word in positive_words):
            return "happy"

        return None

    @staticmethod
    def generate_response(user_message: str, emotion: Optional[str] = None) -> str:
        """
        Generate an empathetic response based on user message and detected emotion.
        """
        text_lower = user_message.lower()

        # Check for critical situations
        critical_patterns = [
            r'\bsuicid(?:e|al)\b',
            r'\bkill myself\b',
            r'\bend my life\b',
            r'\bwant to die\b',
            r'\bwish i (?:was|were) dead\b',
            r'\bbetter off dead\b',
            r'\b(?:hurt|harm) myself\b'
        ]
        if any(re.search(pattern, text_lower) for pattern in critical_patterns):
            return """I'm really concerned about what you've shared. Please reach out to a crisis counselor or hotline immediately:
- Talk to a counselor in your institution
- Contact local emergency services if you may act on these thoughts
- You matter and help is available. Please seek support now."""

        # Check for specific topics
        for pattern, response in MENTAL_HEALTH_RESPONSES.items():
            if re.search(pattern, text_lower):
                return response

        # Emotion-based responses
        if emotion == "depressed":
            return "It sounds like you're feeling really down. These feelings are temporary, and support is available. Have you considered speaking with a counselor?"
        elif emotion == "anxious":
            return "Anxiety can be overwhelming. Try some grounding techniques: name 5 things you see, 4 you hear, 3 you feel, 2 you smell, 1 you taste. A counselor can help with more strategies."
        elif emotion == "stressed":
            return "Student life can be stressful. Remember to take breaks, practice self-care, and don't hesitate to reach out. Your counselor is here to help."
        elif emotion == "happy":
            return "I'm glad you're feeling good! It's great to celebrate the positive moments. Feel free to reach out anytime you need support."

        # Default supportive response
        import random
        return random.choice(SUPPORTIVE_RESPONSES)

    @staticmethod
    def contains_crisis_language(text: str) -> bool:
        text_lower = text.lower()
        patterns = [
            r'\bsuicid(?:e|al)\b', r'\bkill myself\b', r'\bend my life\b',
            r'\bwant to die\b', r'\bwish i (?:was|were) dead\b',
            r'\bbetter off dead\b', r'\b(?:hurt|harm) myself\b'
        ]
        return any(re.search(pattern, text_lower) for pattern in patterns)

    @staticmethod
    def extract_keywords(text: str) -> list:
        """Extract important keywords from text."""
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'is', 'am', 'are', 'was', 'were'}

        words = text.lower().split()
        keywords = [word.strip('.,!?;:') for word in words if word not in stop_words and len(word) > 3]
        return keywords

    @staticmethod
    def assess_risk_from_chat(messages: list) -> Tuple[str, float]:
        """
        Assess mental health risk based on chat history.
        Returns: (risk_level: str, risk_score: float)
        """
        if not messages:
            return "low", 0.0

        negative_count = 0
        depression_indicators = 0
        anxiety_indicators = 0
        critical_count = 0

        for msg in messages:
            text = msg.lower() if isinstance(msg, str) else json.dumps(msg).lower()

            # Count negative sentiments
            sentiment, score = NLPService.detect_sentiment(text)
            if sentiment == "negative":
                negative_count += 1

            # Check for concerning patterns
            critical_keywords = ['suicide', 'die', 'kill myself', 'harm', 'hurt myself']
            if any(kw in text for kw in critical_keywords):
                critical_count += 1

            # Check for depression
            if any(kw in text for kw in DEPRESSION_KEYWORDS):
                depression_indicators += 1

            # Check for anxiety
            if any(kw in text for kw in ANXIETY_KEYWORDS):
                anxiety_indicators += 1

        # Calculate risk score
        risk_score = (negative_count + depression_indicators * 2 + anxiety_indicators + critical_count * 5) / max(len(messages), 1) / 5

        # Normalize to 0-1
        risk_score = min(risk_score, 1.0)

        # Classify risk
        if critical_count > 0:
            risk_level = "severe"
        elif risk_score >= 0.7:
            risk_level = "high"
        elif risk_score >= 0.4:
            risk_level = "moderate"
        else:
            risk_level = "low"

        return risk_level, risk_score

if __name__ == "__main__":
    # Test the service
    test_messages = [
        "I'm feeling really depressed today",
        "I can't focus on my studies",
        "Everything feels hopeless",
    ]

    for msg in test_messages:
        sentiment, score = NLPService.detect_sentiment(msg)
        emotion = NLPService.detect_emotions(msg)
        response = NLPService.generate_response(msg, emotion)
        print(f"Message: {msg}")
        print(f"Sentiment: {sentiment} ({score:.2f})")
        print(f"Emotion: {emotion}")
        print(f"Response: {response}\n")

    risk_level, risk_score = NLPService.assess_risk_from_chat(test_messages)
    print(f"Overall Risk Level: {risk_level} ({risk_score:.2f})")
