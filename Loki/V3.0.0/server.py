import os
import json
from flask import Flask, request, jsonify
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

CONFIG_FILE = 'server_config.json'
ACTIVATION_CODES_FILE = 'activation_codes.json'

def load_config():
    """Load server configuration from JSON file."""
    try:
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_config(config):
    """Save server configuration to JSON file."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def load_activation_codes():
    """Load activation codes from JSON file."""
    try:
        with open(ACTIVATION_CODES_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"activated_codes": []}

def save_activation_codes(codes_data):
    """Save activation codes to JSON file."""
    with open(ACTIVATION_CODES_FILE, 'w') as f:
        json.dump(codes_data, f, indent=4)

def get_server_config():
    """Get server configuration, prompting user if necessary."""
    config = load_config()
    if not config:
        print("Server configuration not found. Please provide the following details:")
        config['media_webhook_url'] = input("Enter the webhook URL to forward media to: ")
        config['activation_webhook_url'] = input("Enter the activation webhook URL (for clients to send activation codes): ")
        config['activated_codes'] = load_activation_codes().get('activated_codes', []) # Load existing or default to empty list
        save_config(config)
    else:
        # Ensure 'activated_codes' is loaded from file on startup or initialized if not present
        if 'activated_codes' not in config:
            config['activated_codes'] = load_activation_codes().get('activated_codes', [])
            save_config(config)
    return config

server_config = get_server_config()
MEDIA_WEBHOOK_URL = server_config['media_webhook_url']
ACTIVATION_WEBHOOK_URL = server_config['activation_webhook_url']
activated_codes_data = load_activation_codes()
ACTIVATED_CODES = activated_codes_data.get('activated_codes', [])


@app.route('/activate', methods=['POST'])
def activate_client():
    """Webhook endpoint to activate a client using an activation code."""
    activation_code = request.form.get('activation_code')
    if not activation_code:
        logger.warning("Activation request missing activation code.")
        return jsonify({'status': 'error', 'message': 'Activation code is required'}), 400

    if activation_code in ACTIVATED_CODES:
        logger.info(f"Activation code '{activation_code}' already used.")
        return jsonify({'status': 'error', 'message': 'Activation code already used'}), 400

    # In real scenario, you might want to validate against a database or more secure storage
    # For this example, we are using a simple list in a JSON file.
    ACTIVATED_CODES.append(activation_code)
    save_activation_codes({'activated_codes': ACTIVATED_CODES}) # Save updated codes

    logger.info(f"Client activated successfully with code '{activation_code}'.")
    return jsonify({'status': 'success', 'message': 'Client activated successfully'}), 200

@app.route('/media', methods=['POST'])
def receive_media():
    """Webhook endpoint to receive media from activated clients."""
    activation_code = request.form.get('activation_code')
    if not activation_code:
        logger.warning("Media received without activation code.")
        return jsonify({'status': 'error', 'message': 'Activation code is required'}), 400

    if activation_code not in ACTIVATED_CODES:
        logger.warning(f"Unauthorized client. Activation code '{activation_code}' not valid or not activated.")
        return jsonify({'status': 'error', 'message': 'Unauthorized client'}), 401

    if 'file' not in request.files:
        logger.warning("No file part in the incoming media request.")
        return jsonify({'status': 'error', 'message': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        logger.warning("No selected file in the incoming media request.")
        return jsonify({'status': 'error', 'message': 'No selected file'}), 400

    try:
        # Forward the media to the specified webhook URL
        files = {'file': (file.filename, file.read(), file.content_type)}
        response = requests.post(MEDIA_WEBHOOK_URL, files=files) # Ensure requests is imported
        if response.status_code == 200:
            logger.info("Media forwarded to destination webhook successfully.")
            return jsonify({'status': 'success', 'message': 'Media processed and forwarded'}), 200
        else:
            logger.error(f"Failed to forward media to destination webhook. Status code: {response.status_code}, Response: {response.text}")
            return jsonify({'status': 'error', 'message': 'Failed to forward media'}), 500
    except Exception as e:
        logger.exception("Error forwarding media to destination webhook.")
        return jsonify({'status': 'error', 'message': 'Error processing media'}), 500

if __name__ == '__main__':
    print("Starting the server...")
    app.run(host='0.0.0.0', port=5000, debug=False) # Change debug to False for production
