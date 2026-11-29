from fastapi import Header

# utils.py位置,与 main.py 同级
# 用法:
# api参数:p=Depends(pg)
# api返回:result[p['skip'],p['skip']+p['limit']]

def pg(limit:int=10,skip:int=0):
    return {'skip':skip,'limit':limit}



# ============================================================
# 从请求头 x-user-id 读取当前登录员工的ID
# 用法：在接口参数里写 current_user_id: int = Depends(get_current_user_id)
# 说明：不依赖登录态，前端每次请求必须在请求头里带上 x-user-id（值是员工编号）
#      这是最简单的身份识别方式，新手也能看懂
# ============================================================
def get_current_user_id(x_user_id: int = Header(..., alias="x-user-id")):
    # Header(...) 表示这个请求头是必填的，没带就返回 422 错误
    # alias="x-user-id" 表示从名为 x-user-id 的请求头里取值
    return x_user_id