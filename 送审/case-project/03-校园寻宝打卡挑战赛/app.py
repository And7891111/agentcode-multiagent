import argparse
import json
import os
import re
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
RUNTIME_FILE = os.path.join(BASE_DIR, "runtime.json")
DEFAULT_PORT = 3138
HOST = "127.0.0.1"
ADMIN_TOKEN = "admin123"
LOCK = threading.RLock()


def now_iso():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def default_data():
    routes = [
        {"id": "r1", "name": "新手线", "difficulty": "简单", "estimated_minutes": 40, "base_score": 100,
         "description": "适合初次参赛的队伍，轻松熟悉校园。"},
        {"id": "r2", "name": "进阶线", "difficulty": "中等", "estimated_minutes": 60, "base_score": 150,
         "description": "覆盖校园主要地标，考验团队协作。"},
        {"id": "r3", "name": "隐藏线", "difficulty": "困难", "estimated_minutes": 80, "base_score": 200,
         "description": "隐藏打卡点，需要细心观察与推理。"},
    ]
    cps = []
    names = {
        "r1": [("图书馆门口", "寻找门口的石狮子", "图书馆正门", "LIB01"),
               ("中心广场", "广场中央的雕塑", "中心广场", "PLAZA2"),
               ("学生食堂", "食堂入口的公告栏", "第一食堂", "CANT3"),
               ("体育馆", "体育馆北侧台阶", "体育馆", "GYM04")],
        "r2": [("教学楼A", "一楼大厅的校训墙", "教学楼A座", "TA101"),
               ("实验楼", "实验楼前的花坛", "实验楼", "LAB02"),
               ("艺术中心", "艺术中心旋转门", "艺术中心", "ART03"),
               ("湖畔长廊", "长廊尽头的长椅", "湖畔", "LAKE4"),
               ("校史馆", "校史馆门前的石碑", "校史馆", "HIS05")],
        "r3": [("老校门", "老校门上的年份", "老校门", "OLD01"),
               ("钟楼", "钟楼底部的铭牌", "钟楼", "CLK02"),
               ("秘密花园", "花园中的小木屋", "秘密花园", "GAR03"),
               ("天文台", "天文台入口的星图", "天文台", "OBS04"),
               ("地下通道", "通道墙上的涂鸦", "地下通道", "TUN05"),
               ("终点广场", "广场上的纪念钟", "终点广场", "END06")],
    }
    for rid, items in names.items():
        for idx, (name, clue, loc, pwd) in enumerate(items, start=1):
            cps.append({"id": f"{rid}-c{idx}", "route_id": rid, "order": idx, "name": name,
                        "clue": clue, "location_hint": loc, "password": pwd,
                        "hint_penalty": 10, "hint_detail": f"提示：{loc}附近，注意观察周围标识。"})
    return {
        "events": [{"id": "e1", "name": "校园寻宝打卡挑战赛", "description": "组队探索校园，按顺序完成打卡点，赢取荣誉与奖品。",
                    "start_time": "2024-06-01 09:00", "end_time": "2024-06-01 17:00"}],
        "routes": routes,
        "checkpoints": cps,
        "teams": [],
        "checkins": [],
        "logs": [],
    }


def load_data():
    if not os.path.exists(DATA_FILE):
        data = default_data()
        save_data(data)
        return data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k in ("events", "routes", "checkpoints", "teams", "checkins", "logs"):
            data.setdefault(k, [])
        return data
    except Exception:
        data = default_data()
        save_data(data)
        return data


def save_data(data):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


DATA = load_data()


def err(msg, code=400):
    return code, {"error": msg}


def find_team(tid):
    for t in DATA["teams"]:
        if t["id"] == tid:
            return t
    return None


def find_route(rid):
    for r in DATA["routes"]:
        if r["id"] == rid:
            return r
    return None


def route_checkpoints(rid):
    return sorted([c for c in DATA["checkpoints"] if c["route_id"] == rid], key=lambda c: c["order"])


