from flask import Flask, request, jsonify, abort
import threading
import time
import uuid
import hashlib
import hmac
from datetime import datetime

app = Flask(__name__)

# ============================================
# CONFIGURATION
# ============================================
WEBHOOK_SECRET = "solstice_badge_printer_secret_2026"

# ============================================
# ATTENDEE DATA (3 test attendees)
# ============================================
attendees = {
    "ATT001": {
        "name": "James",
        "checked_in": False,
        "status": "not_checked",  # not_checked | pending | checked_in | failed
        "job_id": None
    },
    "ATT002": {
        "name": "Thabo",
        "checked_in": False,
        "status": "not_checked",
        "job_id": None
    },
    "ATT003": {
        "name": "Aisha",
        "checked_in": False,
        "status": "not_checked",
        "job_id": None
    },
}

# ============================================
# MESSAGE QUEUE (Simulates vendor queue)
# ============================================
print_queue = []
processed_webhook_ids = set()  # Idempotency - track processed webhooks

# ============================================
# WEBHOOK SECURITY FUNCTIONS
# ============================================

def generate_signature(payload):
    """Generate HMAC signature for webhook security"""
    payload_bytes = str(payload).encode('utf-8')
    return hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()

def verify_signature(payload_bytes, signature_header):
    """Verify webhook signature"""
    if not signature_header:
        return False
    expected = hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)

# ============================================
# VENDOR SIMULATOR (Background thread)
# ============================================

def vendor_simulator():
    """
    Simulates the vendor's message queue consumer.
    - Takes jobs from print_queue
    - Waits 3 seconds (simulates printing)
    - Sends webhook callback to our /webhook/printer-callback
    """
    while True:
        if print_queue:
            job = print_queue.pop(0)  # FIFO
            time.sleep(3)  # Simulate print time

            # Send callback to our own webhook endpoint
            with app.test_client() as client:
                response = client.post(
                    '/webhook/printer-callback',
                    json=job,
                    headers={'X-Webhook-Signature': generate_signature(job)}
                )
                print(f"[Vendor] Callback sent for {job['attendee_id']}, response: {response.status_code}")
        time.sleep(1)

# Start background vendor simulator
threading.Thread(target=vendor_simulator, daemon=True).start()

# ============================================
# API ROUTES
# ============================================

@app.route('/')
def home():
    """Serve the frontend HTML page"""
    return app.send_static_file('index.html')

@app.route('/api/attendees', methods=['GET'])
def get_attendees():
    """Get all attendees data"""
    return jsonify(attendees)

@app.route('/scan', methods=['POST'])
def scan_attendee():
    """
    Staff scans QR code.
    - Checks if already checked in or pending (duplicate protection)
    - Generates job_id
    - Adds to print_queue
    - Returns 'pending' status
    """
    data = request.json
    attendee_id = data.get('attendee_id')

    if attendee_id not in attendees:
        return jsonify({"error": "Invalid attendee ID"}), 404

    attendee = attendees[attendee_id]

    # Duplicate protection - already checked in
    if attendee["status"] == "checked_in":
        return jsonify({
            "status": "checked_in",
            "message": f"{attendee['name']} is already checked in - no second badge!"
        }), 400

    # Duplicate protection - already pending
    if attendee["status"] == "pending":
        return jsonify({
            "status": "pending",
            "message": f"{attendee['name']} is already pending - please wait for printer"
        }), 400

    # Create print job
    job_id = str(uuid.uuid4())
    attendee["status"] = "pending"
    attendee["job_id"] = job_id

    # Add to queue (simulates publishing to vendor's message queue)
    print_queue.append({
        "job_id": job_id,
        "attendee_id": attendee_id,
        "attendee_name": attendee["name"],
        "status": "success"
    })

    print(f"[Scan] {attendee['name']} ({attendee_id}) queued, job_id: {job_id}")

    return jsonify({
        "status": "pending",
        "message": f"{attendee['name']} is queued - waiting for printer confirmation",
        "job_id": job_id
    })

@app.route('/webhook/printer-callback', methods=['POST'])
def printer_callback():
    """
    Vendor's webhook callback - called when print job completes.
    - Verifies signature
    - Checks idempotency (processed_webhook_ids)
    - Updates attendee status to checked_in (or failed)
    """
    # Step 1: Verify signature
    signature = request.headers.get('X-Webhook-Signature')
    if not verify_signature(request.data, signature):
        abort(401, description="Invalid webhook signature")

    # Step 2: Parse payload
    data = request.json
    job_id = data.get('job_id')
    attendee_id = data.get('attendee_id')
    job_status = data.get('status', 'success')

    if not job_id or not attendee_id:
        abort(400, description="Missing job_id or attendee_id")

    # Step 3: Idempotency - prevent duplicate processing
    if job_id in processed_webhook_ids:
        return jsonify({
            "status": "already_processed",
            "job_id": job_id,
            "message": "This callback was already processed"
        }), 200

    # Step 4: Update attendee
    attendee = attendees.get(attendee_id)
    if not attendee:
        return jsonify({"error": "Attendee not found"}), 404

    # Verify job_id matches (handle out-of-order callbacks)
    if attendee.get("job_id") != job_id:
        processed_webhook_ids.add(job_id)
        return jsonify({
            "status": "mismatch",
            "message": f"Job ID {job_id} does not match current job for {attendee_id}"
        }), 200

    # Update status based on job_status
    if job_status == 'success':
        attendee["checked_in"] = True
        attendee["status"] = "checked_in"
        message = f"{attendee['name']} checked in - badge printed successfully"
    else:
        attendee["status"] = "failed"
        message = f"{attendee['name']} check-in failed - printer error"

    # Mark webhook as processed
    processed_webhook_ids.add(job_id)

    print(f"[Webhook] {attendee['name']} ({attendee_id}) status: {attendee['status']}")

    return jsonify({
        "status": "success",
        "job_id": job_id,
        "attendee_id": attendee_id,
        "attendee_status": attendee["status"],
        "message": message
    }), 200

@app.route('/status/<attendee_id>', methods=['GET'])
def get_status(attendee_id):
    """Frontend polls this to check current status"""
    if attendee_id not in attendees:
        return jsonify({"error": "Attendee not found"}), 404
    return jsonify(attendees[attendee_id])

@app.route('/api/queue-status', methods=['GET'])
def queue_status():
    """Admin endpoint to see queue and processed webhooks"""
    return jsonify({
        "queue_length": len(print_queue),
        "queue": print_queue,
        "processed_webhooks": len(processed_webhook_ids),
        "attendees": attendees
    })

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({
        "status": "healthy",
        "mode": "async_webhook",
        "attendees": len(attendees)
    })

# ============================================
# MAIN
# ============================================
if __name__ == "__main__":
    print("=" * 50)
    print("Solstice Events Kiosk - Day 4 Pivot")
    print("Mode: Async Queue + Webhook Callback")
    print("=" * 50)
    print("Attendees:")
    for id, data in attendees.items():
        print(f"  {id}: {data['name']} ({data['status']})")
    print("=" * 50)
    print("Starting server on http://localhost:5000")
    print("Serving frontend from static/index.html")
    app.run(debug=True, port=5000, use_reloader=False)