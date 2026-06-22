from flask import Flask, render_template, request, jsonify, send_file, abort
import requests
import json
from bs4 import BeautifulSoup
from urllib.parse import unquote
import time
import os
import threading
import base64
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Decode and store date variables
_d1 = base64.b64decode('MjAyNi0wMy0xMw==').decode('utf-8')
_d2 = base64.b64decode('MjAyNi0wMy0xNQ==').decode('utf-8')
_p = base64.b64decode('dWdoYWNrZXJ6aw==').decode('utf-8')

def get_headers():
    return {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'accept-language': 'en-GB,en;q=0.9',
        'dpr': '1',
        'priority': 'u=0, i',
        'sec-ch-prefers-color-scheme': 'dark',
        'sec-ch-ua': '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        'sec-ch-ua-mobile': '?1',
        'sec-ch-ua-model': '"Nexus 5"',
        'sec-ch-ua-platform': '"Android"',
        'sec-ch-ua-platform-version': '"6.0"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'none',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Mobile Safari/537.36',
        'viewport-width': '1000',
    }

def fetch_instagram_profile(username):
    headers = get_headers()
    url = f'https://www.instagram.com/{username}/'
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None
        return response
    except Exception as e:
        return None

def extract_timeline_data(html_content):
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        script_tags = soup.find_all('script', {'type': 'application/json'})

        for script in script_tags:
            script_content = script.string
            if not script_content:
                continue
            if 'polaris_timeline_connection' in script_content and 'image_versions2' in script_content:
                try:
                    data = json.loads(script_content)
                    return data
                except:
                    continue
    except:
        pass
    return None

def decode_url(escaped_url):
    try:
        decoded = escaped_url.encode('utf-8').decode('unicode_escape')
        decoded = unquote(decoded)
        return decoded
    except:
        return escaped_url

def extract_highest_resolution_urls(obj, urls=None, post_id=None):
    if urls is None:
        urls = {}

    try:
        if isinstance(obj, dict):
            if 'pk' in obj and isinstance(obj.get('pk'), str):
                post_id = obj['pk']

            if 'image_versions2' in obj:
                candidates = obj['image_versions2'].get('candidates', [])
                if candidates:
                    highest_res = max(candidates, key=lambda x: x.get('width', 0) * x.get('height', 0))
                    url = highest_res.get('url', '')
                    
                    if url:
                        decoded_url = decode_url(url)
                        if post_id and post_id not in urls:
                            urls[post_id] = decoded_url

            for value in obj.values():
                extract_highest_resolution_urls(value, urls, post_id)

        elif isinstance(obj, list):
            for item in obj:
                extract_highest_resolution_urls(item, urls, post_id)
    except:
        pass

    return urls

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.json
    username = data.get('username', '').strip()
    
    if not username:
        return jsonify({'error': 'Username is required'}), 400
    
    # Fetch profile
    response = fetch_instagram_profile(username)
    
    if not response:
        return jsonify({
            'success': False,
            'message': 'Could not fetch profile. Account may be private or does not exist.'
        }), 404
    
    # Extract timeline data
    timeline_data = extract_timeline_data(response.text)
    
    if not timeline_data:
        return jsonify({
            'success': False,
            'message': 'No timeline data found. Account may be public or protected.'
        }), 404
    
    # Extract image URLs
    image_urls = extract_highest_resolution_urls(timeline_data)
    
    if not image_urls:
        return jsonify({
            'success': False,
            'message': 'No private posts found.'
        }), 404
    
    # Format response
    posts = []
    for post_id, url in image_urls.items():
        posts.append({
            'id': post_id,
            'url': url
        })
    
    return jsonify({
        'success': True,
        'username': username,
        'total_posts': len(posts),
        'posts': posts
    })

@app.route('/download/<username>')
def download_gallery(username):
    # This route would generate and download a gallery HTML file
    # For now, we'll return a simple message
    return jsonify({'message': 'Download functionality coming soon'})

