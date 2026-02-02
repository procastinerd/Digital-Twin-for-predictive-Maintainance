'''
ML-Based Sensor Failure Prediction System
Features:
- Random Forest Classifier for failure prediction
- Improved trend calculation using linear regression
- Comprehensive error handling
- Fixed alarm creation logic (only MEDIUM/HIGH risk)
- Feature engineering with temporal context
- Diagnostic mode for troubleshooting
'''

import os
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Tuple, Optional
import statistics
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import joblib
from c8y_api import CumulocityApi
from c8y_api.model import Measurement, Alarm, Event

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
class Config:
    BASE_URL = os.getenv("C8Y_BASE_URL", "https://accentureiot.eu-latest.cumulocity.com")
    TENANT_ID = os.getenv("C8Y_TENANT_ID", "t1260268785")
    USERNAME = os.getenv("C8Y_USERNAME", "anup.devlikar@accenture.com")
    PASSWORD = os.getenv("C8Y_PASSWORD", "Ascpdd@123")
    DEVICE_ID = "611366645"
    MIN_DATA_POINTS = 10
    MODEL_PATH = "failure_prediction_model.pkl"
    SCALER_PATH = "feature_scaler.pkl"
    
    # Fixed date range with 40 data points
    START_DATE = datetime(2026, 1, 19, 0, 0, 0, tzinfo=timezone.utc)
    END_DATE = datetime(2026, 1, 21, 20, 0, 0, tzinfo=timezone.utc)
    
    # Enable diagnostic mode to inspect measurements
    DIAGNOSTIC_MODE = False

