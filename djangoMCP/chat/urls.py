from django.urls import path

from . import views

urlpatterns = [
    # 为什么是aichat 因为前端这么写的
    path("aichat/", views.AiChatView.as_view(), name="aichat"),
    path("chatlist/", views.chatlist, name="chatlist"),
    path("chathistory/",views.chathistory,name="chathistory"),
    path("upload/",views.upload,name="upload"),
]