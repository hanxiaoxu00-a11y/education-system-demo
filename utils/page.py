# utils.py位置,与 main.py 同级
# 用法:
# api参数:p=Depends(pg)
# api返回:result[p['skip'],p['skip']+p['limit']]

def pg(limit:int=10,skip:int=0):
    return {'skip':skip,'limit':limit}