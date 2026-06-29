import threading
import time
from game.roles import RoleManager
from game.phase import PhaseController

class SandboxRoom:
    def __init__(self):
        # Khởi tạo trạng thái theo thiết kế [1, 4]
        self.players = {}        
        self.center_cards = []   
        self.phase = "LOBBY"     
        self.host_id = None      
        self.logs = []
        
        # Thêm các trường hỗ trợ voting và kết quả game
        self.votes = {}            # voter_session_id -> target_session_id
        self.voting_results = {}   # Thông tin phiếu bầu và người chơi bị loại
        self.winner = None         # Phe thắng cuộc: "Villagers", "Werewolves", hoặc "Tanner"
        self.action_results = {}   # Kết quả hành động ban đêm (session_id -> dict)

    def add_player(self, session_id, username):
        """Thêm người chơi mới vào RAM storage [1, 5]"""
        if session_id not in self.players:
            self.players[session_id] = {
                "username": username,
                "original_role": None,
                "current_role": None,
                "status": "Waiting"
            }
            if len(self.players) == 1:
                self.host_id = session_id

    def start_game(self, emit_func):
        """Logic chia bài và chuyển trạng thái [4, 6]"""
        player_count = len(self.players)
        print(f"3. Room Logic: Bắt đầu chia bài cho {player_count} người chơi.")
        
        # KIỂM TRA ĐIỀU KIỆN (Thoát sớm nếu không đủ người)
        if player_count < 5:
            return False, "Cần tối thiểu 5 người chơi!"

        # Reset game variables
        self.votes = {}
        self.voting_results = {}
        self.winner = None
        self.logs = []
        self.action_results = {}

        # 1. Lấy và xáo bài [6]
        deck = RoleManager.get_roles(player_count)
        
        # 2. Chia 3 lá ở giữa
        self.center_cards = [deck.pop(), deck.pop(), deck.pop()]
        
        # 3. Chia bài cho từng người chơi
        for session_id in self.players:
            role = deck.pop()
            self.players[session_id]["original_role"] = role
            self.players[session_id]["current_role"] = role
            self.players[session_id]["status"] = "Playing"
        
        # 4. Chuyển sang chu kỳ ban đêm [2]
        self.phase = "NIGHT_START" 
        print(f"   -> Đã chuyển sang phase: {self.phase}")
        
        # Khởi chạy luồng đếm ngược ban đêm 
        threading.Thread(target=self.run_night_cycle, args=(emit_func,)).start()
        return True, "Trò chơi bắt đầu!"

    # Các phase yêu cầu người chơi PHẢI thực hiện hành động thủ công
    ACTIVE_ACTION_PHASES = {"SEER", "APPRENTICE_SEER", "ROBBER", "TROUBLEMAKER", "DRUNK"}
    # Timeout tối đa (giây) chờ người chơi thực hiện hành động
    ACTION_TIMEOUT = 120

    def _has_role_in_game(self, role_name):
        """Kiểm tra xem có người chơi nào giữ vai diễn này không"""
        return any(p["original_role"] == role_name for p in self.players.values())

    def _is_lone_wolf(self):
        """Kiểm tra xem Sói có phải là Sói đơn độc không (chỉ 1 con sói)"""
        wolf_count = sum(1 for p in self.players.values() if p["original_role"] == "Sói")
        return wolf_count == 1

    def _all_active_players_done(self, role_name):
        """Kiểm tra tất cả người chơi có vai diễn đã hoàn thành hành động chưa"""
        for p in self.players.values():
            if p["original_role"] == role_name and p["status"] == "Acting":
                return False
        return True

    def run_night_cycle(self, emit_func):
        """Điều phối các phase ban đêm tự động theo State Machine [3]"""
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

        while self.phase != "DAY":
            self.handle_phase_start_events()
            emit_func()

            role_name = PHASE_TO_ROLE.get(self.phase)

            # Xác định xem phase này có cần chờ hành động thủ công không
            needs_manual_action = False
            if self.phase in self.ACTIVE_ACTION_PHASES and role_name and self._has_role_in_game(role_name):
                needs_manual_action = True
            elif self.phase == "WEREWOLF" and self._has_role_in_game("Sói") and self._is_lone_wolf():
                # Sói đơn độc cũng cần chọn bài ở giữa thủ công
                needs_manual_action = True

            if needs_manual_action:
                # Chờ người chơi hoàn thành hành động (tối đa ACTION_TIMEOUT giây)
                elapsed = 0
                poll_interval = 0.5
                while elapsed < self.ACTION_TIMEOUT:
                    if self._all_active_players_done(role_name):
                        break
                    time.sleep(poll_interval)
                    elapsed += poll_interval
                # Cho thêm 3 giây để người chơi đọc kết quả hành động
                time.sleep(3)
            elif role_name and self._has_role_in_game(role_name):
                # Phase tự động CÓ vai trong game (nhiều sói, sói con, chị em, mất ngủ)
                # → 8 giây để đọc thông tin được hiển thị
                time.sleep(8)
            else:
                # Vai này KHÔNG có trong game nhưng VẪN cần gọi để che giấu thông tin
                # → 10 giây để giả lập thời gian hành động thực tế, tránh lộ thông tin qua timing
                time.sleep(10)

            self.phase = PhaseController.get_next_phase(self.phase)

        # Khi chuyển sang DAY, tất cả mọi người được đổi trạng thái
        for p in self.players.values():
            p["status"] = "Discussing"
        emit_func()

    def handle_phase_start_events(self):
        """Tự động xử lý các sự kiện ban đêm khi bắt đầu một phase mới"""
        expected_role = None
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
        
        expected_role = PHASE_TO_ROLE.get(self.phase)
        for sid, p in self.players.items():
            if p["original_role"] == expected_role:
                p["status"] = "Acting"
            else:
                p["status"] = "Sleeping"

        # 1. WEREWOLF
        if self.phase == "WEREWOLF":
            wolf_sids = [sid for sid, p in self.players.items() if p["original_role"] == "Sói"]
            wolf_names = [self.players[wsid]["username"] for wsid in wolf_sids]
            
            for sid in wolf_sids:
                if len(wolf_sids) > 1:
                    self.action_results[sid] = {
                        "message": f"Ma Sói đồng bọn gồm: {', '.join(wolf_names)}",
                        "revealed": {wsid: "Sói" for wsid in wolf_sids}
                    }
                else:
                    self.action_results[sid] = {
                        "message": "Bạn là Ma Sói đơn độc. Hãy chọn 1 lá bài ở giữa để xem.",
                        "lone_wolf": True
                    }

        # 2. MINION
        elif self.phase == "MINION":
            minion_sids = [sid for sid, p in self.players.items() if p["original_role"] == "Sói con"]
            wolf_sids = [sid for sid, p in self.players.items() if p["original_role"] == "Sói"]
            wolf_names = [self.players[wsid]["username"] for wsid in wolf_sids]
            
            for sid in minion_sids:
                if wolf_sids:
                    self.action_results[sid] = {
                        "message": f"Danh sách Ma Sói gồm: {', '.join(wolf_names)}",
                        "revealed": {wsid: "Sói" for wsid in wolf_sids}
                    }
                else:
                    self.action_results[sid] = {
                        "message": "Không có Ma Sói nào trong trò chơi này."
                    }

        # 3. MASONS
        elif self.phase == "MASONS":
            mason_sids = [sid for sid, p in self.players.items() if p["original_role"] == "Chị em"]
            mason_names = [self.players[msid]["username"] for msid in mason_sids]
            
            for sid in mason_sids:
                self.action_results[sid] = {
                    "message": f"Chị em đồng bọn gồm: {', '.join(mason_names)}",
                    "revealed": {msid: "Chị em" for msid in mason_sids}
                }

        # 4. INSOMNIAC
        elif self.phase == "INSOMNIAC":
            insomniac_sids = [sid for sid, p in self.players.items() if p["original_role"] == "Kẻ mất ngủ"]
            for sid in insomniac_sids:
                current_role = self.players[sid]["current_role"]
                self.action_results[sid] = {
                    "message": f"Bạn tỉnh dậy và thấy lá bài hiện tại của mình là: {current_role}",
                    "revealed": {"self": current_role}
                }

    def get_state(self):
        """Trả về dữ liệu thô (unfiltered) của game state"""
        return {
            "players": self.players,
            "phase": self.phase,
            "host_id": self.host_id,
            "center_cards": self.center_cards,
            "logs": self.logs,
            "votes": self.votes,
            "winner": self.winner,
            "voting_results": self.voting_results
        }

    def get_state_for_player(self, target_session_id):
        """Trả về dữ liệu đã được lọc bảo mật cho từng người chơi"""
        players_clean = {}
        for sid, p in self.players.items():
            # Chỉ hiển thị role gốc và role hiện tại của chính mình
            # Hoặc hiển thị toàn bộ khi ở phase REVEAL
            is_self_or_reveal = (sid == target_session_id or self.phase == "REVEAL")
            players_clean[sid] = {
                "username": p["username"],
                "status": p["status"],
                "original_role": p["original_role"] if is_self_or_reveal else None,
                "current_role": p["current_role"] if is_self_or_reveal else None
            }
        
        return {
            "players": players_clean,
            "phase": self.phase,
            "host_id": self.host_id,
            "center_cards": self.center_cards if self.phase == "REVEAL" else ["?", "?", "?"],
            "logs": self.logs if self.phase == "REVEAL" else [],
            "votes": self.votes if self.phase == "REVEAL" else {},
            "winner": self.winner if self.phase == "REVEAL" else None,
            "voting_results": self.voting_results if self.phase == "REVEAL" else {},
            "action_result": self.action_results.get(target_session_id, None)
        }
    
    def remove_player(self, session_id):
        # Tất cả các dòng dưới đây phải được thụt vào 4 dấu cách (1 tab)
        if session_id in self.players:
            del self.players[session_id]
            
            # Nếu người xóa là Host, cần gán Host cho người khác
            if session_id == self.host_id:
                self.host_id = next(iter(self.players), None)

    def submit_vote(self, voter_sid, target_sid):
        """Ghi nhận lượt vote của một người chơi"""
        if self.phase != "DAY":
            return False, "Không phải thời gian bỏ phiếu!"
            
        self.votes[voter_sid] = target_sid
        self.players[voter_sid]["status"] = "Voted"
        
        # Nếu tất cả người chơi đã vote xong, tiến hành tính toán kết quả
        active_players = list(self.players.keys())
        if len(self.votes) == len(active_players):
            self.resolve_voting()
            
        return True, "Bỏ phiếu thành công!"

    def resolve_voting(self):
        """Tính toán kết quả bỏ phiếu và phân định thắng thua"""
        # 1. Đếm phiếu bầu cho từng người chơi
        vote_counts = {}
        for target_sid in self.votes.values():
            vote_counts[target_sid] = vote_counts.get(target_sid, 0) + 1

        # 2. Tìm số phiếu cao nhất
        max_votes = max(vote_counts.values()) if vote_counts else 0

        # Những người bị vote nhiều nhất (phải có ít nhất 2 phiếu để bị treo cổ)
        killed_sids = []
        if max_votes >= 2:
            killed_sids = [sid for sid, count in vote_counts.items() if count == max_votes]

        # 3. Xử lý Thợ săn
        new_deaths = []
        for sid in killed_sids:
            p = self.players.get(sid)
            if p and p["current_role"] == "Thợ săn":
                hunter_target = self.votes.get(sid)
                if hunter_target and hunter_target not in killed_sids:
                    new_deaths.append(hunter_target)
                    self.logs.append(
                        f"Thợ săn {p['username']} bị vote treo cổ và đã bắn chết "
                        f"{self.players[hunter_target]['username']}."
                    )
        killed_sids.extend(new_deaths)

        # Ghi log kết quả treo cổ
        killed_usernames = [self.players[sid]["username"] for sid in killed_sids]
        if killed_sids:
            self.logs.append(f"Kết quả bầu chọn: Treo cổ {', '.join(killed_usernames)}.")
        else:
            self.logs.append("Kết quả bầu chọn: Không có ai bị treo cổ.")

        # 4. Xác định vai diễn hiện tại
        roles_in_play = {sid: p["current_role"] for sid, p in self.players.items()}
        werewolves_in_play = [sid for sid, role in roles_in_play.items() if role in ["Sói", "Sói con"]]

        # 5. Phân định thắng thua với lý do chi tiết
        winners = []
        reasons = []

        # --- Tanner ---
        tanner_died = False
        for sid in killed_sids:
            if roles_in_play.get(sid) == "Tanner":
                tanner_died = True
                tanner_name = self.players[sid]["username"]
        if tanner_died:
            winners.append("Tanner")
            reasons.append(
                f"🃏 Tanner ({tanner_name}) đã đạt mục tiêu bí ẩn của mình — bị treo cổ đúng như ý muốn!"
            )

        # --- Sói / Dân làng ---
        werewolf_died = any(roles_in_play.get(sid) in ["Sói", "Sói con"] for sid in killed_sids)

        if werewolves_in_play:
            wolf_names = [self.players[sid]["username"] for sid in werewolves_in_play]
            if werewolf_died:
                hanged_wolves = [
                    self.players[sid]["username"]
                    for sid in killed_sids
                    if roles_in_play.get(sid) in ["Sói", "Sói con"]
                ]
                winners.append("Dân làng")
                reasons.append(
                    f"🌞 Dân làng thắng vì đã treo cổ được Ma Sói: {', '.join(hanged_wolves)}!"
                )
            else:
                survivors = [n for n in wolf_names]
                if killed_sids:
                    hanged_innocents = [
                        self.players[sid]["username"]
                        for sid in killed_sids
                        if roles_in_play.get(sid) not in ["Sói", "Sói con"]
                    ]
                    if hanged_innocents:
                        reasons.append(
                            f"🐺 Ma Sói thắng vì dân làng đã treo nhầm: {', '.join(hanged_innocents)} "
                            f"(không phải Ma Sói). Ma Sói sống sót: {', '.join(survivors)}."
                        )
                    else:
                        reasons.append(f"🐺 Ma Sói thắng. Ma Sói sống sót: {', '.join(survivors)}.")
                else:
                    reasons.append(
                        f"🐺 Ma Sói thắng vì không ai bị treo cổ trong khi vẫn còn Ma Sói: {', '.join(survivors)}."
                    )
                winners.append("Ma Sói")
        else:
            # Không có sói trong game (sói nằm ở center)
            if not killed_sids:
                winners.append("Dân làng")
                reasons.append(
                    "🌞 Dân làng thắng! Không có Ma Sói nào trong game và không ai bị treo cổ — đúng quyết định!"
                )
            else:
                winners.append("Ma Sói")
                reasons.append(
                    f"🐺 Ma Sói thắng! Tất cả Ma Sói đều nằm ở trung tâm, "
                    f"nhưng dân làng lại treo cổ nhau: {', '.join(killed_usernames)}."
                )

        # Ghi nhận kết quả
        self.winner = " & ".join(winners) if winners else "Không có ai thắng"
        win_reason = " | ".join(reasons) if reasons else "Trò chơi kết thúc mà không rõ người thắng."

        # Lưu kết quả bầu chọn
        self.voting_results = {
            "vote_counts": {self.players[sid]["username"]: count for sid, count in vote_counts.items()},
            "killed": killed_usernames,
            "win_reason": win_reason
        }

        # Chuyển sang phase REVEAL để lật bài
        self.phase = "REVEAL"
        for p in self.players.values():
            p["status"] = "Finished"