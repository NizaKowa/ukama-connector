import paho.mqtt.client as mqtt
import time
import ssl
import os

# --- Configuration ---
# IMPORTANT: Adjust these paths to match your directory structure
CERT_DIR = "C:\Users\Charity Kowa\Desktop\Ukama-connector\certs"  
BROKER_ADDRESS = "localhost" 
BROKER_PORT = 8883 # Secure TLS port
TOPIC = "ukama/factory_a/state"

# --- Certificate Paths ---
# The CA file is used to verify the server's certificate
CA_CERT = os.path.join(CERT_DIR, "ca.crt")
# The client's certificate and key are used to identify the Connector to the server
CLIENT_CERT = os.path.join(CERT_DIR, "client.crt")
CLIENT_KEY = os.path.join(CERT_DIR, "client.key")


# --- MQTT Callbacks ---

def on_connect(client, userdata, flags, rc):
    """Callback function when the client connects to the broker."""
    if rc == 0:
        print(f"✅ Success! Connected with mTLS to MQTT Broker at {BROKER_ADDRESS}:{BROKER_PORT}")
        # Subscribe to a command topic for future action testing
        client.subscribe("ukama/factory_a/command", qos=1) 
    else:
        print(f"❌ Connection Failed with error code: {rc}")
        # Common failure reasons:
        # rc=5: Connection refused – not authorized (wrong certs/config)
        # Check Mosquitto logs for specific TLS error details!

def on_publish(client, userdata, mid):
    print(f"➡️ Data published (MID: {mid})")

# --- Main Connector Logic ---

def run_connector():
    client = mqtt.Client(client_id="ukama-connector-plant-a") # Use the CN you set in client.csr!

    try:
        # 1. Set TLS/SSL parameters for mTLS
        client.tls_set(
            ca_certs=CA_CERT,              # The CA to verify the broker's identity
            certfile=CLIENT_CERT,          # The Connector's public certificate
            keyfile=CLIENT_KEY,            # The Connector's private key
            cert_reqs=ssl.CERT_REQUIRED,   # REQUIRE a server certificate
            tls_version=ssl.PROTOCOL_TLSv1_2, # Use a secure TLS version
            ciphers=None
        )
        
        # 2. Set the secure port and attempt connection
        client.on_connect = on_connect
        client.on_publish = on_publish
        
        print(f"Attempting mTLS connection to {BROKER_ADDRESS}:{BROKER_PORT}...")
        client.connect(BROKER_ADDRESS, BROKER_PORT)
        
        client.loop_start() # Start a background thread to handle network traffic

        # 3. Data Simulation Loop (Publishing the STATE)
        i = 0
        while True:
            # Simulated real-time machine data (the STATE for the DRL Agent)
            power_kW = 150.0 + (5 * (i % 10))
            temp_C = 45.0 + (0.5 * (i % 5))

            payload = f'{{"power_kW": {power_kW:.2f}, "temp_C": {temp_C:.2f}, "timestamp": {time.time()}}}'
            
            # --- CRITICAL: Publishing with QoS 1 (Part of Task 2.1) ---
            info = client.publish(TOPIC, payload, qos=1) 
            info.wait_for_publish() # Wait until publish confirmation is received

            print(f"[{i}] Published: {payload}")
            i += 1
            time.sleep(5) # Publish every 5 seconds

    except FileNotFoundError as e:
        print(f"❌ ERROR: Certificate file not found. Check path: {e}")
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    run_connector()