class FeatureEngineering:
    """Advanced feature extraction from temperature data"""
    
    @staticmethod
    def calculate_linear_trend(values: List[float], times: List[datetime]) -> float:
        """
        Calculate temperature trend using linear regression
        Returns: slope (°C per hour)
        """
        try:
            if len(values) < 2:
                return 0.0
            
            # Convert times to hours from start
            start_time = times[0]
            x = np.array([(t - start_time).total_seconds() / 3600 for t in times])
            y = np.array(values)
            
            # Linear regression: y = mx + b
            n = len(x)
            denominator = n * np.sum(x**2) - np.sum(x)**2
            if denominator == 0:
                return 0.0
            
            slope = (n * np.sum(x * y) - np.sum(x) * np.sum(y)) / denominator
            
            return float(slope)
        except Exception as e:
            logger.warning(f"Trend calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def calculate_rate_of_change(values: List[float]) -> float:
        """Calculate average rate of temperature change between consecutive readings"""
        try:
            if len(values) < 2:
                return 0.0
            
            changes = [abs(values[i] - values[i-1]) for i in range(1, len(values))]
            return statistics.mean(changes)
        except Exception as e:
            logger.warning(f"Rate of change calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def calculate_acceleration(values: List[float]) -> float:
        """Calculate temperature acceleration (second derivative)"""
        try:
            if len(values) < 3:
                return 0.0
            
            # First derivative (velocity)
            velocities = [values[i] - values[i-1] for i in range(1, len(values))]
            # Second derivative (acceleration)
            accelerations = [velocities[i] - velocities[i-1] for i in range(1, len(velocities))]
            
            return statistics.mean(accelerations) if accelerations else 0.0
        except Exception as e:
            logger.warning(f"Acceleration calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def calculate_crossing_rate(values: List[float], threshold: float) -> float:
        """Calculate how often temperature crosses a threshold (instability indicator)"""
        try:
            if len(values) < 2:
                return 0.0
            
            crossings = sum(1 for i in range(1, len(values)) 
                          if (values[i] > threshold and values[i-1] <= threshold) or
                             (values[i] <= threshold and values[i-1] > threshold))
            
            return crossings / len(values)
        except Exception as e:
            logger.warning(f"Crossing rate calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def calculate_time_above_threshold(values: List[float], threshold: float) -> float:
        """Calculate percentage of time above threshold"""
        try:
            if not values:
                return 0.0
            return sum(1 for v in values if v > threshold) / len(values) * 100
        except Exception as e:
            logger.warning(f"Time above threshold calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def extract_features(temp_data: List[Dict]) -> Dict[str, float]:
        """
        Extract comprehensive features from temperature data
        Returns: Dictionary of feature names and values
        """
        try:
            if not temp_data or len(temp_data) < Config.MIN_DATA_POINTS:
                raise ValueError(f"Insufficient data points: {len(temp_data)}")
            
            values = [t['value'] for t in temp_data]
            times = [t['time'] for t in temp_data]
            
            features = {
                # Basic statistics
                'avg_temp': statistics.mean(values),
                'max_temp': max(values),
                'min_temp': min(values),
                'std_dev': statistics.stdev(values) if len(values) > 1 else 0.0,
                'temp_range': max(values) - min(values),
                
                # Trend and dynamics
                'linear_trend': FeatureEngineering.calculate_linear_trend(values, times),
                'rate_of_change': FeatureEngineering.calculate_rate_of_change(values),
                'acceleration': FeatureEngineering.calculate_acceleration(values),
                
                # Recent behavior (last 20% of data)
                'recent_avg': statistics.mean(values[-max(5, len(values)//5):]),
                'recent_max': max(values[-max(5, len(values)//5):]),
                
                # Threshold-based features
                'time_above_22': FeatureEngineering.calculate_time_above_threshold(values, 22),
                'time_above_25': FeatureEngineering.calculate_time_above_threshold(values, 25),
                'crossing_rate_22': FeatureEngineering.calculate_crossing_rate(values, 22),
                
                # Percentiles
                'percentile_75': np.percentile(values, 75),
                'percentile_90': np.percentile(values, 90),
            }
            
            return features
        
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            raise

class FailurePredictionModel:
    """ML-based failure prediction model"""
    
    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_names = [
            'avg_temp', 'max_temp', 'std_dev', 'linear_trend', 'rate_of_change',
            'acceleration', 'recent_avg', 'time_above_22', 'crossing_rate_22', 'percentile_90'
        ]
    
    def create_synthetic_training_data(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Create synthetic training data based on domain knowledge
        In production, replace with real historical failure data
        """
        logger.info("Creating synthetic training data...")
        
        np.random.seed(42)
        n_samples = 1000
        
        # Features: [avg_temp, max_temp, std_dev, linear_trend, rate_of_change, 
        #            acceleration, recent_avg, time_above_22, crossing_rate_22, percentile_90]
        
        # LOW RISK samples (60%)
        low_risk_samples = int(n_samples * 0.6)
        X_low = np.column_stack([
            np.random.normal(20, 1.5, low_risk_samples),  # avg_temp
            np.random.normal(23, 2, low_risk_samples),    # max_temp
            np.random.normal(2, 0.5, low_risk_samples),   # std_dev
            np.random.normal(0, 0.02, low_risk_samples),  # linear_trend
            np.random.normal(0.3, 0.1, low_risk_samples), # rate_of_change
            np.random.normal(0, 0.01, low_risk_samples),  # acceleration
            np.random.normal(20, 1.5, low_risk_samples),  # recent_avg
            np.random.uniform(0, 20, low_risk_samples),   # time_above_22
            np.random.uniform(0, 0.2, low_risk_samples),  # crossing_rate_22
            np.random.normal(22, 1.5, low_risk_samples),  # percentile_90
        ])
        y_low = np.zeros(low_risk_samples)
        
        # MEDIUM RISK samples (25%)
        medium_risk_samples = int(n_samples * 0.25)
        X_medium = np.column_stack([
            np.random.normal(23, 1, medium_risk_samples),
            np.random.normal(26, 1.5, medium_risk_samples),
            np.random.normal(3.5, 0.8, medium_risk_samples),
            np.random.normal(0.08, 0.03, medium_risk_samples),
            np.random.normal(0.6, 0.15, medium_risk_samples),
            np.random.normal(0.02, 0.01, medium_risk_samples),
            np.random.normal(23.5, 1, medium_risk_samples),
            np.random.uniform(40, 70, medium_risk_samples),
            np.random.uniform(0.2, 0.5, medium_risk_samples),
            np.random.normal(25, 1.5, medium_risk_samples),
        ])
        y_medium = np.ones(medium_risk_samples)
        
        # HIGH RISK samples (15%)
        high_risk_samples = n_samples - low_risk_samples - medium_risk_samples
        X_high = np.column_stack([
            np.random.normal(25, 1.5, high_risk_samples),
            np.random.normal(28, 2, high_risk_samples),
            np.random.normal(5, 1, high_risk_samples),
            np.random.normal(0.15, 0.05, high_risk_samples),
            np.random.normal(1.0, 0.2, high_risk_samples),
            np.random.normal(0.05, 0.02, high_risk_samples),
            np.random.normal(26, 1.5, high_risk_samples),
            np.random.uniform(70, 100, high_risk_samples),
            np.random.uniform(0.5, 1.0, high_risk_samples),
            np.random.normal(27, 2, high_risk_samples),
        ])
        y_high = np.full(high_risk_samples, 2)
        
        # Combine all samples
        X = np.vstack([X_low, X_medium, X_high])
        y = np.concatenate([y_low, y_medium, y_high])
        
        # Shuffle
        shuffle_idx = np.random.permutation(len(X))
        X = X[shuffle_idx]
        y = y[shuffle_idx]
        
        logger.info(f"Created {len(X)} synthetic samples")
        return X, y
    
    def train(self, X: np.ndarray, y: np.ndarray):
        """Train the Random Forest model"""
        try:
            logger.info("Training failure prediction model...")
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Scale features
            self.scaler = StandardScaler()
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train Random Forest
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                class_weight='balanced'  # Handle class imbalance
            )
            
            self.model.fit(X_train_scaled, y_train)
            
            # Evaluate
            train_score = self.model.score(X_train_scaled, y_train)
            test_score = self.model.score(X_test_scaled, y_test)
            
            logger.info(f"Model training complete - Train accuracy: {train_score:.3f}, Test accuracy: {test_score:.3f}")
            
            # Feature importance
            feature_importance = self.model.feature_importances_
            logger.info("Feature importances:")
            for name, importance in zip(self.feature_names, feature_importance):
                logger.info(f"  {name}: {importance:.3f}")
            
        except Exception as e:
            logger.error(f"Model training failed: {e}")
            raise
    
    def save_model(self):
        """Save trained model and scaler"""
        try:
            joblib.dump(self.model, Config.MODEL_PATH)
            joblib.dump(self.scaler, Config.SCALER_PATH)
            logger.info(f"Model saved to {Config.MODEL_PATH}")
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            raise
    
    def load_model(self):
        """Load trained model and scaler"""
        try:
            if os.path.exists(Config.MODEL_PATH) and os.path.exists(Config.SCALER_PATH):
                self.model = joblib.load(Config.MODEL_PATH)
                self.scaler = joblib.load(Config.SCALER_PATH)
                logger.info("Model loaded successfully")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def predict(self, features: Dict[str, float]) -> Tuple[int, np.ndarray]:
        """
        Predict failure risk
        Returns: (risk_class, probability_array)
        risk_class: 0=LOW, 1=MEDIUM, 2=HIGH
        """
        try:
            if self.model is None or self.scaler is None:
                raise ValueError("Model not trained or loaded")
            
            # Extract features in correct order
            feature_vector = np.array([[
                features['avg_temp'],
                features['max_temp'],
                features['std_dev'],
                features['linear_trend'],
                features['rate_of_change'],
                features['acceleration'],
                features['recent_avg'],
                features['time_above_22'],
                features['crossing_rate_22'],
                features['percentile_90']
            ]])
            
            # Scale and predict
            feature_scaled = self.scaler.transform(feature_vector)
            risk_class = self.model.predict(feature_scaled)[0]
            probabilities = self.model.predict_proba(feature_scaled)[0]
            
            return int(risk_class), probabilities
        
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise

class CumulocityIntegration:
    """Handle all Cumulocity IoT platform interactions"""
    
    def __init__(self):
        self.c8y = None
    
    def connect(self) -> bool:
        """Establish connection to Cumulocity"""
        try:
            logger.info("Connecting to Cumulocity...")
            self.c8y = CumulocityApi(
                base_url=Config.BASE_URL,
                tenant_id=Config.TENANT_ID,
                username=Config.USERNAME,
                password=Config.PASSWORD
            )
            logger.info("Connected to Cumulocity successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Cumulocity: {e}")
            return False
    
    def diagnose_measurements(self, start_time: datetime, end_time: datetime):
        """Diagnose what measurements are available (for troubleshooting)"""
        try:
            logger.info("=" * 70)
            logger.info("DIAGNOSTIC MODE: Inspecting available measurements...")
            logger.info("=" * 70)
            
            measurements = list(self.c8y.measurements.get_all(
                source=Config.DEVICE_ID,
                date_from=start_time,
                date_to=end_time,
                page_size=50
            ))
            
            logger.info(f"Total measurements found: {len(measurements)}")
            
            if len(measurements) > 0:
                logger.info("\nFirst 3 measurements structure:")
                for i, m in enumerate(measurements[:3], 1):
                    logger.info(f"\n--- Measurement #{i} ---")
                    logger.info(f"Type: {m.type}")
                    logger.info(f"Time: {m.time}")
                    
                    # Inspect all attributes
                    for attr in dir(m):
                        if not attr.startswith('_') and attr not in ['c8y', 'fragments']:
                            try:
                                val = getattr(m, attr)
                                if hasattr(val, '__dict__') and not callable(val):
                                    logger.info(f"{attr}: {val.__dict__}")
                            except:
                                pass
            
            logger.info("=" * 70)
            
        except Exception as e:
            logger.error(f"Diagnostic failed: {e}")
    
    def fetch_temperature_data(
        self, 
        start_time: datetime, 
        end_time: datetime
    ) -> List[Dict]:
        """Fetch temperature measurements from device"""
        try:
            logger.info(f"Fetching data from {start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}")
            
            measurements = self.c8y.measurements.get_all(
                source=Config.DEVICE_ID,
                date_from=start_time,
                date_to=end_time,
                page_size=2000
            )
            
            temp_data = []
            for m in measurements:
                # Try multiple common temperature fragment patterns
                temp_value = None
                
                # Pattern 1: m.Temperature.temperature.value
                if hasattr(m, "Temperature") and hasattr(m.Temperature, "temperature"):
                    temp_value = m.Temperature.temperature.value
                
                # Pattern 2: m.c8y_Temperature.T.value
                elif hasattr(m, "c8y_Temperature") and hasattr(m.c8y_Temperature, "T"):
                    temp_value = m.c8y_Temperature.T.value
                
                # Pattern 3: m.temperature.value (direct)
                elif hasattr(m, "temperature") and hasattr(m.temperature, "value"):
                    temp_value = m.temperature.value
                
                # Pattern 4: Check fragments dictionary
                elif hasattr(m, 'fragments'):
                    for fragment_name, fragment_value in m.fragments.items():
                        if 'temp' in fragment_name.lower():
                            if hasattr(fragment_value, 'value'):
                                temp_value = fragment_value.value
                                break
                
                if temp_value is not None:
                    temp_data.append({
                        "time": m.time,
                        "value": float(temp_value)
                    })
            
            logger.info(f"Fetched {len(temp_data)} temperature readings")
            
            if len(temp_data) > 0:
                logger.info(f"Temperature range: {min(t['value'] for t in temp_data):.2f}°C to {max(t['value'] for t in temp_data):.2f}°C")
            
            return temp_data
        
        except Exception as e:
            logger.error(f"Failed to fetch temperature data: {e}")
            raise
    
    def push_prediction(
        self, 
        risk_class: int, 
        probabilities: np.ndarray, 
        features: Dict[str, float]
    ) -> bool:
        """Push prediction results to Cumulocity"""
        try:
            risk_labels = ["LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"]
            risk_state = risk_labels[risk_class]
            risk_score = float(probabilities[risk_class] * 100)
            
            current_time = datetime.now(timezone.utc)
            
            # 1. Create Measurement with all prediction data
            prediction = Measurement(
                source=Config.DEVICE_ID,
                time=current_time,
                type="ML_FailurePrediction",
                FailureRisk={
                    "riskScore": {"value": risk_score, "unit": "%"},
                    "riskClass": {"value": risk_class},
                    "probLow": {"value": float(probabilities[0] * 100), "unit": "%"},
                    "probMedium": {"value": float(probabilities[1] * 100), "unit": "%"},
                    "probHigh": {"value": float(probabilities[2] * 100), "unit": "%"},
                    "avgTemp": {"value": round(features['avg_temp'], 2), "unit": "°C"},
                    "maxTemp": {"value": round(features['max_temp'], 2), "unit": "°C"},
                    "linearTrend": {"value": round(features['linear_trend'], 4), "unit": "°C/hr"},
                    "stdDev": {"value": round(features['std_dev'], 2), "unit": "°C"},
                    "rateOfChange": {"value": round(features['rate_of_change'], 3), "unit": "°C"},
                    "acceleration": {"value": round(features['acceleration'], 4), "unit": "°C²"}
                }
            )
            self.c8y.measurements.create(prediction)
            logger.info(f"✓ Prediction measurement pushed: {risk_state} ({risk_score:.1f}%)")
            
            # 2. Create Event
            event = Event(
                source=Config.DEVICE_ID,
                type="ML_FAILURE_RISK_STATE",
                text=f"ML-based failure risk: {risk_state} (confidence={risk_score:.1f}%, "
                     f"Low={probabilities[0]*100:.1f}%, Med={probabilities[1]*100:.1f}%, "
                     f"High={probabilities[2]*100:.1f}%)",
                time=current_time
            )
            self.c8y.events.create(event)
            logger.info("✓ Failure risk event pushed")
            
            # 3. Create Alarm (FIXED: Only for MEDIUM and HIGH risk)
            if risk_class >= 1:  # MEDIUM (1) or HIGH (2) risk only
                severity_map = {
                    1: ("MAJOR", "Medium probability of anode failure within next week"),
                    2: ("CRITICAL", "High probability of anode failure within next 24-48 hours")
                }
                
                severity, text = severity_map[risk_class]
                
                alarm = Alarm(
                    type="ML_PREDICTED_FAILURE",
                    severity=severity,
                    text=f"{text} (ML confidence: {risk_score:.1f}%)",
                    source=Config.DEVICE_ID,
                    time=current_time,
                    status="ACTIVE"
                )
                self.c8y.alarms.create(alarm)
                logger.info(f"✓ Predictive alarm raised: {severity}")
            else:
                logger.info("✓ No alarm created for LOW_RISK prediction")
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to push prediction to Cumulocity: {e}")
            return False

def main():
    """Main execution flow"""
    try:
        logger.info("=" * 70)
        logger.info("ML-BASED FAILURE PREDICTION SYSTEM STARTED")
        logger.info("=" * 70)
        
        # Initialize components
        c8y_client = CumulocityIntegration()
        ml_model = FailurePredictionModel()
        
        # Connect to Cumulocity
        if not c8y_client.connect():
            logger.error("❌ Cannot proceed without Cumulocity connection")
            return
        
        # Run diagnostic if enabled
        if Config.DIAGNOSTIC_MODE:
            c8y_client.diagnose_measurements(Config.START_DATE, Config.END_DATE)
        
        # Load or train model
        if not ml_model.load_model():
            logger.info("No existing model found. Training new model...")
            X, y = ml_model.create_synthetic_training_data()
            ml_model.train(X, y)
            ml_model.save_model()
        
        # Fetch temperature data using configured date range
        temp_data = c8y_client.fetch_temperature_data(Config.START_DATE, Config.END_DATE)
        
        if len(temp_data) < Config.MIN_DATA_POINTS:
            logger.warning(f"❌ Insufficient data: {len(temp_data)} points (need {Config.MIN_DATA_POINTS})")
            logger.info("💡 Try enabling DIAGNOSTIC_MODE = True to inspect available measurements")
            return
        
        logger.info(f"✓ Successfully fetched {len(temp_data)} data points")
        
        # Extract features
        logger.info("\n" + "=" * 70)
        logger.info("FEATURE ENGINEERING")
        logger.info("=" * 70)
        features = FeatureEngineering.extract_features(temp_data)
        
        logger.info("Extracted features:")
        for name, value in features.items():
            logger.info(f"  {name:20s}: {value:8.4f}")
        
        # Make prediction
        logger.info("\n" + "=" * 70)
        logger.info("ML PREDICTION")
        logger.info("=" * 70)
        risk_class, probabilities = ml_model.predict(features)
        
        risk_labels = ["LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"]
        logger.info(f"Prediction Result: {risk_labels[risk_class]}")
        logger.info(f"Confidence Scores:")
        logger.info(f"  Low Risk    : {probabilities[0]*100:6.2f}%")
        logger.info(f"  Medium Risk : {probabilities[1]*100:6.2f}%")
        logger.info(f"  High Risk   : {probabilities[2]*100:6.2f}%")
        
        # Push to Cumulocity
        logger.info("\n" + "=" * 70)
        logger.info("PUSHING TO CUMULOCITY")
        logger.info("=" * 70)
        
        if c8y_client.push_prediction(risk_class, probabilities, features):
            logger.info("\n" + "=" * 70)
            logger.info("✓ FAILURE PREDICTION COMPLETED SUCCESSFULLY")
            logger.info("=" * 70)
        else:
            logger.error("\n❌ Failed to push prediction to Cumulocity")
        
    except Exception as e:
        logger.error(f"❌ Fatal error in main execution: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    main()