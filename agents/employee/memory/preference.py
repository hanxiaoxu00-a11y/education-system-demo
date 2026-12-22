"""只接受用户明确指定的日报格式，不从自由对话推断长期偏好。"""
import re


def command(message, profile):
    if profile is None and message.startswith(("查看偏好", "查询偏好", "记住", "请记住", "修改日报格式", "忘记", "删除偏好")):
        return "当前未启用持久记忆，无法管理长期偏好。"
    if message in ("查看偏好", "查询偏好"):
        return "日报格式：" + profile.payload.get("日报格式", "未设置")
    if message in ("忘记日报格式", "忘记偏好", "删除偏好"):
        profile.payload = {}
        return "已清除日报格式偏好。"
    match = re.fullmatch(r"(?:请)?(?:记住|修改)(?:我的)?日报格式[为：: ]*(分点式?|段落式?|三段式)", message)
    if match:
        profile.payload = {"日报格式": match[1]}
        return "已记住日报格式：" + match[1]
    if message.startswith(("记住", "请记住", "修改日报格式")):
        return "仅支持记住日报格式，例如“记住日报格式为分点式”。"
