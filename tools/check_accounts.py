# -*- coding: utf-8 -*-
"""检查运行中的系统：首页、登录页账号与姓名标注、各角色登录姓名。"""
import re

import requests

BASE = "http://127.0.0.1:8080"


def main():
    html = requests.get(BASE + "/").content.decode("utf-8")
    print("首页:", "OK" if 'id="app"' in html else "异常", f"({len(html)} 字节)")
    asset = re.search(r'/assets/[^"]+\.js', html).group(0)
    js = requests.get(BASE + asset).content.decode("utf-8")
    print("入口 js:", asset)
    names = ["赵工", "钱主任", "孙老师", "李经理", "张丽", "周敏", "王强", "李敏", "陈磊",
             "刘洋", "系统管理员", "材料室", "化学室", "微生物室"]
    missing = [n for n in names if n not in js]
    print("缺失姓名:", missing if missing else "无（登录页已标注全部账号的真实姓名）")
    m = re.search(r"<b>客户</b>.{0,220}", js)
    print("登录页提示片段:", (m.group(0) if m else "未匹配"))
    print()
    for username in ("cus01", "cus02", "cus03", "cus04", "agt01", "agt02",
                     "eng01", "eng02", "eng03", "rev01", "adm01"):
        sess = requests.Session()
        r = sess.post(BASE + "/api/auth/login", json={"username": username, "password": "123456"})
        data = r.json()
        print(f"  {username:<7} → {data['name']:<6} {data['roleLabel']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
