import os
import sys
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
print(parent_dir)
sys.path.append(parent_dir)
from chat.utils import MySQLUtil
def get_total():
    conn = MySQLUtil.get_conn()
    cur = conn.cursor()
    #计算一共有多少数据
    sql = "select count(*) from `records`;"
    cur.execute(sql)
    result = cur.fetchall()
    print("------",result[0][0])
    MySQLUtil.close_conn(cur, conn)
    return result[0][0]

if __name__ == '__main__':
    get_total()