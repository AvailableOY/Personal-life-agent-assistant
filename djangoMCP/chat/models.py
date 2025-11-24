from django.db import models

class Topic(models.Model):
    # 主键id :自动增加，key是唯一的
    id = models.AutoField(primary_key=True)  # 自增
    # 话题 title,varchar(500)
    title = models.CharField(max_length=1000)
    # 添加一个新的字段 问题的摘要，长度为40
    summary = models.CharField(max_length=40, null=True)
    # status:status状态,int 默认为1
    status = models.IntegerField(default=1)
    # 用户id:user_id,int
    user_id = models.IntegerField()
    # 话题开启时间：create_time,datetime  当前时间默认值
    create_time = models.DateTimeField(auto_now_add=True)

class Chat(models.Model):
    id = models.AutoField(primary_key=True)
    topic_id = models.IntegerField()
    user_id = models.IntegerField()
    # 角色：user assiant
    role = models.CharField(max_length=10)
    # 用于存储检索到的上下文，可以为空：没命中
    # context = models.TextField(null=True)
    status = models.IntegerField(default=1)
    content = models.TextField()
    create_time = models.DateTimeField(auto_now_add=True)
