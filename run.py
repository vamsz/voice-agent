import subprocess
import sys
import time

print("Runner started")
with open("server2.log", "w", buffering=1) as f:
    f.write("Starting runner...\n")
    try:
        # Check imports first
        f.write("Checking debug.py...\n")
        subprocess.run([sys.executable, "debug.py"], stdout=f, stderr=f, check=False)
        
        # Start server
        f.write("Starting uvicorn...\n")
        cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
        f.write(f"Command: {cmd}\n")
        proc = subprocess.Popen(cmd, stdout=f, stderr=f)
        f.write(f"Server started with PID {proc.pid}\n")
        
        # Monitor for a few seconds then exit runner (server keeps running detached? No, if runner dies, server dies usually)
        # We need to keep running.
        while True:
            ret = proc.poll()
            if ret is not None:
                f.write(f"Server exited with code {ret}\n")
                break
            time.sleep(1)
            
    except Exception as e:
        f.write(f"Runner Error: {e}\n")
print("Runner finished")
