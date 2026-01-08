import subprocess
import logging
import os
import json
import time
import tempfile
import threading
from datetime import datetime, timedelta

logger = logging.getLogger('SandboxManager')

class DockerSandbox:
    def __init__(self, image_name="search_bubble_sandbox", container_name="sb_exec"):
        self.image_name = image_name
        self.container_name = container_name
        self.last_activity = datetime.now()
        self.docker_available = self._check_docker()
        
        # Start maintenance thread
        if self.docker_available:
            self._start_maintenance_thread()

    def _check_docker(self):
        try:
            # Check if Docker daemon is actually running/accessible
            subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("⚠️ Docker Daemon not reachable. Sandbox execution will fallback.")
            return False

    def build_image(self):
        if not self.docker_available: return False
        try:
            logger.info("🔨 Building sandbox image...")
            subprocess.run(
                ["docker", "build", "-t", self.image_name, "-f", "Dockerfile.sandbox", "."], 
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to build sandbox image: {e.stderr.decode()}")
            return False

    def ensure_container(self):
        """Ensures the sandbox container is running with restricted limits."""
        if not self.docker_available: return False
        
        self.last_activity = datetime.now()
        
        # Check if running
        try:
            res = subprocess.run(
                ["docker", "inspect", "-f", "{{.State.Running}}", self.container_name],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            if res.returncode == 0 and "true" in res.stdout.strip().lower():
                return True # Already running
        except:
            pass
            
        # Remove if exists but stopped
        subprocess.run(["docker", "rm", "-f", self.container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # Start new container
        logger.info("🚀 Starting new sandbox container...")
        try:
            cmd = [
                "docker", "run", "-d",
                "--name", self.container_name,
                "--network", "none",       # No networking
                "--cpus", "0.25",          # CPU limit
                "--memory", "512m",        # Memory limit
                "--pids-limit", "100",     # Prevent fork bombs
                self.image_name
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to start sandbox: {e}")
            return False

    def execute_code(self, code):
        if not self.docker_available:
            return {"error": "Docker is not available on the server. Please install Docker."}
            
        self.ensure_container()
        self.last_activity = datetime.now()
        
        # Prepare execution wrapper
        # We wrap the user code to capture output securely
        wrapper_script = f"""
import sys
import io
import contextlib
import base64
import os
import json

# Setup output capture
stdout_capture = io.StringIO()
stderr_capture = io.StringIO()

files_generated = []

def save_file(filename, content):
    filepath = f"/tmp/{{filename}}"
    mode = 'wb' if isinstance(content, bytes) else 'w'
    encoding = None if isinstance(content, bytes) else 'utf-8'
    with open(filepath, mode, encoding=encoding) as f:
        f.write(content)
    
    # Read back properly for JSON return
    with open(filepath, 'rb') as f:
        data = f.read()
        b64_content = base64.b64encode(data).decode('utf-8')
        
    files_generated.append({{
        'filename': filename,
        'content_b64': b64_content,
        'size': len(data)
    }})
    return filename

# Add safe globals
safe_globals = {{
    'save_file': save_file,
    'print': print,
    'len': len,
    'range': range,
    '__import__': __import__
}}

try:
    with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stderr_capture):
        exec({json.dumps(code)}, safe_globals)
    success = True
    error = None
except Exception as e:
    success = False
    error = str(e)

result = {{
    'success': success,
    'output': stdout_capture.getvalue(),
    'error': error or stderr_capture.getvalue(),
    'files': files_generated
}}

print("---JSON_START---")
print(json.dumps(result))
print("---JSON_END---")
"""
        
        # Create temp file on host
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(wrapper_script)
            host_path = f.name
            
        try:
            # Copy script to container
            container_path = "/tmp/exec_script.py"
            subprocess.run(
                ["docker", "cp", host_path, f"{self.container_name}:{container_path}"],
                check=True
            )
            
            # Execute
            # Timeout set strictly to 30s as per security requirement "cant misuse"
            res = subprocess.run(
                ["docker", "exec", self.container_name, "python", container_path],
                timeout=30,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Parse Output
            output = res.stdout
            if "---JSON_START---" in output:
                json_str = output.split("---JSON_START---")[1].split("---JSON_END---")[0]
                result = json.loads(json_str)
                
                # Transform file content for our UI compatibility
                # (UI expects raw content for text, we sent b64. index.py handles this transformation usually)
                # But here we standardizing on robust base64
                return result
            else:
                return {
                    "success": False,
                    "output": output,
                    "error": res.stderr or "Execution failed to return structured data",
                    "files": []
                }
                
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Execution timed out (30s limit)", "output": ""}
        except Exception as e:
            return {"success": False, "error": f"Internal Sandbox Error: {str(e)}", "output": ""}
        finally:
            os.remove(host_path)

    def _start_maintenance_thread(self):
        """Monitors and kills container after 24h inactivity."""
        def monitor():
            while True:
                time.sleep(3600)  # Check every hour
                elapsed = datetime.now() - self.last_activity
                if elapsed > timedelta(hours=24):
                    logger.info("🧹 Sandbox inactive for 24h. Cleaning up...")
                    subprocess.run(["docker", "rm", "-f", self.container_name])
                    
        t = threading.Thread(target=monitor, daemon=True)
        t.start()
