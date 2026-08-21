from flask import Flask, request, jsonify
import requests
import time
import threading
import json
from datetime import datetime

app = Flask(__name__)

# Initial stock cache - using general inventory items
stock_cache = {
    "laptops": 45,
    "monitors": 23,
    "keyboards": 67,
    "mice": 120,
    "headsets": 34,
    "last_updated": "never",
    "source": "initial"
}

# Blocked errors log for Learning Journal
error_log = []

def poll_warehouse_api():
    """Background thread that polls warehouse API every 5 minutes"""
    while True:
        try:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Polling warehouse API...")
            
            # Using free API with products - this is our "warehouse"
            response = requests.get("https://fakestoreapi.com/products?limit=5", timeout=10)
            
            if response.status_code == 200:
                products = response.json()
                
                # Map API data to our inventory
                stock_cache["laptops"] = products[0]['id'] * 3 if len(products) > 0 else 45
                stock_cache["monitors"] = products[1]['id'] * 2 if len(products) > 1 else 23
                stock_cache["keyboards"] = products[2]['id'] * 4 if len(products) > 2 else 67
                stock_cache["mice"] = products[3]['id'] * 5 if len(products) > 3 else 120
                stock_cache["headsets"] = products[4]['id'] * 2 if len(products) > 4 else 34
                stock_cache["last_updated"] = datetime.now().isoformat()
                stock_cache["source"] = "warehouse_poll"
                
                print(f"Cache updated: {stock_cache}")
            else:
                error_msg = f"API returned {response.status_code} at {datetime.now()}"
                error_log.append(error_msg)
                print(f"Error: {error_msg}")
                
        except requests.exceptions.Timeout:
            error_msg = f"Timeout at {datetime.now()}"
            error_log.append(error_msg)
            print(f"Error: {error_msg}")
            
        except requests.exceptions.ConnectionError:
            error_msg = f"Connection error at {datetime.now()}"
            error_log.append(error_msg)
            print(f"Error: {error_msg}")
            
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)} at {datetime.now()}"
            error_log.append(error_msg)
            print(f"Error: {error_msg}")
        
        # Wait 5 minutes before next poll
        time.sleep(300)

# Start background polling thread
poll_thread = threading.Thread(target=poll_warehouse_api, daemon=True)
poll_thread.start()
print("Polling thread started - will fetch stock every 5 minutes")

@app.route('/api/stock', methods=['GET'])
def get_stock():
    """Endpoint for frontend to query current stock"""
    return jsonify(stock_cache)

@app.route('/api/stock/<item>', methods=['GET'])
def get_stock_item(item):
    """Get specific item stock"""
    if item in stock_cache:
        return jsonify({item: stock_cache[item]})
    return jsonify({"error": "Item not found"}), 404

@app.route('/api/errors', methods=['GET'])
def get_errors():
    """View errors encountered (for Learning Journal)"""
    return jsonify({
        "error_count": len(error_log),
        "recent_errors": error_log[-5:] if error_log else []
    })

@app.route('/')
def home():
    return "Northstar Retail Inventory Service - POLLING MODE<br>Use /api/stock to check inventory"

if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)