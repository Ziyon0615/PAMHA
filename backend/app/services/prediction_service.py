"""
Machine Learning Prediction Service for Mental Health Risk Assessment
Uses pre-trained models and pattern analysis for depression and anxiety prediction
"""

import json
from typing import Dict, Tuple, List
from datetime import datetime
import numpy as np

class MentalHealthPredictionService:
    """Service for predicting mental health risks using ML-based assessments."""

    # PHQ-9 (Patient Health Questionnaire-9) - Depression Screening
    PHQ_9_THRESHOLDS = {
        0: (0, 4, "minimal"),
        1: (5, 9, "mild"),
        2: (10, 14, "moderate"),
        3: (15, 19, "moderately severe"),
        4: (20, 27, "severe")
    }

    # GAD-7 (Generalized Anxiety Disorder-7) - Anxiety Screening
    GAD_7_THRESHOLDS = {
        0: (0, 4, "minimal"),
        1: (5, 9, "mild"),
        2: (10, 14, "moderate"),
        3: (15, 21, "severe")
    }

    # DASS-21 (Depression, Anxiety, Stress Scale)
    DASS_21_THRESHOLDS = {
        'depression': {
            0: (0, 9, "normal"),
            1: (10, 13, "mild"),
            2: (14, 20, "moderate"),
            3: (21, 27, "severe"),
            4: (28, 63, "extremely severe")
        },
        'anxiety': {
            0: (0, 7, "normal"),
            1: (8, 9, "mild"),
            2: (10, 14, "moderate"),
            3: (15, 19, "severe"),
            4: (20, 42, "extremely severe")
        },
        'stress': {
            0: (0, 14, "normal"),
            1: (15, 18, "mild"),
            2: (19, 25, "moderate"),
            3: (26, 33, "severe"),
            4: (34, 63, "extremely severe")
        }
    }

    @staticmethod
    def assess_phq_9(responses: List[int]) -> Tuple[int, str, str]:
        """
        Assess depression using PHQ-9 questionnaire.
        Responses: List of 9 answers (0-3 each)
        Returns: (score, severity, recommendation)
        """
        if len(responses) != 9:
            raise ValueError("PHQ-9 requires exactly 9 responses")

        total_score = sum(responses)

        # Determine severity
        severity = ""
        for level, (min_score, max_score, severity_name) in MentalHealthPredictionService.PHQ_9_THRESHOLDS.items():
            if min_score <= total_score <= max_score:
                severity = severity_name
                break

        # Generate recommendation
        if total_score >= 15:
            recommendation = "High depression risk detected. Counseling recommended."
        elif total_score >= 10:
            recommendation = "Moderate depression indicators. Consider speaking with a counselor."
        elif total_score >= 5:
            recommendation = "Mild symptoms detected. Monitor your mental health."
        else:
            recommendation = "No significant depression symptoms detected."

        return total_score, severity, recommendation

    @staticmethod
    def assess_gad_7(responses: List[int]) -> Tuple[int, str, str]:
        """
        Assess anxiety using GAD-7 questionnaire.
        Responses: List of 7 answers (0-3 each)
        Returns: (score, severity, recommendation)
        """
        if len(responses) != 7:
            raise ValueError("GAD-7 requires exactly 7 responses")

        total_score = sum(responses)

        # Determine severity
        severity = ""
        for level, (min_score, max_score, severity_name) in MentalHealthPredictionService.GAD_7_THRESHOLDS.items():
            if min_score <= total_score <= max_score:
                severity = severity_name
                break

        # Generate recommendation
        if total_score >= 15:
            recommendation = "High anxiety risk detected. Counseling recommended."
        elif total_score >= 10:
            recommendation = "Moderate anxiety indicators. Consider speaking with a counselor."
        elif total_score >= 5:
            recommendation = "Mild symptoms detected. Monitor your mental health."
        else:
            recommendation = "No significant anxiety symptoms detected."

        return total_score, severity, recommendation

    @staticmethod
    def assess_dass_21(responses: List[int]) -> Tuple[Dict, str, str]:
        """
        Assess depression, anxiety, and stress using DASS-21.
        Responses: List of 21 answers (0-3 each)
        Returns: (scores_dict, overall_severity, recommendation)
        """
        if len(responses) != 21:
            raise ValueError("DASS-21 requires exactly 21 responses")

        # DASS-21 scoring: specific items for each construct
        # Depression: items 3, 5, 10, 13, 16, 17, 21 (multiply by 2)
        # Anxiety: items 2, 4, 7, 9, 15, 19, 20 (multiply by 2)
        # Stress: items 1, 6, 8, 11, 12, 14, 18 (multiply by 2)

        depression_items = [responses[i] for i in [2, 4, 9, 12, 15, 16, 20]]
        anxiety_items = [responses[i] for i in [1, 3, 6, 8, 14, 18, 19]]
        stress_items = [responses[i] for i in [0, 5, 7, 10, 11, 13, 17]]

        depression_score = sum(depression_items) * 2
        anxiety_score = sum(anxiety_items) * 2
        stress_score = sum(stress_items) * 2

        # Determine severity levels
        def get_severity(score, scale_type):
            for level, (min_s, max_s, severity_name) in MentalHealthPredictionService.DASS_21_THRESHOLDS[scale_type].items():
                if min_s <= score <= max_s:
                    return severity_name
            return "unknown"

        depression_severity = get_severity(depression_score, 'depression')
        anxiety_severity = get_severity(anxiety_score, 'anxiety')
        stress_severity = get_severity(stress_score, 'stress')

        scores = {
            'depression': depression_score,
            'anxiety': anxiety_score,
            'stress': stress_score,
            'depression_severity': depression_severity,
            'anxiety_severity': anxiety_severity,
            'stress_severity': stress_severity
        }

        # Determine overall severity using the most severe subscale classification.
        severity_rank = {
            "normal": 0,
            "mild": 1,
            "moderate": 2,
            "severe": 3,
            "extremely severe": 4
        }
        overall_severity = max(
            (depression_severity, anxiety_severity, stress_severity),
            key=lambda value: severity_rank.get(value, -1)
        )

        if overall_severity == "extremely severe":
            recommendation = "Immediate counseling recommended. High mental health risk detected."
        elif overall_severity == "severe":
            recommendation = "Prompt counseling is recommended to review these results."
        elif overall_severity == "moderate":
            recommendation = "Counseling session recommended to address mental health concerns."
        elif overall_severity == "mild":
            recommendation = "Consider scheduling a counseling session for support."
        else:
            recommendation = "No significant mental health concerns detected."

        return scores, overall_severity, recommendation

    @staticmethod
    def predict_risk_from_behavioral_data(data: Dict) -> Tuple[float, float, float, str, str]:
        """
        Predict mental health risks based on behavioral patterns.
        
        Input data should include:
        - attendance_rate: 0-100 (%)
        - academic_performance: 0-100 (%)
        - social_engagement: 0-100 (%)
        - chat_frequency: number of messages
        - negative_sentiment_ratio: 0-1 (proportion of negative messages)
        - sleep_pattern: "irregular", "poor", "normal"
        - assignment_submission_rate: 0-100 (%)
        
        Returns: (depression_risk, anxiety_risk, stress_risk, overall_risk_level, reason)
        """
        depression_risk = 0.0
        anxiety_risk = 0.0
        stress_risk = 0.0
        reasons = []

        # Attendance impact on depression
        attendance = data.get('attendance_rate', 0)
        if attendance < 50:
            depression_risk += 0.3
            reasons.append("Low attendance linked to depression indicators")
        elif attendance < 75:
            depression_risk += 0.15

        # Academic performance impact on stress/anxiety
        academic_perf = data.get('academic_performance', 0)
        if academic_perf < 60:
            stress_risk += 0.3
            anxiety_risk += 0.25
            reasons.append("Poor academic performance causing stress and anxiety")
        elif academic_perf < 75:
            stress_risk += 0.15

        # Social engagement impact on depression
        social_eng = data.get('social_engagement', 0)
        if social_eng < 30:
            depression_risk += 0.25
            reasons.append("Low social engagement indicates possible depression")
        elif social_eng < 60:
            depression_risk += 0.1

        # Chat sentiment analysis
        negative_sentiment = data.get('negative_sentiment_ratio', 0)
        if negative_sentiment > 0.5:
            depression_risk += 0.2
            anxiety_risk += 0.15
            reasons.append("Frequent negative sentiment in conversations")

        # Sleep patterns
        sleep_pattern = data.get('sleep_pattern', 'normal')
        if sleep_pattern == 'poor':
            depression_risk += 0.2
            anxiety_risk += 0.15
            reasons.append("Poor sleep patterns affecting mental health")
        elif sleep_pattern == 'irregular':
            depression_risk += 0.1
            anxiety_risk += 0.1

        # Assignment submission
        assignment_rate = data.get('assignment_submission_rate', 0)
        if assignment_rate < 60:
            stress_risk += 0.25
            reasons.append("Difficulty keeping up with assignments")
        elif assignment_rate < 80:
            stress_risk += 0.1

        # Normalize risks to 0-1 range
        depression_risk = min(depression_risk, 1.0)
        anxiety_risk = min(anxiety_risk, 1.0)
        stress_risk = min(stress_risk, 1.0)

        # Calculate average risk for overall assessment
        overall_risk_score = (depression_risk + anxiety_risk + stress_risk) / 3

        # Determine overall risk level
        if overall_risk_score >= 0.7:
            overall_risk_level = "severe"
        elif overall_risk_score >= 0.5:
            overall_risk_level = "high"
        elif overall_risk_score >= 0.3:
            overall_risk_level = "moderate"
        else:
            overall_risk_level = "low"

        reason = " | ".join(reasons) if reasons else "Behavioral patterns within normal range"

        return depression_risk, anxiety_risk, stress_risk, overall_risk_level, reason

    @staticmethod
    def generate_recommendations(depression_risk: float, anxiety_risk: float, 
                                stress_risk: float, overall_risk_level: str) -> List[str]:
        """Generate personalized recommendations based on risk levels."""
        recommendations = []

        if overall_risk_level == "severe":
            recommendations.append("Schedule an immediate appointment with a counselor")
            recommendations.append("Consider reaching out to a mental health crisis line if needed")
        elif overall_risk_level == "high":
            recommendations.append("Schedule a counseling session within the week")
            recommendations.append("Try stress management techniques (meditation, exercise)")

        if depression_risk >= 0.6:
            recommendations.append("Consider engaging in social activities or group sessions")
            recommendations.append("Maintain regular sleep schedule and exercise routine")
            recommendations.append("Talk to someone you trust about how you're feeling")

        if anxiety_risk >= 0.6:
            recommendations.append("Try grounding techniques when feeling anxious")
            recommendations.append("Practice breathing exercises or mindfulness")
            recommendations.append("Limit caffeine intake and take regular breaks")

        if stress_risk >= 0.6:
            recommendations.append("Break tasks into smaller, manageable chunks")
            recommendations.append("Take regular breaks during study sessions")
            recommendations.append("Balance academic work with leisure activities")

        if not recommendations:
            recommendations.append("Continue maintaining healthy habits")
            recommendations.append("Feel free to reach out to a counselor anytime for support")

        return recommendations

