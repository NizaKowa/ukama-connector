import paho.mqtt.client as mqtt
import ssl
import os
import time
import json
import logging

# --- Configuration ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

CERT_DIR = "certs"
BROKER_ADDRESS = "localhost"  # Running on the host machine
BROKER_PORT = 8883
TOPIC = "ukama/factory_a/state"
CLIENT_ID = "test-subscriber"

# Certificate Paths
CA_CERT = os.path.join(CERT_DIR, "ca.crt")
CLIENT_CERT = os.path.join(CERT_DIR, "client.crt")
CLIENT_KEY = os.path.join(CERT_DIR, "client.key")

message_received = False

# --- MQTT Callbacks ---

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logging.info(f"✅ Test subscriber connected to MQTT Broker at {BROKER_ADDRESS}:{BROKER_PORT}")
        client.subscribe(TOPIC, qos=1)
    else:
        logging.error(f"❌ Test subscriber failed to connect with code: {rc}")

def on_message(client, userdata, msg):
    """Callback to process a received message."""
    global message_received
    logging.info(f"⬇️ Received message on topic '{msg.topic}'")
    try:
        data = json.loads(msg.payload.decode())
        # Basic validation
        if "power_kW" in data and "temp_C" in data and "timestamp" in data:
            logging.info(f"✅ Message payload is valid: {data}")
            message_received = True
        else:
            logging.error(f"❌ Invalid message payload: {data}")
    except json.JSONDecodeError:
        logging.error("❌ Failed to decode JSON payload.")
    finally:
        client.disconnect() # Disconnect after receiving one message

def run_test():
    """Runs the test subscriber."""
    client = mqtt.Client(client_id=CLIENT_ID)

    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.tls_set(
            ca_certs=CA_CERT,
            certfile=CLIENT_CERT,
            keyfile=CLIENT_KEY,
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLSv1_2
        )
    except FileNotFoundError as e:
        logging.error(f"❌ Certificate file not found: {e.filename}")
        return

    try:
        client.connect(BROKER_ADDRESS, BROKER_PORT)
    except Exception as e:
        logging.error(f"❌ Could not connect to broker: {e}")
        return

    client.loop_start()

    # Wait for a message for up to 20 seconds
    timeout = 20
    start_time = time.time()
    while not message_received and (time.time() - start_time) < timeout:
        time.sleep(1)

    client.loop_stop()

    if message_received:
        logging.info("✅ Test successful: Received a valid message.")
    else:
        logging.error("❌ Test failed: Did not receive a message in time.")

if __name__ == "__main__":
    run_test()
