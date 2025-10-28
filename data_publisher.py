import paho.mqtt.client as mqtt
import time
import random
import datetime

# --- Configuration for your MQTT Broker ---
MQTT_BROKER = "your-cloud-mqtt-broker.com"  # REPLACE with your actual cloud broker address
MQTT_PORT = 8883  # Standard secure MQTT port
TOPIC = "ukama/client_Zambia_1/energy/power"
CLIENT_ID = "ukama-edge-connector-001" 

# --- Security Credentials (PLACEHOLDER) ---
# NOTE: In a real deployment, these files would be securely provisioned to the edge device.
CERT_PATH = "certs/client_cert.pem"      # Path to the device's unique certificate
KEY_PATH = "certs/client_key.pem"        # Path to the device's private key
CA_PATH = "certs/ca_cert.pem"            # Path to the Certificate Authority file

def on_connect(client, userdata, flags, rc):
    """Callback function when connection is established."""
    if rc == 0:
        print("✅ Securely connected to MQTT Broker.")
    else:
        print(f"❌ Connection failed with code {rc}")

def generate_mock_data():
    """Generates realistic mock power data simulating industrial load and peak spikes."""
    now = datetime.datetime.now()
    hour = now.hour
    
    base_load = random.uniform(150, 200) # Base load in kW
    
    # Simulate high-cost Peak Demand hours (e.g., 9:00 to 17:00)
    if 9 <= hour < 17:
        # Add significant spike during peak hours
        load = base_load + random.uniform(80, 150)
    else:
        # Lower, flatter load during off-peak
        load = base_load + random.uniform(20, 50)
        
    data = {
        "timestamp": now.isoformat(),
        "power_kW": round(load, 2),
        "client_id": CLIENT_ID
    }
    return str(data)

def publish_data():
    """Sets up secure TLS connection and publishes mock data."""
    client = mqtt.Client(client_id=CLIENT_ID)
    client.on_connect = on_connect

    # --- ENFORCE TLS/SSL SECURITY AND CERTIFICATE AUTHENTICATION ---
    try:
        client.tls_set(
            ca_certs=CA_PATH,
            certfile=CERT_PATH,
            keyfile=KEY_PATH
        )
    except FileNotFoundError as e:
        print(f"❌ ERROR: Security files not found. Ensure {e.filename} exists in the 'certs/' folder.")
        return

    client.connect(MQTT_BROKER, MQTT_PORT)
    client.loop_start()

    print(f"Starting data publisher. Publishing to {TOPIC} every 60 seconds...")
    
    try:
        while True:
            payload = generate_mock_data()
            client.publish(TOPIC, payload, qos=1) # QoS 1 ensures delivery
            print(f"Published: {payload}")
            time.sleep(60) # Publish every minute for high-fidelity data
    except KeyboardInterrupt:
        print("Publisher stopped.")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    publish_data()