from chat.utils import MySQLUtil

#统计数据库中一共多少条数据   使用查询语句结合mysql中的函数count实现
def get_total():
    conn = MySQLUtil.get_conn()
    cur = conn.cursor()
    sql = "select count(*) from `records`;"
    cur.execute(sql)
    result = cur.fetchall()
    MySQLUtil.close_conn(cur, conn)
    # return 7
    return result[0][0]


#获取数据库中的指定页数据 使用到查询语句结合mysql中的limit关键字实现
'''
    page:当前页码  
    size:每页显示多少条数据
'''
def find_data(page,size):
    conn = MySQLUtil.get_conn()
    cur = conn.cursor()
    start = (page - 1) * size
    #计算一共有多少数据
    sql = "select * from `records` limit %s,%s;"
    cur.execute(sql,[start,size])
    result = cur.fetchall()
    MySQLUtil.close_conn(cur, conn)
    return result