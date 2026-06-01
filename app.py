import os, sys, io, threading, json, time, re

class Unbuffered:
    def __init__(self, s): self.s = s
    def write(self, d): self.s.write(d); self.s.flush()
    def flush(self): self.s.flush()
    def __getattr__(self, a): return getattr(self.s, a)

sys.stdout = Unbuffered(sys.stdout)
sys.stderr = Unbuffered(sys.stderr)

from flask import Flask, render_template, request, jsonify
app = Flask(__name__)

from zefoy_bot import ZefoyBot, VIEW_OPTIONS, VIEW_LABELS, get_count

active_bot = None
bot_thread = None
bot_lock = threading.Lock()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/start', methods=['POST'])
def start_bot():
    global active_bot, bot_thread

    data = request.get_json() or {}
    url = data.get('url', '').strip()
    target_key = data.get('target', '1k')

    if not url:
        return jsonify({'error': 'Video URL required'}), 400

    if not re.match(r'https?://(www\.)?tiktok\.com/@.+?/video/\d+', url):
        return jsonify({'error': 'Invalid TikTok video URL'}), 400

    if target_key not in VIEW_OPTIONS:
        return jsonify({'error': 'Invalid target'}), 400

    with bot_lock:
        if active_bot and active_bot.running:
            return jsonify({'error': 'Bot already running'}), 409

        target = VIEW_OPTIONS[target_key]
        active_bot = ZefoyBot(url, target, headless=True)

        def run_bot():
            active_bot.run()

        bot_thread = threading.Thread(target=run_bot, daemon=True)
        bot_thread.start()

    return jsonify({'status': 'started', 'target': target, 'label': VIEW_LABELS[target_key]})

@app.route('/api/stop', methods=['POST'])
def stop_bot():
    global active_bot
    with bot_lock:
        if active_bot and active_bot.running:
            active_bot.stop()
            return jsonify({'status': 'stopping'})
        return jsonify({'status': 'not_running'})

@app.route('/api/status')
def get_status():
    global active_bot
    with bot_lock:
        if not active_bot:
            return jsonify({'status': 'idle', 'message': 'No bot running'})
        return jsonify(active_bot.get_progress())

@app.route('/api/count')
def get_view_count():
    url = request.args.get('url', '').strip()
    if not url:
        return jsonify({'error': 'URL required'}), 400
    count = get_count(url)
    return jsonify({'count': count})

@app.route('/api/options')
def get_options():
    return jsonify({'options': {k: {'value': v, 'label': VIEW_LABELS[k]} for k, v in VIEW_OPTIONS.items()}})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
