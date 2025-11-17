from flask import Flask, request, jsonify
from flask_cors import CORS
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import threading
import yt_dlp

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend access

# Thread pool with max workers to handle concurrent downloads
MAX_WORKERS = 10  # Adjust based on your needs
executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)

# Queue to track active tasks
active_tasks = {}
tasks_lock = threading.Lock()

def download_audio(url, task_id):
    try:
        print(f"[{task_id}] Starting download: {url}")
        
        # Update task status
        with tasks_lock:
            active_tasks[task_id] = {'status': 'downloading', 'url': url}
        
        # Download the file
        ydl_opts = {
            'format': 'm4a/bestaudio/best',
            'postprocessors': [{  # Extract audio using ffmpeg
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
            }]
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        error_code = ydl.download([url])
                
        # Update task status
        with tasks_lock:
            active_tasks[task_id] = {
                'status': 'completed',
                'url': url,
                'error_code': error_code
            }
        
        print(f"[{task_id}] Download complete. Status: {error_code}")
        
    except Exception as e:
        error_msg = str(e)
        print(f"[{task_id}] Error downloading {url}: {error_msg}")
        
        # Update task status
        with tasks_lock:
            active_tasks[task_id] = {
                'status': 'failed',
                'url': url,
                'error': error_msg
            }

@app.route('/download', methods=['POST'])
def download_url():
    """Endpoint to accept URL and start background download"""
    data = request.get_json()
    
    if not data or 'url' not in data:
        return jsonify({'error': 'URL is required'}), 400
    
    url = data['url']
    
    # Validate URL format
    if not url.startswith(('http://', 'https://')):
        return jsonify({'error': 'Invalid URL format'}), 400
    
    # Generate task ID
    task_id = datetime.now().strftime("%Y%m%d%H%M%S%f")
    
    # Initialize task status
    with tasks_lock:
        active_tasks[task_id] = {'status': 'queued', 'url': url}
    
    # Submit to thread pool (non-blocking)
    executor.submit(download_audio, url, task_id)
    
    return jsonify({
        'message': 'Download queued',
        'task_id': task_id,
        'url': url
    }), 202

@app.route('/status', methods=['GET'])
def get_all_status():
    """Get status of all tasks"""
    with tasks_lock:
        tasks_copy = dict(active_tasks)
    
    # Count tasks by status
    stats = {
        'total': len(tasks_copy),
        'queued': sum(1 for t in tasks_copy.values() if t['status'] == 'queued'),
        'downloading': sum(1 for t in tasks_copy.values() if t['status'] == 'downloading'),
        'completed': sum(1 for t in tasks_copy.values() if t['status'] == 'completed'),
        'failed': sum(1 for t in tasks_copy.values() if t['status'] == 'failed'),
    }
    
    return jsonify({
        'stats': stats,
        'tasks': tasks_copy
    }), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)