def team_checkins(tid):
    return [c for c in DATA["checkins"] if c["team_id"] == tid]


def passed_cp_ids(tid):
    return {c["checkpoint_id"] for c in team_checkins(tid) if c["result"] == "PASSED"}


def compute_score(team):
    route = find_route(team.get("route_id"))
    if not route:
        return 0
    base = route["base_score"]
    penalty = 0
    for c in team_checkins(team["id"]):
        if c.get("use_hint") and c.get("result") == "PASSED":
            cp = next((x for x in DATA["checkpoints"] if x["id"] == c["checkpoint_id"]), None)
            if cp:
                penalty += cp.get("hint_penalty", 0)
    return max(0, base - penalty)


def team_progress(team):
    route = find_route(team.get("route_id"))
    cps = route_checkpoints(team["route_id"]) if route else []
    passed = passed_cp_ids(team["id"])
    timeline = []
    for cp in cps:
        if cp["id"] in passed:
            st = "PASSED"
        elif team["status"] == "IN_PROGRESS" and cp["order"] == len(passed) + 1:
            st = "AVAILABLE"
        else:
            st = "LOCKED"
        timeline.append({"checkpoint_id": cp["id"], "order": cp["order"], "name": cp["name"], "status": st})
    return {
        "team_id": team["id"], "team_name": team["name"], "route_id": team.get("route_id"),
        "route_name": route["name"] if route else None, "status": team["status"],
        "score": compute_score(team), "errors": team.get("errors", 0), "hints_used": team.get("hints_used", 0),
        "completed_count": len(passed), "total_count": len(cps),
        "finished_at": team.get("finished_at"), "timeline": timeline,
        "score_label": "已完成" if team["status"] == "FINISHED" else "进行中",
    }


def leaderboard(route_filter=None):
    teams = [t for t in DATA["teams"] if not route_filter or t.get("route_id") == route_filter]
    finished = [t for t in teams if t["status"] == "FINISHED"]
    unfinished = [t for t in teams if t["status"] != "FINISHED"]
    finished.sort(key=lambda t: (-compute_score(t), t.get("finished_at") or "9999", t.get("errors", 0), t.get("hints_used", 0), t["id"]))
    unfinished.sort(key=lambda t: (-compute_score(t), t.get("errors", 0), t.get("created_at", ""), t["id"]))
    rows = []
    for i, t in enumerate(finished + unfinished, start=1):
        r = find_route(t.get("route_id"))
        rows.append({"rank": i, "team_id": t["id"], "team_name": t["name"],
                     "route_name": r["name"] if r else None, "score": compute_score(t),
                     "finished_at": t.get("finished_at"), "errors": t.get("errors", 0),
                     "hints_used": t.get("hints_used", 0), "status": t["status"]})
    return rows


def stats():
    teams = DATA["teams"]
    total = len(teams)
    finished = [t for t in teams if t["status"] == "FINISHED"]
    in_progress = [t for t in teams if t["status"] == "IN_PROGRESS"]
    rate = round(len(finished) / total * 100, 1) if total else 0
    durations = []
    for t in finished:
        if t.get("started_at") and t.get("finished_at"):
            try:
                s = datetime.strptime(t["started_at"], "%Y-%m-%dT%H:%M:%S")
                e = datetime.strptime(t["finished_at"], "%Y-%m-%dT%H:%M:%S")
                durations.append((e - s).total_seconds() / 60)
            except Exception:
                pass
    avg = round(sum(durations) / len(durations), 1) if durations else None
    return {
        "total_teams": total, "in_progress_teams": len(in_progress), "finished_teams": len(finished),
        "completion_rate": rate, "avg_minutes": avg, "avg_minutes_label": f"{avg} 分钟" if avg is not None else "暂无数据",
        "error_checkins": sum(1 for c in DATA["checkins"] if c["result"] == "FAILED"),
        "hints_used": sum(t.get("hints_used", 0) for t in teams),
        "note": "完成率=已完成队伍数/报名队伍数；平均用时仅统计已完成队伍（完成时间-开始时间）。",
    }