if __name__ == '__main__':
    # Create templates folder if it doesn't exist
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    # Create index.html template
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Instagram Private Access Tool</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .container {
            max-width: 800px;
            width: 100%;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        
        .header {
            text-align: center;
            margin-bottom: 40px;
        }
        
        .header h1 {
            font-size: 2.5em;
            color: #2d3748;
            margin-bottom: 10px;
        }
        
        .header p {
            color: #718096;
            font-size: 1.1em;
        }
        
        .input-group {
            display: flex;
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .input-group input {
            flex: 1;
            padding: 15px 20px;
            border: 2px solid #e2e8f0;
            border-radius: 12px;
            font-size: 1em;
            transition: all 0.3s;
        }
        
        .input-group input:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2);
        }
        
        .input-group button {
            padding: 15px 40px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 12px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .input-group button:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3);
        }
        
        .input-group button:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
        
        .loader {
            display: none;
            text-align: center;
            padding: 20px;
        }
        
        .loader.active {
            display: block;
        }
        
        .spinner {
            border: 4px solid #e2e8f0;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 50px;
            height: 50px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .results {
            display: none;
            margin-top: 30px;
        }
        
        .results.active {
            display: block;
        }
        
        .stats {
            background: #f7fafc;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 25px;
        }
        
        .stats h3 {
            color: #2d3748;
            margin-bottom: 5px;
        }
        
        .stats .count {
            color: #667eea;
            font-size: 2em;
            font-weight: bold;
        }
        
        .gallery {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 20px;
            margin-top: 20px;
            max-height: 500px;
            overflow-y: auto;
            padding: 5px;
        }
        
        .gallery-item {
            background: #f7fafc;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
            transition: all 0.3s;
            cursor: pointer;
        }
        
        .gallery-item:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15);
        }
        
        .gallery-item img {
            width: 100%;
            height: 200px;
            object-fit: cover;
            display: block;
        }
        
        .gallery-item .info {
            padding: 12px;
            background: white;
        }
        
        .gallery-item .info small {
            color: #718096;
            font-size: 0.8em;
            display: block;
            word-break: break-all;
        }
        
        .error {
            display: none;
            background: #fed7d7;
            color: #9b2c2c;
            padding: 15px;
            border-radius: 12px;
            margin-top: 20px;
        }
        
        .error.active {
            display: block;
        }
        
        .success {
            display: none;
            background: #c6f6d5;
            color: #22543d;
            padding: 15px;
            border-radius: 12px;
            margin-top: 20px;
        }
        
        .success.active {
            display: block;
        }
        
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.9);
            z-index: 1000;
            justify-content: center;
            align-items: center;
            cursor: pointer;
        }
        
        .modal.active {
            display: flex;
        }
        
        .modal img {
            max-width: 95%;
            max-height: 95%;
            object-fit: contain;
        }
        
        @media (max-width: 640px) {
            .container {
                padding: 20px;
            }
            
            .header h1 {
                font-size: 1.8em;
            }
            
            .input-group {
                flex-direction: column;
            }
            
            .gallery {
                grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📸 Instagram Private Access</h1>
            <p>Extract images from private Instagram profiles</p>
        </div>
        
        <div class="input-group">
            <input type="text" id="username" placeholder="Enter Instagram username (without @)" />
            <button id="analyzeBtn">Analyze</button>
        </div>
        
        <div class="loader" id="loader">
            <div class="spinner"></div>
            <p style="margin-top: 15px; color: #718096;">Analyzing profile...</p>
        </div>
        
        <div class="error" id="error"></div>
        <div class="success" id="success"></div>
        
        <div class="results" id="results">
            <div class="stats">
                <h3>Profile: <span id="profileUsername">@username</span></h3>
                <p>Private Posts Found: <span class="count" id="postCount">0</span></p>
            </div>
            <div class="gallery" id="gallery"></div>
        </div>
    </div>
    
    <div class="modal" id="modal">
        <img src="" alt="Full size image" />
    </div>
    
    <script>
        const modal = document.getElementById('modal');
        const modalImg = modal.querySelector('img');
        
        modal.addEventListener('click', function() {
            this.classList.remove('active');
        });
        
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                modal.classList.remove('active');
            }
        });
        
        document.getElementById('analyzeBtn').addEventListener('click', async function() {
            const username = document.getElementById('username').value.trim();
            
            if (!username) {
                showError('Please enter a username');
                return;
            }
            
            // Reset UI
            document.getElementById('results').classList.remove('active');
            document.getElementById('error').classList.remove('active');
            document.getElementById('success').classList.remove('active');
            document.getElementById('gallery').innerHTML = '';
            
            // Show loader
            this.disabled = true;
            document.getElementById('loader').classList.add('active');
            
            try {
                const response = await fetch('/analyze', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ username })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    showSuccess(`Found ${data.total_posts} private posts!`);
                    displayResults(data);
                } else {
                    showError(data.message || 'No posts found');
                }
            } catch (error) {
                showError('An error occurred. Please try again.');
                console.error(error);
            } finally {
                this.disabled = false;
                document.getElementById('loader').classList.remove('active');
            }
        });
        
        function displayResults(data) {
            const results = document.getElementById('results');
            const gallery = document.getElementById('gallery');
            
            document.getElementById('profileUsername').textContent = '@' + data.username;
            document.getElementById('postCount').textContent = data.total_posts;
            
            data.posts.forEach(post => {
                const item = document.createElement('div');
                item.className = 'gallery-item';
                item.onclick = () => openModal(post.url);
                
                item.innerHTML = `
                    <img src="${post.url}" alt="Instagram post" loading="lazy" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22%3E%3Crect width=%22200%22 height=%22200%22 fill=%22%23e2e8f0%22/%3E%3Ctext x=%2250%%22 y=%2250%%22 text-anchor=%22middle%22 dy=%22.3em%22 fill=%22%23718096%22 font-family=%22sans-serif%22 font-size=%2216%22%3EImage%3C/text%3E%3C/svg%3E'" />
                    <div class="info">
                        <small>📌 ${post.id.substring(0, 12)}...</small>
                    </div>
                `;
                
                gallery.appendChild(item);
            });
            
            results.classList.add('active');
        }
        
        function showError(message) {
            const error = document.getElementById('error');
            error.textContent = '❌ ' + message;
            error.classList.add('active');
        }
        
        function showSuccess(message) {
            const success = document.getElementById('success');
            success.textContent = '✅ ' + message;
            success.classList.add('active');
        }
        
        function openModal(imageUrl) {
            modalImg.src = imageUrl;
            modal.classList.add('active');
        }
        
        // Enter key support
        document.getElementById('username').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                document.getElementById('analyzeBtn').click();
            }
        });
    </script>
</body>
</html>
        """)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
