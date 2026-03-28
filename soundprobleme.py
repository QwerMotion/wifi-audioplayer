import soundcard as sc
import numpy as np
from flask import Flask
from flask_sock import Sock
import socket
import qrcode

app = Flask(__name__)
sock = Sock(app)

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
        <head>
            <title>PC Audio Stream</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body { font-family: sans-serif; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; background: #222; color: #fff; margin: 0; }
                button { padding: 15px 30px; font-size: 18px; border-radius: 8px; border: none; background: #4CAF50; color: white; cursor: pointer; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
                button:disabled { background: #555; cursor: default; }
                p { text-align: center; max-width: 80%; }
            </style>
        </head>
        <body>
            <h1>Stream audio</h1>
            <p>Press button to start streaming</p>
            <button id="startBtn">start</button>

            <script>
                let audioCtx;
                let ws;
                let nextTime = 0;

                document.getElementById('startBtn').addEventListener('click', function() {
                    if (audioCtx) return; // Verhindert mehrfaches Starten

                    // Web Audio API initialisieren
                    audioCtx = new (window.AudioContext || window.webkitAudioContext)({sampleRate: 44100});
                    
                    // WebSocket Verbindung aufbauen
                    ws = new WebSocket('ws://' + location.host + '/audio');
                    ws.binaryType = 'arraybuffer';

                    ws.onopen = () => {
                        document.getElementById('startBtn').innerText = "Connected and playing";
                        document.getElementById('startBtn').disabled = true;
                    };

                    ws.onmessage = function(event) {
                        const float32Data = new Float32Array(event.data);
                        const frameCount = float32Data.length / 2;
                        
                        const buffer = audioCtx.createBuffer(2, frameCount, 44100);
                        const left = buffer.getChannelData(0);
                        const right = buffer.getChannelData(1);

                        for (let i = 0; i < frameCount; i++) {
                            left[i] = float32Data[i * 2];
                            right[i] = float32Data[i * 2 + 1];
                        }

                        const source = audioCtx.createBufferSource();
                        source.buffer = buffer;
                        source.connect(audioCtx.destination);

                        const currentTime = audioCtx.currentTime;
                        
                        if (nextTime < currentTime || nextTime > currentTime + 0.3) {
                            nextTime = currentTime + 0.05;
                        }

                        source.start(nextTime);
                        nextTime += buffer.duration;
                    };

                    ws.onclose = () => {
                        document.getElementById('startBtn').innerText = "Disconnected, retry it.";
                    };
                });
            </script>
        </body>
    </html>
    '''

@sock.route('/audio')
def audio_stream(ws):
    speaker = sc.default_speaker()
    mic = sc.get_microphone(id=str(speaker.name), include_loopback=True)
    
    with mic.recorder(samplerate=44100) as recorder:
        while True:
            data = recorder.record(numframes=1024)
            try:
                ws.send(data.tobytes())
            except Exception:
                break

if __name__ == '__main__':
    ip_address = get_local_ip()
    stream_url = f"http://{ip_address}:5000"
    
    print("="*50)
    print("Audio-Server started!")
    print("Scan this qr code:")
    print("="*50)
    
    # QR-Code generieren und in der Konsole ausgeben
    qr = qrcode.QRCode(version=1, border=2)
    qr.add_data(stream_url)
    qr.make(fit=True)
    
    # print_ascii gibt den QR-Code mit Textbausteinen im Terminal aus
    qr.print_ascii()
    
    print("="*50)
    print(f"or enter manually...: {stream_url}")
    print("="*50)
    
    app.run(host='0.0.0.0', port=5000)
