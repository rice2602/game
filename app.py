import os
import sys
import uuid
import urllib.request
import urllib.parse

# Đảm bảo console có thể in tiếng Việt trên Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from flask import Flask, render_template, request, Response

from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("WEREWOLF_SECRET_KEY", "werewolf_secret_key")
socketio = SocketIO(app, cors_allowed_origins="*")

# Lưu trữ game state duy nhất trong RAM [1]
from game.room import SandboxRoom

game_room = SandboxRoom()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/tts")
def tts_proxy():
    """Proxy Google Translate TTS để tránh CORS và lấy giọng đọc tiếng Việt chuẩn"""
    text = request.args.get("text", "")
    if not text:
        return Response(status=204)
    
    try:
        encoded = urllib.parse.quote(text)
        url = (
            f"https://translate.google.com/translate_tts"
            f"?ie=UTF-8&client=tw-ob&tl=vi&q={encoded}"
        )
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Referer": "https://translate.google.com/",
        }
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            audio_data = resp.read()
        return Response(audio_data, mimetype="audio/mpeg")
    except Exception as e:
        print(f"[TTS Proxy Error] {e}")
        return Response(status=502)


@socketio.on("connect")
def handle_connect():
    # Logic tạo session_id nếu chưa có sẽ xử lý ở Client [4]
    print("Một người chơi đã kết nối")


# Biến phụ trợ để ánh xạ socket id sang session_id của game
socket_to_session = {}


def broadcast_state(*args, **kwargs):
    for socket_sid, session_id in list(socket_to_session.items()):
        state = game_room.get_state_for_player(session_id)
        socketio.emit('sync_state', state, to=socket_sid)


@socketio.on('start_game')
def handle_start(data):
    # Dòng này PHẢI HIỆN ở Terminal nếu nút được bấm đúng
    print("\n>>> SERVER ĐÃ NHẬN TÍN HIỆU START_GAME <<<")
    
    sid = data.get('session_id')
    print(f"SID gửi lên: {sid}")
    print(f"Host hiện tại của Room: {game_room.host_id}")

    if sid == game_room.host_id:
        print("Quyền hạn: HỢP LỆ (Là Host)")
        success, message = game_room.start_game(broadcast_state)
        if success:
            print("Trạng thái: CHIA BÀI THÀNH CÔNG. Đang gửi sync_state...")
            broadcast_state()
        else:
            print(f"Trạng thái: THẤT BẠI. Lý do: {message}")
    else:
        print("Quyền hạn: TỪ CHỐI (Không phải Host)")

@socketio.on('join')
def on_join(data):
    session_id = data.get('session_id')
    username = data.get('username')
    socket_to_session[request.sid] = session_id # Lưu ánh xạ
    game_room.add_player(session_id, username)
    broadcast_state()

@socketio.on('disconnect')
def handle_disconnect():
    # Tìm session_id tương ứng với socket vừa ngắt kết nối
    session_id = socket_to_session.get(request.sid)
    if session_id:
        del socket_to_session[request.sid]
        # Chỉ xóa người chơi nếu không còn socket connection nào khác của session_id này
        if session_id not in socket_to_session.values():
            game_room.remove_player(session_id)
            # Gửi cập nhật cho các người chơi còn lại
            broadcast_state()


@socketio.on('submit_action')
def handle_submit_action(data):
    session_id = data.get('session_id')
    action_type = data.get('action_type')
    targets = data.get('targets', [])
    
    # Ánh xạ từ phase sang vai diễn
    PHASE_TO_ROLE = {
        "WEREWOLF": "Sói",
        "MINION": "Sói con",
        "SEER": "Tiên tri",
        "APPRENTICE_SEER": "Tiên tri tập sự",
        "MASONS": "Chị em",
        "ROBBER": "Kẻ cướp",
        "TROUBLEMAKER": "Kẻ gây rối",
        "DRUNK": "Say rượu",
        "INSOMNIAC": "Kẻ mất ngủ"
    }
    
    expected_role = PHASE_TO_ROLE.get(game_room.phase)
    player = game_room.players.get(session_id)
    
    # Kiểm tra tính hợp lệ
    if not player or player["original_role"] != expected_role:
        return
        
    from game.engine import NightActionEngine
    success, result = NightActionEngine.process_action(game_room, session_id, action_type, targets)
    if success:
        game_room.action_results[session_id] = result
        player["status"] = "Ready"
        broadcast_state()
    else:
        # Gửi thông báo lỗi riêng cho player
        emit('action_error', {"message": result})


@socketio.on('submit_vote')
def handle_submit_vote(data):
    session_id = data.get('session_id')
    target_sid = data.get('target_sid')
    
    success, message = game_room.submit_vote(session_id, target_sid)
    if success:
        broadcast_state()
    else:
        emit('vote_error', {"message": message})


if __name__ == "__main__":
    socketio.run(app, debug=True, allow_unsafe_werkzeug=True)