def public_team(t):
    return {k: v for k, v in t.items() if k != "password"}


def public_checkpoint(c):
    return {k: v for k, v in c.items() if k != "password"}


def admin_checkpoint(c):
    return dict(c)


def add_log(action, detail):
    DATA["logs"].append({"time": now_iso(), "action": action, "detail": detail})


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return None

    def is_admin(self):
        return self.headers.get("X-Admin-Token") == ADMIN_TOKEN

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        if path == "/" or path == "/index.html":
            fp = os.path.join(BASE_DIR, "index.html")
            if not os.path.exists(fp):
                self.send_json(404, {"error": "页面文件不存在"})
                return
            with open(fp, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        with LOCK:
            self.handle_get(path, qs)

    def handle_get(self, path, qs):
        if path == "/api/config":
            self.send_json(200, {"app_name": "校园寻宝打卡挑战赛", "mode": "prototype",
                                 "route_count": len(DATA["routes"]), "team_count": len(DATA["teams"]),
                                 "checkpoint_count": len(DATA["checkpoints"])})
        elif path == "/api/events":
            self.send_json(200, {"events": DATA["events"]})
        elif re.match(r"^/api/events/[^/]+/routes$", path):
            eid = path.split("/")[3]
            if not any(e["id"] == eid for e in DATA["events"]):
                self.send_json(404, {"error": "活动不存在"}); return
            self.send_json(200, {"routes": DATA["routes"]})
        elif re.match(r"^/api/routes/[^/]+/checkpoints$", path):
            rid = path.split("/")[3]
            if not find_route(rid):
                self.send_json(404, {"error": "路线不存在"}); return
            self.send_json(200, {"checkpoints": [public_checkpoint(c) for c in route_checkpoints(rid)]})
        elif path == "/api/routes":
            self.send_json(200, {"routes": DATA["routes"]})
        elif path == "/api/teams":
            self.send_json(200, {"teams": [public_team(t) for t in DATA["teams"]]})
        elif re.match(r"^/api/teams/[^/]+/progress$", path):
            tid = path.split("/")[3]
            t = find_team(tid)
            if not t:
                self.send_json(404, {"error": "队伍不存在"}); return
            self.send_json(200, team_progress(t))
        elif path == "/api/checkins":
            tid = qs.get("team_id", [None])[0]
            result = qs.get("result", [None])[0]
            cp = qs.get("checkpoint_id", [None])[0]
            rows = DATA["checkins"]
            if tid: rows = [c for c in rows if c["team_id"] == tid]
            if result: rows = [c for c in rows if c["result"] == result]
            if cp: rows = [c for c in rows if c["checkpoint_id"] == cp]
            self.send_json(200, {"checkins": rows})
        elif path == "/api/leaderboard":
            rf = qs.get("route_id", [None])[0]
            self.send_json(200, {"leaderboard": leaderboard(rf)})
        elif path == "/api/stats":
            self.send_json(200, stats())
        elif path == "/api/admin/logs":
            if not self.is_admin():
                self.send_json(401, {"error": "需要管理员口令"}); return
            self.send_json(200, {"logs": DATA["logs"]})
        elif path == "/api/admin/checkpoints":
            if not self.is_admin():
                self.send_json(401, {"error": "需要管理员口令"}); return
            self.send_json(200, {"checkpoints": [admin_checkpoint(c) for c in DATA["checkpoints"]]})
        elif path == "/api/admin/teams":
            if not self.is_admin():
                self.send_json(401, {"error": "需要管理员口令"}); return
            self.send_json(200, {"teams": DATA["teams"]})
        else:
            self.send_json(404, {"error": "接口不存在"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self.read_json()
        if body is None:
            self.send_json(400, {"error": "请求体不是合法 JSON"}); return
        with LOCK:
            self.handle_post(path, body)

    def handle_post(self, path, body):
        if path == "/api/teams":
            name = (body.get("name") or "").strip()
            members = (body.get("members") or "").strip()
            phone = (body.get("phone") or "").strip()
            if not name:
                self.send_json(400, {"error": "队名不能为空"}); return
            if not members:
                self.send_json(400, {"error": "队员名单不能为空"}); return
            if not re.match(r"^1[3-9]\d{9}$", phone):
                self.send_json(400, {"error": "联系电话格式不正确"}); return
            if any(t["name"].lower() == name.lower() for t in DATA["teams"]):
                self.send_json(409, {"error": "队名已存在"}); return
            tid = f"t{len(DATA['teams']) + 1}"
            team = {"id": tid, "name": name, "members": members, "phone": phone,
                    "status": "REGISTERED", "route_id": None, "errors": 0, "hints_used": 0,
                    "created_at": now_iso(), "started_at": None, "finished_at": None}
            DATA["teams"].append(team)
            add_log("register", f"队伍 {name} 报名成功")
            save_data(DATA)
            self.send_json(201, {"team": public_team(team), "message": "报名成功，请选择路线"})
        elif re.match(r"^/api/teams/[^/]+/route$", path):
            tid = path.split("/")[3]
            t = find_team(tid)
            if not t:
                self.send_json(404, {"error": "队伍不存在"}); return
            rid = body.get("route_id")
            if not rid:
                self.send_json(400, {"error": "请选择路线"}); return
            if not find_route(rid):
                self.send_json(404, {"error": "路线不存在"}); return
            if t["status"] == "IN_PROGRESS":
                self.send_json(400, {"error": "挑战进行中，路线已锁定"}); return
            if t["status"] == "FINISHED":
                self.send_json(400, {"error": "挑战已完成，无法更换路线"}); return
            t["route_id"] = rid
            t["status"] = "READY"
            add_log("route", f"队伍 {t['name']} 选择路线 {rid}")
            save_data(DATA)
            self.send_json(200, {"team": public_team(t), "message": "路线选择成功"})
        elif re.match(r"^/api/teams/[^/]+/start$", path):
            tid = path.split("/")[3]
            t = find_team(tid)
            if not t:
                self.send_json(404, {"error": "队伍不存在"}); return
            if not t.get("route_id"):
                self.send_json(400, {"error": "请先选择路线"}); return
            if t["status"] != "READY":
                self.send_json(400, {"error": "当前状态无法开始挑战"}); return
            t["status"] = "IN_PROGRESS"
            t["started_at"] = now_iso()
            add_log("start", f"队伍 {t['name']} 开始挑战")
            save_data(DATA)
            self.send_json(200, {"team": public_team(t), "message": "挑战已开始"})
        elif re.match(r"^/api/teams/[^/]+/hint$", path):
            tid = path.split("/")[3]
            t = find_team(tid)
            if not t:
                self.send_json(404, {"error": "队伍不存在"}); return
            cp_id = body.get("checkpoint_id")
            if not cp_id:
                self.send_json(400, {"error": "缺少打卡点"}); return
            cp = next((c for c in DATA["checkpoints"] if c["id"] == cp_id), None)
            if not cp:
                self.send_json(404, {"error": "打卡点不存在"}); return
            if cp_id in passed_cp_ids(tid):
                self.send_json(400, {"error": "该打卡点已完成"}); return
            existing = next((c for c in team_checkins(tid) if c["checkpoint_id"] == cp_id and c.get("use_hint")), None)
            if existing:
                self.send_json(200, {"message": "该打卡点已使用过提示", "hint": cp["hint_detail"], "team": public_team(t)})
                return
            t["hints_used"] = t.get("hints_used", 0) + 1
            DATA["checkins"].append({"id": f"c{len(DATA['checkins']) + 1}", "team_id": tid, "checkpoint_id": cp_id,
                                     "input": "", "result": "HINT", "use_hint": True, "time": now_iso()})
            add_log("hint", f"队伍 {t['name']} 使用提示 {cp_id}")
            save_data(DATA)
            self.send_json(200, {"message": "已使用提示", "hint": cp["hint_detail"], "team": public_team(t)})
        elif path == "/api/checkins":
            self.handle_checkin(body)
        elif re.match(r"^/api/admin/teams/[^/]+/reset$", path):
            if not self.is_admin():
                self.send_json(401, {"error": "需要管理员口令"}); return
            tid = path.split("/")[4]
            t = find_team(tid)
            if not t:
                self.send_json(404, {"error": "队伍不存在"}); return
            t["status"] = "READY"
            t["errors"] = 0
            t["hints_used"] = 0
            t["finished_at"] = None
            t["started_at"] = None
            DATA["checkins"] = [c for c in DATA["checkins"] if c["team_id"] != tid]
            add_log("reset", f"重置队伍 {t['name']}")
            save_data(DATA)
            self.send_json(200, {"team": public_team(t), "message": "队伍进度已重置"})
        elif re.match(r"^/api/admin/checkpoints/[^/]+/password$", path):
            if not self.is_admin():
                self.send_json(401, {"error": "需要管理员口令"}); return
            cid = path.split("/")[4]
            cp = next((c for c in DATA["checkpoints"] if c["id"] == cid), None)
            if not cp:
                self.send_json(404, {"error": "打卡点不存在"}); return
            pwd = (body.get("password") or "").strip()
            if not pwd:
                self.send_json(400, {"error": "密码不能为空"}); return
            cp["password"] = pwd
            add_log("password", f"修改打卡点 {cid} 密码")
            save_data(DATA)
            self.send_json(200, {"checkpoint": admin_checkpoint(cp), "message": "密码修改成功"})
        else:
            self.send_json(404, {"error": "接口不存在"})

    def handle_checkin(self, body):
        tid = body.get("team_id")
        cp_id = body.get("checkpoint_id")
        pwd = (body.get("password") or "").strip()
        use_hint = bool(body.get("use_hint", False))
        if not tid or not cp_id or not pwd:
            self.send_json(400, {"error": "缺少必填字段"}); return
        t = find_team(tid)
        if not t:
            self.send_json(404, {"error": "队伍不存在"}); return
        if t["status"] != "IN_PROGRESS":
            self.send_json(400, {"error": "队伍尚未开始挑战"}); return
        cp = next((c for c in DATA["checkpoints"] if c["id"] == cp_id), None)
        if not cp:
            self.send_json(404, {"error": "打卡点不存在"}); return
        if cp["route_id"] != t.get("route_id"):
            self.send_json(400, {"error": "打卡点不属于当前路线"}); return
        passed = passed_cp_ids(tid)
        if cp_id in passed:
            self.send_json(400, {"error": "该打卡点已完成"}); return
        cps = route_checkpoints(t["route_id"])
        next_cp = next((c for c in cps if c["id"] not in passed), None)
        if not next_cp or next_cp["id"] != cp_id:
            self.send_json(400, {"error": "请按顺序完成打卡点"}); return
        fail_count = sum(1 for c in team_checkins(tid) if c["checkpoint_id"] == cp_id and c["result"] == "FAILED")
        if fail_count >= 3:
            self.send_json(429, {"error": "尝试次数过多，可使用提示或联系工作人员"}); return
        if pwd.lower() != cp["password"].lower():
            t["errors"] = t.get("errors", 0) + 1
            DATA["checkins"].append({"id": f"c{len(DATA['checkins']) + 1}", "team_id": tid, "checkpoint_id": cp_id,
                                     "input": pwd, "result": "FAILED", "use_hint": use_hint, "time": now_iso()})
            save_data(DATA)
            self.send_json(400, {"error": "打卡码不正确，请重新查看线索", "team": public_team(t)})
            return
        DATA["checkins"].append({"id": f"c{len(DATA['checkins']) + 1}", "team_id": tid, "checkpoint_id": cp_id,
                                 "input": pwd, "result": "PASSED", "use_hint": use_hint, "time": now_iso()})
        if use_hint:
            t["hints_used"] = t.get("hints_used", 0) + 1
        passed.add(cp_id)
        if len(passed) >= len(cps):
            t["status"] = "FINISHED"
            t["finished_at"] = now_iso()
        save_data(DATA)
        self.send_json(200, {"message": "打卡成功，已解锁下一个任务点", "team": public_team(t), "progress": team_progress(t)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()
    port = args.port
    with open(RUNTIME_FILE, "w", encoding="utf-8") as f:
        json.dump({"port": port, "url": f"http://{HOST}:{port}"}, f, ensure_ascii=False)
    server = ThreadingHTTPServer((HOST, port), Handler)
    print(f"服务已启动: http://{HOST}:{port}")
    server.serve_forever()


# --- P6 兼容层：允许以 file:// 直接打开前端时跨域访问本服务 ---
def _p6_enable_cors():
    import http.server as _p6_http

    handler_cls = None
    for _p6_value in list(globals().values()):
        if (isinstance(_p6_value, type)
                and issubclass(_p6_value, _p6_http.BaseHTTPRequestHandler)
                and _p6_value is not _p6_http.BaseHTTPRequestHandler):
            handler_cls = _p6_value
            break
    if handler_cls is None or getattr(handler_cls, "_p6_cors_ready", False):
        return

    def _p6_do_options(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    _p6_original_send_header = handler_cls.send_header

    def _p6_send_header(self, keyword, value):
        if str(keyword).lower() == "content-type":
            _p6_original_send_header(self, "Access-Control-Allow-Origin", "*")
        _p6_original_send_header(self, keyword, value)

    handler_cls.do_OPTIONS = _p6_do_options
    handler_cls.send_header = _p6_send_header
    handler_cls._p6_cors_ready = True


_p6_enable_cors()

# --- P6 兼容层：端口被占用时自动顺延，并记录实际监听地址 ---
def _p6_enable_auto_port():
    import json as _p6_json
    import os as _p6_os
    import socket as _p6_socket

    _p6_base = globals().get("ThreadingHTTPServer")
    if _p6_base is None or getattr(_p6_base, "_p6_auto_port_v2", False):
        return

    def _p6_port_busy(host, port):
        probe = "127.0.0.1" if host in ("", "0.0.0.0", "::") else host
        try:
            with _p6_socket.create_connection((probe, port), timeout=0.3):
                return True
        except OSError:
            return False

    class _p6AutoPortServer(_p6_base):
        _p6_auto_port_v2 = True

        def __init__(self, server_address, handler_cls, bind_and_activate=True):
            host = server_address[0]
            port = server_address[1]
            last_error = None
            for _ in range(50):
                if _p6_port_busy(host, port):
                    port += 1
                    continue
                try:
                    super().__init__((host, port), handler_cls, bind_and_activate)
                    break
                except OSError as error:
                    last_error = error
                    try:
                        self.socket.close()
                    except OSError:
                        pass
                    port += 1
            else:
                raise last_error
            actual = self.server_address[1]
            try:
                runtime_path = _p6_os.path.join(
                    _p6_os.path.dirname(_p6_os.path.abspath(__file__)), "runtime.json")
                with open(runtime_path, "w", encoding="utf-8") as runtime_file:
                    _p6_json.dump({"pid": _p6_os.getpid(), "port": actual,
                                   "url": f"http://{host}:{actual}/"},
                                  runtime_file, ensure_ascii=False)
            except OSError:
                pass

        def serve_forever(self, poll_interval=0.5):
            print(f"P6 实际监听地址: http://{self.server_address[0]}:{self.server_address[1]}/", flush=True)
            super().serve_forever(poll_interval)

    globals()["ThreadingHTTPServer"] = _p6AutoPortServer


_p6_enable_auto_port()

if __name__ == "__main__":
    main()
