"""按规格选择持久化 + 重启冒烟校验的回归测试（不依赖真实模型）。"""
from p6 import delivery_builder as db
from p6.delivery_smoke import smoke_persistence, wants_persistence


def _trial(trial_id, name, brief_text):
    return {
        "id": trial_id,
        "version": {"snapshot": {"name": name, "review_brief": {
            "project_name": name,
            "goal": brief_text,
            "constraints": brief_text,
            "requirements": [{"requirement_id": "REQ-001", "title": name,
                              "acceptance_criteria": brief_text}],
        }}},
        "status": "COMPLETED",
    }


def test_wants_persistence_by_spec():
    assert wants_persistence("考研英语词书，导入单词并记录学习进度") is True
    assert wants_persistence("个人记账系统，支持新增账目与月度报表") is True
    assert wants_persistence("待办清单增删改查") is True
    assert wants_persistence("企业宣传展示页，展示介绍与联系方式") is False
    assert wants_persistence("个人记账系统", feedback="仅内存，不需要持久化") is False
    assert wants_persistence("展示页", feedback="请持久化保存表单数据") is True


def test_local_deliverable_persists_for_data_heavy_spec(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DELIVERABLES_ROOT", tmp_path)
    monkeypatch.setenv("P6_DEV_AGENT_AVAILABLE", "0")
    trial = _trial("T-PERSIST", "绿芽词记", "词书导入与学习记录，重启后数据不丢失")
    manifest = db.build_deliverable(trial)
    root = tmp_path / "T-PERSIST"
    assert manifest["mode"] == "local-fallback"
    assert manifest["persistence"] is True
    assert manifest["persistence_file"] == "data.json"
    assert manifest["persistence_smoke"]["ok"] is True
    assert manifest["persistence_smoke"]["restart_verified"] is True
    app_source = (root / "app.py").read_text(encoding="utf-8")
    assert "PERSIST = True" in app_source
    assert "DATA_FILE" in app_source and "os.replace" not in app_source
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "data.json" in readme and "删除 `data.json` 即可复位演示" in readme


def test_local_deliverable_stays_in_memory_for_display_spec(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DELIVERABLES_ROOT", tmp_path)
    monkeypatch.setenv("P6_DEV_AGENT_AVAILABLE", "0")
    trial = _trial("T-DISPLAY", "校园风光展示", "纯展示页面，展示校园介绍与图片")
    manifest = db.build_deliverable(trial)
    root = tmp_path / "T-DISPLAY"
    assert manifest["persistence"] is False
    assert manifest["persistence_smoke"]["skipped"] is True
    assert "PERSIST = False" in (root / "app.py").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "进程内存中" in readme and "data.json" not in readme


def test_restart_smoke_rejects_memory_only_backend(tmp_path):
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "app.py").write_text(
        "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n"
        "ITEMS = []\n", encoding="utf-8")
    report = smoke_persistence(tmp_path, 3299, brief="记账系统需要持久化")
    assert report["ok"] is False
    assert "缺少落盘目标" in report["error"]
