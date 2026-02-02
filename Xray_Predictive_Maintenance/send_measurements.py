'''
Cumulocity Measurement Sender with Trends
- Send measurements for a specific time period
- Control trend patterns (increasing, decreasing, fluctuating, stable)
- Replicate Postman JSON structure
- Configurable intervals and value ranges
'''

from datetime import datetime, timezone, timedelta
from c8y_api import CumulocityApi
from c8y_api.model import Measurement
import time
import random
import math
import logging
from typing import Literal, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
class Config:
    BASE_URL = "https://accentureiot.eu-latest.cumulocity.com"
    TENANT_ID = "t1260268785"
    USERNAME = "anup.devlikar@accenture.com"
    PASSWORD = "Ascpdd@123"
    
    # Device configuration
    DEVICE_ID = "631357002"  # Your device from Postman
    
    # Measurement configuration (matching your Postman structure)
    MEASUREMENT_TYPE = "CoolantMeasurement"
    FRAGMENT_NAME = "Coolant_level"
    SERIES_NAME = "Coolant_level"
    UNIT = "L"
    
    # Value range (from your Postman script)
    MIN_VALUE = 20.0
    MAX_VALUE = 45.0

class TrendGenerator:
    """Generate sensor values following specific trends"""
    
    @staticmethod
    def increasing(iteration, base_value, min_val, max_val, noise_level=2.0):
        """
        Gradually increasing trend
        Args:
            iteration: Current iteration number
            base_value: Starting value
            min_val: Minimum allowed value
            max_val: Maximum allowed value
            noise_level: Random noise amplitude
        """
        # Linear increase with noise
        increase_rate = (max_val - base_value) / 100  # Gradual increase
        value = base_value + (iteration * increase_rate)
        noise = random.uniform(-noise_level, noise_level)
        value = value + noise
        return max(min_val, min(max_val, value))
    
    @staticmethod
    def decreasing(iteration, base_value, min_val, max_val, noise_level=2.0):
        """Gradually decreasing trend"""
        decrease_rate = (base_value - min_val) / 100
        value = base_value - (iteration * decrease_rate)
        noise = random.uniform(-noise_level, noise_level)
        value = value + noise
        return max(min_val, min(max_val, value))
    
    @staticmethod
    def stable(iteration, base_value, min_val, max_val, noise_level=1.0):
        """Stable with minor fluctuations"""
        noise = random.uniform(-noise_level, noise_level)
        value = base_value + noise
        return max(min_val, min(max_val, value))
    
    @staticmethod
    def fluctuating(iteration, base_value, min_val, max_val, cycle_length=20):
        """Sinusoidal fluctuation (like daily cycles)"""
        amplitude = (max_val - min_val) / 3
        value = base_value + amplitude * math.sin(iteration * 2 * math.pi / cycle_length)
        noise = random.uniform(-1, 1)
        value = value + noise
        return max(min_val, min(max_val, value))
    
    @staticmethod
    def random_walk(iteration, previous_value, min_val, max_val, step_size=2.0):
        """Random walk pattern"""
        step = random.uniform(-step_size, step_size)
        value = previous_value + step
        return max(min_val, min(max_val, value))
    
    @staticmethod
    def spike_pattern(iteration, base_value, min_val, max_val, spike_probability=0.1):
        """Occasional spikes in the data"""
        if random.random() < spike_probability:
            # Create a spike
            value = random.uniform(base_value + 5, max_val)
        else:
            # Normal fluctuation
            noise = random.uniform(-1, 1)
            value = base_value + noise
        return max(min_val, min(max_val, value))
    
    @staticmethod
    def step_pattern(iteration, base_value, min_val, max_val, step_interval=15, step_size=5):
        """Step increases at regular intervals"""
        num_steps = iteration // step_interval
        value = base_value + (num_steps * step_size)
        noise = random.uniform(-0.5, 0.5)
        value = value + noise
        return max(min_val, min(max_val, value))

