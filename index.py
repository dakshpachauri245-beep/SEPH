#!/usr/bin/env python3
"""
Comprehensive AI Search Engine with Emotion Classification
Sets up both API endpoints and web UI with all features integrated.
"""

from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_cors import CORS
import sys
import os
import logging
import threading
import time
import tempfile
from datetime import datetime
from io import StringIO
import contextlib

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# Import modules
try:
    from enhanced_scraper import scrape_ddg_enhanced
    logger.info("✅ Enhanced scraper module loaded successfully")
    search_function = scrape_ddg_enhanced
except ImportError as e:
    logger.warning(f"⚠️  Enhanced scraper not available: {e}")
    try:
        from search_engine import scrape_ddg_html
        logger.info("✅ Fallback search engine module loaded successfully")
        search_function = scrape_ddg_html
    except ImportError as e2:
        logger.error(f"❌ No search engine available: {e2}")
        search_function = None

try:
    from emotion_classifier import classify_query, get_model_status, load_model
    logger.info("✅ Emotion classifier module loaded successfully")
except ImportError as e:
    logger.error(f"❌ Failed to load emotion classifier: {e}")
    classify_query = None
    get_model_status = None

try:
    from text_humanizer import humanizer
    logger.info("✅ Text humanizer module loaded")
except Exception as e:
    logger.error(f"❌ Failed to load text humanizer: {e}")
    humanizer = None

# Create Flask app
app = Flask(__name__, template_folder='templates')
CORS(app)  # Enable CORS for all routes

# Initialize Sandbox Manager
try:
    from sandbox_manager import DockerSandbox
    sandbox = DockerSandbox()
    # Only build image if NOT in serverless/Modal environment to save credits
    if sandbox.docker_available and not os.environ.get('MODAL_SERVING'):
        # Build image in background
        threading.Thread(target=sandbox.build_image, daemon=True).start()
except ImportError as e:
    logger.error(f"❌ Failed to load Sandbox Manager: {e}")
    sandbox = None

# System status tracker
system_status = {
    'start_time': datetime.now(),
    'requests_count': 0,
    'errors_count': 0,
    'model_loaded': False
}

def update_system_stats(endpoint_type):
    """Update system statistics."""
    if endpoint_type == 'error':
        system_status['errors_count'] += 1
    else:
        system_status['requests_count'] += 1

def get_system_health():
    """Get comprehensive system health status."""
    uptime = datetime.now() - system_status['start_time']
    
    health = {
        'status': 'healthy',
        'uptime_seconds': uptime.total_seconds(),
        'uptime_human': str(uptime).split('.')[0],
        'search_engine': 'available' if search_function else 'unavailable',
        'emotion_classifier': 'available' if classify_query else 'unavailable',
        'model_loaded': system_status['model_loaded'],
        'statistics': {
            'requests': system_status['requests_count'],
            'errors': system_status['errors_count']
        }
    }
    
    if not search_function or not classify_query:
        health['status'] = 'degraded'
    elif system_status['errors_count'] > 10:
        health['status'] = 'unhealthy'
    
    return health

def load_emotion_model():
    """Load emotion model in background."""
    try:
        logger.info("🔄 Loading emotion classification model in background...")
        if load_model():
            system_status['model_loaded'] = True
            logger.info("✅ Emotion model loaded successfully")
        else:
            logger.warning("⚠️ Emotion model loading failed, using fallback")
    except Exception as e:
        logger.error(f"❌ Error loading emotion model: {e}")
        system_status['model_loaded'] = False

# Routes
@app.route('/')
def index():
    """Serve the main page with redirect to test UI."""
    return redirect(url_for('test_ui'))

@app.route('/test')
def test_ui():
    """Serve the enhanced test UI with both search and classification."""
    try:
        return render_template('test_ui.html')
    except Exception as e:
        logger.error(f"❌ Error serving test UI: {e}")
        return f"""
        <html>
        <head><title>AI Search Engine</title></head>
        <body>
            <h1>AI Search Engine</h1>
            <p>Error loading UI: {str(e)}</p>
            <p>Try the API endpoints:</p>
            <ul>
                <li><a href="/search?q=test">/search?q=test</a></li>
                <li><a href="/classify?text=test">/classify?text=test</a></li>
                <li><a href="/status">/status</a></li>
            </ul>
        </body>
        </html>
        """, 500