if __name__ == "__main__":
    # Test PHQ-9
    phq9_responses = [0, 1, 2, 1, 0, 1, 2, 1, 1]
    score, severity, rec = MentalHealthPredictionService.assess_phq_9(phq9_responses)
    print(f"PHQ-9: Score={score}, Severity={severity}, Recommendation={rec}\n")

    # Test GAD-7
    gad7_responses = [1, 2, 1, 0, 1, 2, 1]
    score, severity, rec = MentalHealthPredictionService.assess_gad_7(gad7_responses)
    print(f"GAD-7: Score={score}, Severity={severity}, Recommendation={rec}\n")

    # Test behavioral prediction
    behavioral_data = {
        'attendance_rate': 45,
        'academic_performance': 65,
        'social_engagement': 35,
        'chat_frequency': 50,
        'negative_sentiment_ratio': 0.4,
        'sleep_pattern': 'irregular',
        'assignment_submission_rate': 70
    }
    dep, anx, str_r, overall, reason = MentalHealthPredictionService.predict_risk_from_behavioral_data(behavioral_data)
    print(f"Behavioral Prediction:")
    print(f"Depression Risk: {dep:.2f}, Anxiety Risk: {anx:.2f}, Stress Risk: {str_r:.2f}")
    print(f"Overall Risk Level: {overall}")
    print(f"Reason: {reason}")
