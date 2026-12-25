#!/usr/bin/env python3
"""把本地 state.json 导入 Upstash Redis（搬家迁移用）。

用法（在能跑 Python 的电脑上）：
    export UPSTASH_REDIS_REST_URL="https://...upstash.io"
    export UPSTASH_REDIS_REST_TOKEN="..."
    python3 import_state.py [state.json 路径，默认 ./state.json]

凭据只从环境变量读，不写进文件、不打印出来。
手机用户不用跑这个：按 README 用 /backup + /restore 也能迁移。
"""
import json
import os
import sys
import urllib.request
from pathlib import Path


def upstash(url, token, *args):
    req = urllib.request.Request(
        url.rstrip("/"), data=json.dumps(list(args)).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8", "ignore") or "{}").get("result")


def main():
    url = os.environ.get("UPSTASH_REDIS_REST_URL", "").strip()
    token = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "").strip()
    if not url or not token:
        sys.exit("先设置环境变量 UPSTASH_REDIS_REST_URL 和 UPSTASH_REDIS_REST_TOKEN")
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "state.json")
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or "owner" not in state:
        sys.exit(f"{path} 不是有效的 bot 状态文件（缺 owner）")
    key = os.environ.get("STATE_REDIS_KEY", "tafei-bot-state")
    payload = json.dumps(state, ensure_ascii=False)
    upstash(url, token, "SET", key, payload)
    back = upstash(url, token, "GET", key)
    check = json.loads(back) if back else {}
    assert check.get("owner") == state.get("owner"), "导入校验失败：owner 不一致"
    print(f"导入成功：{path}（{len(payload)} 字节）-> Upstash key={key}，"
          f"owner={check.get('owner')}，记忆 {len(check.get('memories', []))} 条，"
          f"full_admins={check.get('full_admins', [])}")


if __name__ == "__main__":
    main()