class MeasurementSender:
    """Send measurements to Cumulocity with trend patterns"""
    
    def __init__(self):
        self.c8y = None
        self.connect()
    
    def connect(self):
        """Connect to Cumulocity"""
        try:
            self.c8y = CumulocityApi(
                base_url=Config.BASE_URL,
                tenant_id=Config.TENANT_ID,
                username=Config.USERNAME,
                password=Config.PASSWORD
            )
            logger.info("✓ Connected to Cumulocity successfully")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect: {e}")
            return False
    
    def send_coolant_measurement(
        self,
        device_id: str,
        coolant_level: float,
        timestamp: datetime
    ):
        """
        Send coolant measurement (matching your Postman JSON structure)
        
        Postman JSON equivalent:
        {
          "time": "{{current_time}}",
          "source": {"id": "631357002"},
          "type": "CoolantMeasurement",
          "Coolant_level": {
            "Coolant_level": {
              "value": {{current_flow}},
              "unit": "L"
            }
          }
        }
        """
        try:
            measurement = Measurement(
                source=device_id,
                time=timestamp,
                type=Config.MEASUREMENT_TYPE,
                Coolant_level={
                    "Coolant_level": {
                        "value": round(coolant_level, 1),
                        "unit": Config.UNIT
                    }
                }
            )
            
            result = self.c8y.measurements.create(measurement)
            logger.info(f"✓ Sent: {timestamp.strftime('%Y-%m-%d %H:%M:%S')} | "
                       f"Coolant Level: {coolant_level:.1f} {Config.UNIT}")
            return result
        
        except Exception as e:
            logger.error(f"❌ Failed to send measurement: {e}")
            return None
    
    def send_measurements_with_trend(
        self,
        device_id: str,
        start_date: datetime,
        end_date: datetime,
        interval_hours: int = 2,
        trend_type: Literal["increasing", "decreasing", "stable", "fluctuating", 
                           "random_walk", "spike", "step"] = "random",
        base_value: Optional[float] = None,
        delay_seconds: float = 0.5
    ):
        """
        Send measurements for a time period with a specific trend
        
        Args:
            device_id: Target device ID
            start_date: Start datetime
            end_date: End datetime
            interval_hours: Hours between measurements (default: 2, matching Postman)
            trend_type: Type of trend pattern
            base_value: Starting value (if None, uses random in range)
            delay_seconds: Delay between API calls
        """
        
        logger.info("\n" + "="*70)
        logger.info("STARTING MEASUREMENT TRANSMISSION WITH TREND")
        logger.info("="*70)
        logger.info(f"Device ID: {device_id}")
        logger.info(f"Start Date: {start_date.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"End Date: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Interval: {interval_hours} hours")
        logger.info(f"Trend Type: {trend_type}")
        logger.info(f"Value Range: {Config.MIN_VALUE} - {Config.MAX_VALUE} {Config.UNIT}")
        logger.info("="*70 + "\n")
        
        # Initialize
        current_time = start_date
        iteration = 0
        success_count = 0
        fail_count = 0
        
        # Set base value
        if base_value is None:
            base_value = (Config.MIN_VALUE + Config.MAX_VALUE) / 2
        
        previous_value = base_value
        
        # Calculate total iterations
        total_duration = end_date - start_date
        total_iterations = int(total_duration.total_seconds() / (interval_hours * 3600)) + 1
        
        while current_time <= end_date:
            # Generate value based on trend type
            if trend_type == "increasing":
                value = TrendGenerator.increasing(
                    iteration, base_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            elif trend_type == "decreasing":
                value = TrendGenerator.decreasing(
                    iteration, base_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            elif trend_type == "stable":
                value = TrendGenerator.stable(
                    iteration, base_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            elif trend_type == "fluctuating":
                value = TrendGenerator.fluctuating(
                    iteration, base_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            elif trend_type == "random_walk":
                value = TrendGenerator.random_walk(
                    iteration, previous_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            elif trend_type == "spike":
                value = TrendGenerator.spike_pattern(
                    iteration, base_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            elif trend_type == "step":
                value = TrendGenerator.step_pattern(
                    iteration, base_value, Config.MIN_VALUE, Config.MAX_VALUE
                )
            
            else:  # "random" - matching Postman behavior
                value = random.uniform(Config.MIN_VALUE, Config.MAX_VALUE)
            
            # Send measurement
            result = self.send_coolant_measurement(device_id, value, current_time)
            
            if result:
                success_count += 1
            else:
                fail_count += 1
            
            # Update for next iteration
            previous_value = value
            iteration += 1
            current_time += timedelta(hours=interval_hours)
            
            # Progress indicator
            if iteration % 10 == 0:
                progress = (iteration / total_iterations) * 100
                logger.info(f"\n--- Progress: {progress:.1f}% ({iteration}/{total_iterations}) ---\n")
            
            # Delay to avoid rate limiting
            time.sleep(delay_seconds)
        
        # Summary
        logger.info("\n" + "="*70)
        logger.info("TRANSMISSION COMPLETE")
        logger.info("="*70)
        logger.info(f"Total Measurements: {iteration}")
        logger.info(f"✓ Successful: {success_count}")
        logger.info(f"✗ Failed: {fail_count}")
        logger.info(f"Success Rate: {(success_count/iteration)*100:.1f}%")
        logger.info("="*70 + "\n")

def main():
    """Main execution with examples"""
    
    sender = MeasurementSender()
    
    # Example 1: Send measurements matching your Postman setup
    # Random values between 20-45L, every 2 hours
    print("\n" + "="*70)
    print("EXAMPLE 1: Random Pattern (Matching Postman)")
    print("="*70)
    
    start_date = datetime(2026, 1, 26, 0, 0, 0, tzinfo=timezone.utc)
    end_date = datetime(2026, 1, 28, 20, 0, 0, tzinfo=timezone.utc)
    
    sender.send_measurements_with_trend(
        device_id=Config.DEVICE_ID,
        start_date=start_date,
        end_date=end_date,
        interval_hours=2,
        trend_type="random",  # Random like Postman
        delay_seconds=0.5
    )
    
    # Example 2: Increasing trend (coolant being filled)
    # Uncomment to use:
    """
    print("\n" + "="*70)
    print("EXAMPLE 2: Increasing Trend (Tank Filling)")
    print("="*70)
    
    start_date = datetime(2026, 1, 22, 0, 0, 0, tzinfo=timezone.utc)
    end_date = datetime(2026, 1, 24, 0, 0, 0, tzinfo=timezone.utc)
    
    sender.send_measurements_with_trend(
        device_id=Config.DEVICE_ID,
        start_date=start_date,
        end_date=end_date,
        interval_hours=2,
        trend_type="increasing",
        base_value=20.0,  # Start at minimum
        delay_seconds=0.5
    )
    """
    
    # Example 3: Decreasing trend (coolant leaking)
    """
    print("\n" + "="*70)
    print("EXAMPLE 3: Decreasing Trend (Coolant Leak)")
    print("="*70)
    
    start_date = datetime(2026, 1, 25, 0, 0, 0, tzinfo=timezone.utc)
    end_date = datetime(2026, 1, 27, 0, 0, 0, tzinfo=timezone.utc)
    
    sender.send_measurements_with_trend(
        device_id=Config.DEVICE_ID,
        start_date=start_date,
        end_date=end_date,
        interval_hours=2,
        trend_type="decreasing",
        base_value=45.0,  # Start at maximum
        delay_seconds=0.5
    )
    """
    
    # Example 4: Fluctuating pattern (normal operation cycles)
    """
    print("\n" + "="*70)
    print("EXAMPLE 4: Fluctuating Pattern (Normal Cycles)")
    print("="*70)
    
    sender.send_measurements_with_trend(
        device_id=Config.DEVICE_ID,
        start_date=datetime(2026, 1, 28, 0, 0, 0, tzinfo=timezone.utc),
        end_date=datetime(2026, 1, 30, 0, 0, 0, tzinfo=timezone.utc),
        interval_hours=1,  # More frequent measurements
        trend_type="fluctuating",
        base_value=32.5,
        delay_seconds=0.3
    )
    """

if __name__ == "__main__":
    main()