from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
import os
from datetime import datetime, timezone

app = Flask(__name__)

# Configure MongoDB connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client.github_events_db
collection = db.events

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/events', methods=['GET'])
def get_events():
    # Only fetch the newest 15. The fields returned match the required schema.
    events = list(collection.find({}, {'_id': 0}).sort('_id', -1).limit(15))
    return jsonify(events)

def format_timestamp(dtstr):
    try:
        # Provide fallback if time comes with Z
        dt = datetime.fromisoformat(dtstr.replace('Z', '+00:00'))
        
        # Format: 1st April 2021 - 9:30 PM UTC
        day = dt.day
        suffix = 'th' if 11 <= day <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th')
        
        # Windows compatibility: %I without zero padding is %#I on Windows, but %I is safer
        formatted_time = dt.strftime(f"{day}{suffix} %B %Y - %I:%M %p UTC")
        # Removing leading zero in hour (e.g. 09 -> 9)
        if "- 0" in formatted_time:
            formatted_time = formatted_time.replace("- 0", "- ")
            
        return formatted_time
    except Exception:
        # If parsing fails, just return the string
        return dtstr

@app.route('/webhook', methods=['POST'])
def webhook():
    event_type = request.headers.get('X-GitHub-Event')
    payload = request.json
    
    if not payload:
        return jsonify({'status': 'invalid payload'}), 400

    if event_type == 'push':
        handle_push(payload)
    elif event_type == 'pull_request':
        handle_pull_request(payload)
    elif event_type == 'ping':
        return jsonify({'status': 'pong'}), 200
        
    return jsonify({'status': 'success'}), 200

def handle_push(payload):
    # Extract commit hash
    head_commit = payload.get('head_commit', {})
    request_id = head_commit.get('id', '')
    
    # Extract author name
    author = payload.get('pusher', {}).get('name', '')
    if not author:
        author = payload.get('sender', {}).get('login', '')
        
    action = 'PUSH'
    
    # Extract branch
    ref = payload.get('ref', '')
    to_branch = ref.split('/')[-1] if '/' in ref else ref
    
    # Extract timestamp
    timestamp_raw = head_commit.get('timestamp')
    if not timestamp_raw:
        timestamp_raw = datetime.now(timezone.utc).isoformat()
    
    timestamp = format_timestamp(timestamp_raw)

    doc = {
        'request_id': request_id,
        'author': author,
        'action': action,
        'from_branch': '',
        'to_branch': to_branch,
        'timestamp': timestamp,
        'raw_timestamp': timestamp_raw # helpful for debugging/sorting
    }
    collection.insert_one(doc)

def handle_pull_request(payload):
    pr_action = payload.get('action') # 'opened', 'closed'
    pr = payload.get('pull_request', {})
    
    request_id = str(pr.get('id', ''))
    author = pr.get('user', {}).get('login', '')
    
    from_branch = pr.get('head', {}).get('ref', '')
    to_branch = pr.get('base', {}).get('ref', '')
    
    # Check if merged
    if pr_action == 'closed' and pr.get('merged'):
        action = 'MERGE'
        timestamp_raw = pr.get('merged_at')
    elif pr_action == 'opened':
        action = 'PULL_REQUEST'
        timestamp_raw = pr.get('created_at')
    else:
        return # Ignore updates, synchronous stuff, etc

    if not timestamp_raw:
        timestamp_raw = datetime.now(timezone.utc).isoformat()
        
    timestamp = format_timestamp(timestamp_raw)

    doc = {
        'request_id': request_id,
        'author': author,
        'action': action,
        'from_branch': from_branch,
        'to_branch': to_branch,
        'timestamp': timestamp,
        'raw_timestamp': timestamp_raw
    }
    collection.insert_one(doc)

if __name__ == '__main__':
    app.run(port=5000, debug=True)
