import paho.mqtt.client as mqtt
import time
import ssl
import os
import logging

# --- Configuration ---
# Set up basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# MQTT and Certificate Configuration
CERT_DIR = "certs"  # Relative path for Docker-readiness
BROKER_ADDRESS = "mosquitto"
BROKER_PORT = 8883  # Secure TLS port
TOPIC = "ukama/factory_a/state"
CLIENT_ID = "ukama-connector-plant-a"

# Certificate Paths
CA_CERT = os.path.join(CERT_DIR, "ca.crt")
CLIENT_CERT = os.path.join(CERT_DIR, "client.crt")
CLIENT_KEY = os.path.join(CERT_DIR, "client.key")

# Reconnection settings
RECONNECT_DELAY_MIN = 1
RECONNECT_DELAY_MAX = 120
reconnect_delay = RECONNECT_DELAY_MIN

# --- MQTT Callbacks ---

def on_connect(client, userdata, flags, rc):
    """Callback for when the client connects to the broker."""
    global reconnect_delay
    if rc == 0:
        logging.info(f"✅ Successfully connected to MQTT Broker at {BROKER_ADDRESS}:{BROKER_PORT}")
        client.subscribe("ukama/factory_a/command", qos=1)
        reconnect_delay = RECONNECT_DELAY_MIN  # Reset delay on successful connection
    else:
        logging.error(f"❌ Connection failed with code: {rc}. Check broker logs and certificates.")

def on_disconnect(client, userdata, rc):
    """Callback for when the client disconnects."""
    logging.warning(f"🔌 Disconnected from MQTT Broker with reason code: {rc}. Attempting to reconnect...")
    global reconnect_delay
    time.sleep(reconnect_delay)
    reconnect_delay = min(reconnect_delay * 2, RECONNECT_DELAY_MAX)
    try:
        client.reconnect()
    except Exception as e:
        logging.error(f"Failed to reconnect: {e}")

def on_publish(client, userdata, mid):
    """Callback for when a message is published."""
    logging.info(f"➡️ Data published successfully (MID: {mid})")

def on_message(client, userdata, msg):
    """Callback for when a message is received."""
    logging.info(f"⬇️ Received message on topic '{msg.topic}': {msg.payload.decode()}")


# --- Main Connector Logic ---

def run_connector():
    """Initializes and runs the MQTT connector."""
    client = mqtt.Client(client_id=CLIENT_ID)

    # Assign callbacks
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_publish = on_publish
    client.on_message = on_message

    try:
        # Set up TLS for mutual authentication (mTLS)
        client.tls_set(
            ca_certs=CA_CERT,
            certfile=CLIENT_CERT,
            keyfile=CLIENT_KEY,
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLSv1_2
        )
        logging.info(f"🔐 TLS configured with CA: {CA_CERT}, Cert: {CLIENT_CERT}, Key: {CLIENT_KEY}")
    except FileNotFoundError as e:
        logging.error(f"❌ Certificate file not found. Please check the path: {e.filename}")
        return  # Exit if certs are missing

    # Connect to the broker
    try:
        logging.info(f"Attempting mTLS connection to {BROKER_ADDRESS}:{BROKER_PORT}...")
        client.connect(BROKER_ADDRESS, BROKER_PORT)
    except Exception as e:
        logging.error(f"❌ An error occurred while trying to connect: {e}")
        # The on_disconnect logic will handle reconnection attempts.
        
    # Start the network loop in a background thread. This is non-blocking.
    client.loop_start()

    # --- Data Simulation Loop ---
    i = 0
    while True:
        try:
            # Simulated machine data
            power_kW = 150.0 + (5 * (i % 10))
            temp_C = 45.0 + (0.5 * (i % 5))
            payload = f'{{"power_kW": {power_kW:.2f}, "temp_C": {temp_C:.2f}, "timestamp": {time.time()}}}'
            
            # Publish with QoS 1 for reliable delivery
            info = client.publish(TOPIC, payload, qos=1)
            info.wait_for_publish()  # Wait for confirmation
            logging.info(f"[{i}] Published: {payload}")

            i += 1
            time.sleep(5)  # Publish every 5 seconds
        except KeyboardInterrupt:
            logging.info("Connector shutting down...")
            break
        except Exception as e:
            logging.error(f"An unexpected error occurred in the publishing loop: {e}")
            time.sleep(5) # Wait before retrying

    # Cleanup
    client.loop_stop()
    client.disconnect()
    logging.info("Disconnected and shut down cleanly.")

if __name__ == "__main__":
    run_connector()