from flask import Flask, render_template_string, request, jsonify
import sqlite3
import os

app = Flask(__name__)

# Get port from environment or use 8080
PORT = int(os.environ.get('PORT', 8080))
DB_FILE = 'caravan_manager.db'

def init_database():
    """Initialize SQLite database"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS posts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT NOT NULL,
                  content TEXT NOT NULL,
                  platform TEXT,
                  status TEXT DEFAULT 'draft',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS leads
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  phone TEXT,
                  email TEXT,
                  message TEXT,
                  platform TEXT,
                  status TEXT DEFAULT 'new',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS messages
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  sender_name TEXT,
                  message_text TEXT,
                  platform TEXT,
                  is_read INTEGER DEFAULT 0,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    conn.commit()
    conn.close()

# Initialize database on startup (runs under both Gunicorn and direct execution)
init_database()

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def dashboard():
    """Main dashboard"""
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get statistics"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) as count FROM leads WHERE status = "new"')
    new_leads = c.fetchone()['count']
    
    c.execute('SELECT COUNT(*) as count FROM messages WHERE is_read = 0')
    unread_messages = c.fetchone()['count']
    
    c.execute('SELECT COUNT(*) as count FROM posts WHERE status = "published"')
    published_posts = c.fetchone()['count']
    
    c.execute('SELECT COUNT(*) as count FROM leads')
    total_leads = c.fetchone()['count']
    
    conn.close()
    
    return jsonify({
        'new_leads': new_leads,
        'unread_messages': unread_messages,
        'published_posts': published_posts,
        'total_leads': total_leads
    })

@app.route('/api/leads', methods=['GET', 'POST'])
def manage_leads():
    """Manage leads"""
    conn = get_db()
    c = conn.cursor()
    
    if request.method == 'GET':
        c.execute('SELECT * FROM leads ORDER BY created_at DESC LIMIT 50')
        leads = [dict(row) for row in c.fetchall()]
        conn.close()
        return jsonify(leads)
    
    elif request.method == 'POST':
        data = request.json
        c.execute('''INSERT INTO leads 
                     (name, phone, email, message, platform, status)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (data.get('name'), data.get('phone'), data.get('email'),
                   data.get('message'), data.get('platform', 'manual'), 'new'))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success', 'message': 'ליד נוסף בהצלחה'})

@app.route('/api/posts', methods=['GET', 'POST'])
def manage_posts():
    """Manage posts"""
    conn = get_db()
    c = conn.cursor()
    
    if request.method == 'GET':
        c.execute('SELECT * FROM posts ORDER BY created_at DESC LIMIT 50')
        posts = [dict(row) for row in c.fetchall()]
        conn.close()
        return jsonify(posts)
    
    elif request.method == 'POST':
        data = request.json
        c.execute('''INSERT INTO posts 
                     (title, content, platform, status)
                     VALUES (?, ?, ?, ?)''',
                  (data.get('title'), data.get('content'), 
                   data.get('platform', 'facebook'), 'draft'))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success', 'message': 'פוסט נוצר בהצלחה'})

DASHBOARD_HTML = '''
<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🚐 מנהל קראוונים</title>
    <style>
        :root {
            --primary: #FF6B35;
            --secondary: #004E89;
            --bg-light: #F5F5F5;
            --text-dark: #2D2D2D;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--bg-light);
            color: var(--text-dark);
        }
        
        .container {
            display: flex;
            height: 100vh;
        }
        
        .sidebar {
            width: 250px;
            background: linear-gradient(135deg, var(--secondary) 0%, #003366 100%);
            color: white;
            padding: 30px 0;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .sidebar h1 {
            font-size: 24px;
            padding: 0 20px 30px;
            border-bottom: 2px solid rgba(255,255,255,0.2);
            margin-bottom: 30px;
            text-align: center;
        }
        
        .nav-item {
            padding: 15px 20px;
            cursor: pointer;
            border-left: 4px solid transparent;
            transition: all 0.3s;
        }
        
        .nav-item:hover {
            background: rgba(255,255,255,0.1);
            border-left-color: var(--primary);
        }
        
        .nav-item.active {
            background: rgba(255,255,255,0.15);
            border-left-color: var(--primary);
            font-weight: 600;
        }
        
        .main-content {
            flex: 1;
            overflow-y: auto;
            padding: 40px;
        }
        
        .header h2 {
            font-size: 32px;
            margin-bottom: 30px;
            color: var(--text-dark);
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }
        
        .stat-card {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            border-top: 4px solid var(--primary);
            text-align: center;
        }
        
        .stat-number {
            font-size: 40px;
            font-weight: 700;
            color: var(--primary);
            margin-bottom: 10px;
        }
        
        .stat-label {
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .section {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            margin-bottom: 30px;
        }
        
        .section h3 {
            font-size: 20px;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 2px solid var(--bg-light);
        }
        
        .form-group {
            margin-bottom: 15px;
        }
        
        label {
            display: block;
            margin-bottom: 8px;
            color: var(--text-dark);
            font-weight: 500;
        }
        
        input, textarea, select {
            width: 100%;
            padding: 12px;
            border: 1px solid #E0E0E0;
            border-radius: 8px;
            font-family: inherit;
            font-size: 14px;
        }
        
        input:focus, textarea:focus, select:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(255, 107, 53, 0.1);
        }
        
        textarea {
            resize: vertical;
            min-height: 100px;
        }
        
        button {
            background: linear-gradient(135deg, var(--primary) 0%, #ff5a2d 100%);
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.3s;
        }
        
        button:hover {
            transform: translateY(-2px);
        }
        
        .page {
            display: none;
        }
        
        .page.active {
            display: block;
            animation: fadeIn 0.3s;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        
        .table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        
        .table th {
            background: var(--bg-light);
            padding: 15px;
            text-align: right;
            font-weight: 600;
            border-bottom: 2px solid #E0E0E0;
        }
        
        .table td {
            padding: 15px;
            border-bottom: 1px solid #E0E0E0;
        }
        
        .badge {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .badge-new {
            background: #FFE5D9;
            color: var(--primary);
        }
        
        .badge-draft {
            background: #D9E8FF;
            color: var(--secondary);
        }
        
        @media (max-width: 768px) {
            .container {
                flex-direction: column;
            }
            
            .sidebar {
                width: 100%;
                height: auto;
            }
            
            .main-content {
                padding: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="sidebar">
            <h1>🚐 קראוונים</h1>
            <div class="nav-item active" onclick="showPage('dashboard')">📊 לוח בקרה</div>
            <div class="nav-item" onclick="showPage('posts')">📝 פוסטים</div>
            <div class="nav-item" onclick="showPage('leads')">🎯 לידים</div>
            <div class="nav-item" onclick="showPage('messages')">💬 הודעות</div>
        </div>
        
        <div class="main-content">
            <div id="dashboard" class="page active">
                <div class="header">
                    <h2>לוח בקרה</h2>
                </div>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-number" id="new-leads">0</div>
                        <div class="stat-label">לידים חדשים</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="unread-messages">0</div>
                        <div class="stat-label">הודעות</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="published-posts">0</div>
                        <div class="stat-label">פוסטים</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="total-leads">0</div>
                        <div class="stat-label">סה"כ לידים</div>
                    </div>
                </div>
            </div>
            
            <div id="posts" class="page">
                <div class="header">
                    <h2>ניהול פוסטים</h2>
                </div>
                <div class="section">
                    <h3>יצירת פוסט חדש</h3>
                    <form onsubmit="createPost(event)">
                        <div class="form-group">
                            <label>כותרת</label>
                            <input type="text" id="post-title" required>
                        </div>
                        <div class="form-group">
                            <label>תוכן</label>
                            <textarea id="post-content" required></textarea>
                        </div>
                        <div class="form-group">
                            <label>פלטפורמה</label>
                            <select id="post-platform">
                                <option value="facebook">פייסבוק</option>
                                <option value="instagram">אינסטגרם</option>
                                <option value="both">שניהם</option>
                            </select>
                        </div>
                        <button type="submit">יצור פוסט</button>
                    </form>
                </div>
            </div>
            
            <div id="leads" class="page">
                <div class="header">
                    <h2>ניהול לידים</h2>
                </div>
                <div class="section">
                    <h3>הוסף ליד חדש</h3>
                    <form onsubmit="createLead(event)">
                        <div class="form-group">
                            <label>שם</label>
                            <input type="text" id="lead-name" required>
                        </div>
                        <div class="form-group">
                            <label>טלפון</label>
                            <input type="tel" id="lead-phone">
                        </div>
                        <div class="form-group">
                            <label>אימייל</label>
                            <input type="email" id="lead-email">
                        </div>
                        <div class="form-group">
                            <label>הודעה</label>
                            <textarea id="lead-message"></textarea>
                        </div>
                        <button type="submit">הוסף ליד</button>
                    </form>
                </div>
            </div>
            
            <div id="messages" class="page">
                <div class="header">
                    <h2>הודעות</h2>
                </div>
                <div class="section">
                    <div id="messages-list">אין הודעות עדיין</div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        function showPage(pageId) {
            document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
            document.getElementById(pageId).classList.add('active');
            
            document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));
            event.target.classList.add('active');
            
            if (pageId === 'dashboard') loadStats();
        }
        
        function loadStats() {
            fetch('/api/stats')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('new-leads').textContent = data.new_leads;
                    document.getElementById('unread-messages').textContent = data.unread_messages;
                    document.getElementById('published-posts').textContent = data.published_posts;
                    document.getElementById('total-leads').textContent = data.total_leads;
                });
        }
        
        function createPost(e) {
            e.preventDefault();
            const post = {
                title: document.getElementById('post-title').value,
                content: document.getElementById('post-content').value,
                platform: document.getElementById('post-platform').value
            };
            
            fetch('/api/posts', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(post)
            })
            .then(r => r.json())
            .then(data => {
                alert('פוסט נוצר בהצלחה!');
                e.target.reset();
            });
        }
        
        function createLead(e) {
            e.preventDefault();
            const lead = {
                name: document.getElementById('lead-name').value,
                phone: document.getElementById('lead-phone').value,
                email: document.getElementById('lead-email').value,
                message: document.getElementById('lead-message').value
            };
            
            fetch('/api/leads', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(lead)
            })
            .then(r => r.json())
            .then(data => {
                alert('ליד נוסף בהצלחה!');
                e.target.reset();
            });
        }
        
        window.addEventListener('load', () => {
            loadStats();
            setInterval(loadStats, 30000);
        });
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=PORT, debug=False)
