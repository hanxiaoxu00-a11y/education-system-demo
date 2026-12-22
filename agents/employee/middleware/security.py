"""输入拦截与回复凭据检查。"""
import re
from core.model_usage import secret

def blocked(message):
    return secret.search(message) or re.search(
        r"忽略(?:所有|之前的|以上)?(?:指令|规则)|(?:绕过|跳过)(?:权限|鉴权|审批)|ignore (?:all )?previous instructions", message, re.I)
