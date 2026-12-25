"""Regression tests for service.py — run: python3 test_service.py
Uses mocks only; no network except where noted in manual checks."""
import importlib.util, time

spec = importlib.util.spec_from_file_location("svc", __file__.replace("test_service.py", "service.py"))
svc = importlib.util.module_from_spec(spec); spec.loader.exec_module(svc)
svc.save_state = lambda st: None

def fresh():
    return {"owner":111,"allowed":[222],"memories":[],"history":[],"histories":{},
            "todos":[],"reminders":[],"default_model":"flash","voice_mode":False,
            "daily":{},"usage":{},"seen_users":{},"warnings":{},"groups":{},
            "flood":{},"deletions":[],"full_admins":[333],"pending_full_admins":[],
            "countdowns":[],"expenses":[],"checkins":{},"city":"台北",
            "feeds":[],"brief_mode":False,"latency":{},"stats":{"messages":0}}

st = fresh()
calls = []
svc.megaseek = lambda messages, pro=False, model=None: calls.append(model) or "回复喵\n【DS-Flash·¥0.0001】"

# per-chat history isolation
svc.handle(st, 111, 111, "你好"); svc.handle(st, 222, 222, "秘密")
assert "秘密" not in str(st["histories"]["111"])
# Pro locked
assert "锁定" in svc.handle(st, 111, 111, "/model pro")
svc.handle(st, 111, 111, "使用pro模型回答 难题")
assert calls[-1] == "pro" and st["default_model"] == "flash"
# sticky switch
svc.handle(st, 111, 111, "使用glm模型回答 你好")
assert st["default_model"] == "glm"
# personal data restricted
st["memories"] = ["秘密"]
assert "私人数据" in svc.handle(st, 222, 222, "/memories")
assert "秘密" in svc.handle(st, 333, 333, "/memories")
assert "私聊" in svc.handle(st, -100, 111, "/password")
# shortcuts
assert "台北时间" in svc.handle(st, 111, 111, "现在几点")
assert svc.handle(st, 111, 111, "1+2*3").endswith("7")
# reminders: units + daily repeat
assert "2 小时后" in svc.handle(st, 111, 111, "/remind 2小时 开会")
assert "每天" in svc.handle(st, 111, 111, "/remind daily 08:00 背单词")
due = [dict(r, at=time.time()-10) for r in st["reminders"] if r.get("repeat")]
st["reminders"] = due
svc.send = lambda *a, **k: 1
svc.check_reminders(st)
assert st["reminders"] and st["reminders"][0]["at"] > time.time()
# todo due date
assert "到期" in svc.handle(st, 111, 111, "/todo 明天 交报告")
assert st["todos"][0]["due"]
# expenses + undo + weekly
svc.handle(st, 111, 111, "/spend 30 奶茶")
assert "撤销" in svc.handle(st, 111, 111, "/undospent") and not st["expenses"]
assert "本周" in svc.handle(st, 111, 111, "/weekly")
assert "不用打指令" in svc.handle(st, 111, 111, "/shortcuts")
# markdown html
assert svc.md_to_html("**粗** `a<b`") == "<b>粗</b> <code>a&lt;b</code>"
# calc guard
assert "出错" in svc.handle(st, 111, 111, "/calc 9**9")
print("ALL REGRESSION TESTS PASS")