@app.route('/search')
def search():
    """Search endpoint using enhanced DuckDuckGo scraper."""
    query = request.args.get('q', '').strip()
    
    if not query:
        update_system_stats('error')
        return jsonify({'error': 'Missing query parameter', 'suggestion': 'Use: /search?q=your search query'}), 400
    
    if not search_function:
        update_system_stats('error')
        return jsonify({'error': 'Search engine unavailable'}), 503
    
    try:
        logger.info(f"🔍 Searching for: {query}")
        start_time = time.time()
        
        results = search_function(query, max_results=10)
        
        search_time = time.time() - start_time
        update_system_stats('search')
        
        logger.info(f"✅ Found {len(results)} results in {search_time:.2f}s")
        
        return jsonify({
            'query': query,
            'results': results,
            'count': len(results),
            'search_time': round(search_time, 3),
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        update_system_stats('error')
        logger.error(f"❌ Search error: {e}")
        return jsonify({
            'error': 'Search failed',
            'details': str(e),
            'suggestion': 'Try a different query or check logs'
        }), 500

@app.route('/classify')
def classify():
    """Emotion classification endpoint with comprehensive analysis."""
    text = request.args.get('text', '').strip()
    
    if not text:
        update_system_stats('error')
        return jsonify({
            'error': 'Missing text parameter',
            'suggestion': 'Use: /classify?text=your text to analyze'
        }), 400
    
    if not classify_query:
        update_system_stats('error')
        return jsonify({'error': 'Emotion classifier unavailable'}), 503
    
    try:
        logger.info(f"🧠 Classifying text: {text[:100]}...")
        start_time = time.time()
        
        result = classify_query(text)
        
        classification_time = time.time() - start_time
        update_system_stats('classify')
        
        # Add metadata to result
        result['metadata'] = {
            'text_length': len(text),
            'classification_time': round(classification_time, 3),
            'timestamp': datetime.now().isoformat(),
            'model_loaded': system_status['model_loaded']
        }
        
        logger.info(f"✅ Classification complete in {classification_time:.3f}s")
        
        return jsonify(result)
    
    except Exception as e:
        update_system_stats('error')
        logger.error(f"❌ Classification error: {e}")
        return jsonify({
            'error': 'Classification failed',
            'details': str(e),
            'fallback': {
                'primary_state': 'neutral_regulation',
                'confidence': 1.0,
                'tool': 'web_search',
                'psychological_profile': {'valence': 0.0, 'arousal': 0.0, 'engagement': 0.0, 'regulation': 1.0},
                'note': 'Using fallback due to classification error'
            }
        }), 500

@app.route('/humanize', methods=['POST'])
def humanize():
    """Humanize/Rewrite text using AI."""
    if not humanizer:
        return jsonify({'error': 'Humanizer service unavailable'}), 503
        
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Missing text field'}), 400
        
    text = data['text']
    style = data.get('style', 'more natural and engaging')
    
    try:
        start = time.time()
        result = humanizer.humanize_text(text, style)
        
        return jsonify({
            'original': text,
            'humanized': result,
            'time': round(time.time() - start, 3)
        })
    except Exception as e:
        logger.error(f"Humanize error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/status')
def status():
    """Get comprehensive system status."""
    try:
        health = get_system_health()
        
        # Add model status if available
        if get_model_status:
            try:
                model_info = get_model_status()
                health['emotion_classifier_details'] = model_info
            except Exception as e:
                logger.warning(f"⚠️ Could not get model status: {e}")
        
        # Add available endpoints
        health['endpoints'] = {
            'search': {
                'path': '/search',
                'method': 'GET',
                'parameters': {'q': 'search query'},
                'status': 'available' if search_function else 'unavailable'
            },
            'classify': {
                'path': '/classify',
                'method': 'GET', 
                'parameters': {'text': 'text to analyze'},
                'status': 'available' if classify_query else 'unavailable'
            },
            'status': {
                'path': '/status',
                'method': 'GET',
                'status': 'available'
            },
            'test_ui': {
                'path': '/test',
                'method': 'GET',
                'status': 'available'
            }
        }
        
        return jsonify(health)
    
    except Exception as e:
        logger.error(f"❌ Status endpoint error: {e}")
        return jsonify({
            'error': 'Status check failed',
            'details': str(e),
            'status': 'unknown'
        }), 500

@app.route('/health')
def health_check():
    """Simple health check endpoint."""
    health = get_system_health()
    status_code = 200 if health['status'] == 'healthy' else 503
    return jsonify({'status': health['status']}), status_code

@app.route('/api/docs')
def api_docs():
    """API documentation endpoint."""
    return jsonify({
        'name': 'AI Search Engine with Emotion Classification',
        'version': '2.0',
        'description': 'A modular search engine that combines DuckDuckGo search with psychological emotion classification',
        'endpoints': {
            '/search': {
                'method': 'GET',
                'description': 'Search DuckDuckGo for web results',
                'parameters': {
                    'q': 'Search query (required)'
                },
                'response': {
                    'query': 'original search query',
                    'results': 'array of search results',
                    'count': 'number of results',
                    'search_time': 'search duration in seconds'
                }
            },
            '/classify': {
                'method': 'GET',
                'description': 'Analyze text for psychological and emotional content',
                'parameters': {
                    'text': 'Text to analyze (required)'
                },
                'response': {
                    'primary_state': 'psychological state description',
                    'confidence': 'confidence score (0-1)',
                    'tool': 'recommended tool based on analysis',
                    'psychological_profile': 'detailed psychological metrics',
                    'emotion_percentages': 'emotion analysis with percentages',
                    'psychological_insights': 'human-readable insights'
                }
            },
            '/execute': {
                'method': 'POST',
                'description': 'Execute Python code safely and return results',
                'parameters': {
                    'code': 'Python code to execute (required)',
                    'generate_files': 'Boolean to enable file generation (optional)'
                },
                'response': {
                    'success': 'boolean indicating if execution succeeded',
                    'output': 'captured stdout output',
                    'result': 'last expression result as string',
                    'error': 'error message if execution failed',
                    'files': 'array of generated files with content (if enabled)'
                }
            },
            '/download/<file_id>': {
                'method': 'GET',
                'description': 'Download a generated file by ID',
                'parameters': {
                    'file_id': 'File identifier returned from /execute'
                },
                'response': 'File download or error message'
            },
            '/status': {
                'method': 'GET',
                'description': 'Get comprehensive system status',
                'response': 'system health and statistics'
            }
        },
        'features': [
            'DuckDuckGo web search with 10 results per query',
            'Advanced psychological emotion classification',
            'DistilBERT-emotion integration with fallback',
            'Percentage-based emotion analysis',
            'Psychological pattern recognition',
            'Context-aware classification',
            'Priority hierarchy: emojis > repetition > punctuation > length'
        ]
    })

# Python execution endpoint
@app.route('/execute', methods=['POST'])
def execute_python():
    """Execute Python code safely and return results."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        code = data.get('code', '')
        if not code:
            return jsonify({'error': 'No code provided'}), 400

        # STRATEGY: Use Docker Sandbox if available (Secure), else Fallback (Legacy)
        if sandbox and sandbox.docker_available:
            logger.info("🐳 Executing code in Docker Sandbox")
            return jsonify(sandbox.execute_code(code))
        
        logger.warning("⚠️ Docker not active - Falling back to UNSAFE local execution")
        
        # Security: Basic code validation
        forbidden = ['os', 'subprocess', 'sys', 'importlib', '__import__']
        
        # Simple token-based check to avoid false positives like "cost" containing "os"
        import re
        for mod in forbidden:
            # Check for "import os", "from os", or usage like "os."
            patterns = [
                rf'\bimport\s+{mod}\b',
                rf'\bfrom\s+{mod}\b',
                rf'\b{mod}\.'  # usage like os.system
            ]
            for pattern in patterns:
                if re.search(pattern, code):
                    return jsonify({'error': f'Import or usage of "{mod}" is not allowed for security reasons'}), 400
        
        # Create a safe execution environment
        safe_globals = {
            '__builtins__': {
                'print': print,
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'set': set,
                'range': range,
                'enumerate': enumerate,
                'zip': zip,
                'map': map,
                'filter': filter,
                'sum': sum,
                'min': min,
                'max': max,
                'abs': abs,
                'round': round,
                'sorted': sorted,
                'reversed': reversed,
                'any': any,
                'all': all,
                'bool': bool,
                'type': type,
                'isinstance': isinstance,
                'help': help,
                '__import__': __import__,  # Required for libraries to work
            }
        }
        
        # Create temp directory for file generation (on-demand)
        temp_dir_container = {'dir': None}
        
        # Add file generation capability - always available
        def save_file(filename, content):
            """Save content to a file. Creates temp directory on first use."""
            if temp_dir_container['dir'] is None:
                temp_dir_container['dir'] = tempfile.mkdtemp()
            filepath = os.path.join(temp_dir_container['dir'], filename)
            
            # Handle different content types
            if hasattr(content, 'savefig'):  # matplotlib figure
                content.savefig(filepath)
            elif isinstance(content, bytes):
                with open(filepath, 'wb') as f:
                    f.write(content)
            else:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(str(content))
            return filepath
        
        safe_globals['save_file'] = save_file
        temp_dir = temp_dir_container  # Reference for cleanup
        
        # Capture output
        output_buffer = StringIO()
        result = None
        error = None
        
        try:
            # Capture stdout
            with contextlib.redirect_stdout(output_buffer):
                # Execute the code
                exec(code, safe_globals)
                
                # Try to get the last expression value
                try:
                    # If the last line is an expression, evaluate it
                    lines = code.strip().split('\n')
                    last_line = lines[-1].strip()
                    if last_line and not last_line.startswith((' ', '\t')) and '=' not in last_line:
                        result = eval(last_line, safe_globals)
                except:
                    pass
                    
        except Exception as e:
            error = str(e)
        
        # Get captured output
        captured_output = output_buffer.getvalue()
        
        # Collect generated files
        files = []
        if temp_dir['dir'] and os.path.exists(temp_dir['dir']):
            import base64
            for filename in os.listdir(temp_dir['dir']):
                filepath = os.path.join(temp_dir['dir'], filename)
                if os.path.isfile(filepath):
                    try:
                        # Try reading as text first
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                            is_binary = False
                    except UnicodeDecodeError:
                        # Fallback to binary/base64
                        with open(filepath, 'rb') as f:
                            content = base64.b64encode(f.read()).decode('utf-8')
                            is_binary = True
                            
                    files.append({
                        'filename': filename,
                        'content': content,
                        'is_binary': is_binary,
                        'size': os.path.getsize(filepath)
                    })
        
        response = {
            'success': error is None,
            'output': captured_output,
            'result': str(result) if result is not None else None,
            'error': error,
            'files': files if files else None
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': f'Execution failed: {str(e)}'}), 500

# File download endpoint
@app.route('/download/<file_id>')
def download_file(file_id):
    """Download a generated file by ID."""
    try:
        # In a real implementation, you'd store files with their IDs
        # For now, return an error
        _ = file_id  # Use the parameter to avoid linting error
        return jsonify({'error': 'File download not implemented yet'}), 501
    except Exception as e:
        return jsonify({'error': f'Download failed: {str(e)}'}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    _ = error  # Use the parameter to avoid linting error
    return jsonify({
        'error': 'Endpoint not found',
        'available_endpoints': ['/search', '/classify', '/execute', '/download', '/status', '/test', '/health', '/api/docs'],
        'suggestion': 'Check /api/docs for API documentation'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    _ = error  # Use the parameter to avoid linting error
    update_system_stats('error')
    return jsonify({
        'error': 'Internal server error',
        'suggestion': 'Check server logs for details'
    }), 500

# Startup function
def startup():
    """Initialize the application."""
    logger.info("🚀 Starting AI Search Engine with Emotion Classification...")
    
    # Start background model loading
    if classify_query:
        threading.Thread(target=load_emotion_model, daemon=True).start()
    else:
        logger.warning("⚠️ Emotion classifier not available")
    
    if not search_function:
        logger.warning("⚠️ Search engine not available")
    
    logger.info("📋 Available endpoints:")
    logger.info("   GET /search?q=<query> - Search DuckDuckGo")
    logger.info("   GET /classify?text=<text> - Analyze emotion/psychology")
    logger.info("   POST /execute - Execute Python code")
    logger.info("   GET /download/<file_id> - Download generated files")
    logger.info("   GET /status - System status")
    logger.info("   GET /health - Health check")
    logger.info("   GET /test - Web UI")
    logger.info("   GET /api/docs - API documentation")
    
    logger.info("🌐 Starting Flask server on http://0.0.0.0:8000 (Docker/Koyeb ready)")

if __name__ == '__main__':
    startup()
    
    # Run on 0.0.0.0 for Docker/Koyeb deployment
    # Use PORT environment variable if available (Koyeb/Heroku standard), default to 8000
    port = int(os.environ.get('PORT', 8000))
    logger.info(f"🚀 Starting server on port {port}")
    
    try:
        app.run(
            host='0.0.0.0', 
            port=port,
            debug=False,
            threaded=True,
            use_reloader=False  # Disable reloader to prevent double loading
        )
    except KeyboardInterrupt:
        logger.info("\n👋 Shutting down gracefully...")
    except Exception as e:
        logger.error(f"❌ Server error: {e}")
        sys.exit(1)
