import asyncio
import os
import sys
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)
# from utils.agent_tools import get_sql  # ← 根据你的实际文件路径修改
from utils import dao
async def get_sql():
    '''
        查询数据库中的内容一共有多少条内容
    '''
    loop = asyncio.get_event_loop()
    total = await loop.run_in_executor(None, dao.get_total)
    return f"查询数据库中的内容：共有{total}条数据"

if __name__ == "__main__":
    result = asyncio.run(get_sql())
    print(result)
