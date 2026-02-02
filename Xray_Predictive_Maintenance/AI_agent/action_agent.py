from c8y_api.model import Alarm
from datetime import datetime, timezone

def execute_actions(c8y, device_id, assessment):
    """
    Execute platform actions based on AI risk assessment.
    Maps risk levels to appropriate alarm severities.
    """
    
    risk_level = assessment.get("risk_level", "").upper()
    explanation = assessment.get("explanation", "No explanation provided")
    recommended_action = assessment.get("recommended_action", "")
    
    # Combine explanation and recommended action for alarm text
    alarm_text = f"{explanation}\n\nRecommended Action: {recommended_action}"
    
    # Risk level to severity mapping
    severity_map = {
        "HIGH": "CRITICAL",
        "MEDIUM": "MAJOR",
        "LOW": "MINOR"
    }
    
    severity = severity_map.get(risk_level)
    
    if severity:
        alarm = Alarm(
            type="c8y_PredictiveFailure",
            severity=severity,
            text=alarm_text,
            source=device_id,
            time=datetime.now(timezone.utc),
            status="ACTIVE"
        )
        c8y.alarms.create(alarm)
        return f"Alarm raised: {severity} severity for {risk_level} risk level"
    else:
        return f"No action taken - Unknown risk level: {risk_level}"