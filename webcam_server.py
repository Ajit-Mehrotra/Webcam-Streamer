#!/usr/bin/env python3
import cv2
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
import time

camera = None
camera_lock = threading.Lock()

class StreamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/stream.mjpg':
            self.send_response(200)
            self.send_header('Content-type', 'multipart/x-mixed-replace; boundary=--jpgboundary')
            self.end_headers()
            
            print(f"Client connected from {self.client_address}")
            
            try:
                while True:
                    with camera_lock:
                        if camera is None or not camera.isOpened():
                            break
                        ret, frame = camera.read()
                    
                    if not ret:
                        print("Failed to read frame")
                        break
                    
                    # Encode frame as JPEG
                    ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if not ret:
                        continue
                    
                    # Send the frame
                    self.wfile.write(b"--jpgboundary\r\n")
                    self.send_header('Content-type', 'image/jpeg')
                    self.send_header('Content-length', str(len(jpeg)))
                    self.end_headers()
                    self.wfile.write(jpeg.tobytes())
                    self.wfile.write(b"\r\n")
                    
                    # ~30 fps
                    time.sleep(0.033)  
                    
            except Exception as e:
                print(f"Error streaming: {e}")
            finally:
                print(f"Client disconnected from {self.client_address}")
        
        elif self.path == '/':
            # Simple test page
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            html = '''
            <html>
            <head><title>Webcam Stream</title></head>
            <body>
            <h1>Webcam Stream</h1>
            <img src="/stream.mjpg" width="1280" height="720">
            </body>
            </html>
            '''
            self.wfile.write(html.encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        # Suppress regular request logs
        pass

def main():
    global camera
    
    print("Opening webcam...")
    camera = cv2.VideoCapture(0)
    
    if not camera.isOpened():
        print("ERROR: Could not open webcam")
        return
    
    # Set camera properties
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    camera.set(cv2.CAP_PROP_FPS, 30)
    
    print("Webcam opened successfully")
    print("Starting HTTP server on port 8080...")
    print("Stream URL: http://192.168.1.53:8080/stream.mjpg")
    print("Test page: http://192.168.1.53:8080/")
    print("Press Ctrl+C to stop")
    
    server = HTTPServer(('0.0.0.0', 8080), StreamHandler)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        with camera_lock:
            if camera:
                camera.release()
        server.shutdown()
        print("Server stopped")

if __name__ == '__main__':
    main()