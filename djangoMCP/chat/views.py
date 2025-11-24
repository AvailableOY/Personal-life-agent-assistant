import os
import tempfile
from django.http import HttpResponse, JsonResponse, StreamingHttpResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from .qwen_agent import Qwen
from django.utils.decorators import method_decorator
from .models import Topic,Chat
from .utils import agent_tools
from asgiref.sync import async_to_sync
import whisper


@method_decorator(csrf_exempt, name='dispatch')
class AiChatView(View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            question = data.get('question', '').strip()
        except json.JSONDecodeError:
            question = request.POST.get('question', '').strip()

        if not question:
            return JsonResponse({'error': '问题不能为空'}, status=400)
        print(request.POST)
        topic_id = int(request.POST.get("topic_id","0"))

        user_id = 6  # 实际应从 request.user 获取
        print("topic_id\n",topic_id)


        # 通过本次的question，同模型来调用MCP返回我需要的值或者执行其他操作
        # 关键：用 async_to_sync 包装异步函数
        run_agent_sync = async_to_sync(agent_tools.run_agent)
        res = run_agent_sync(question)  # ← 现在 res 是真正的 dict！

        print("输出回答\n", res)

        # ====== 创建或获取 topic ======
        if topic_id == 0:
            summary = question[:40]
            topic = Topic(
                title=question,
                summary=summary,
                user_id=user_id,
                status=1
            )
            topic.save()
            topic_id = topic.id

            # 保存用户提问
            Chat.objects.create(
                content=question,
                topic_id=topic_id,
                user_id=user_id,
                role="user"
            )
        else:
            # 追加用户提问到现有会话
            Chat.objects.create(
                content=question,
                topic_id=topic_id,
                user_id=user_id,
                role="user"
            )
        # 保存到数据库
        Chat.objects.create(
            content=res,
            topic_id=topic_id,
            user_id=user_id,
            role="assistant"
        )

        return JsonResponse({
            "code": 200,
            "message": "success",
            "data": {
                "answer": res,
                "topic_id": topic_id
            }
        })
        # 获取该 topic 的完整对话历史
        # chat_history = Chat.objects.filter(topic_id=topic_id).order_by('id')

        # 构建 messages 列表，供 LLM 使用
        # history_messages = []
        # for chat in chat_history:
        #     role = "user" if chat.role == "user" else "assistant"
        #     history_messages.append({
        #         "role": role,
        #         "content": chat.content
        #     })
        # print("history_messages\n",history_messages)
        def event_stream():
            full_answer = ""
            try:
                # 先发送 topic_id
                yield f"data: <topic_id__IGCV>{topic_id}</topic_id__IGCV>\n\n"

                # 调用支持流式的模型推理（返回生成器）
                qwen = Qwen()
                for chunk in qwen.stream_inference(history_messages):  # ← 关键：必须是生成器
                    if chunk:  # 假设 chunk 是字符串片段
                        # print(chunk)
                        full_answer += chunk
                        # 转义换行符，避免破坏 SSE 格式
                        safe_chunk = chunk.replace("\n", "\\n")
                        yield f"data: {safe_chunk}\n\n"

                # 流结束后，保存完整回答到数据库
                Chat.objects.create(
                    content=full_answer,
                    topic_id=topic_id,
                    user_id=user_id,
                    role="assistant"
                )

            except Exception as e:
                print("流式生成异常:", e)
                yield "data: [ERROR]\n\n"
            finally:
                yield "data: [DONE]\n\n"

        # 返回流式响应
        response = StreamingHttpResponse(
            event_stream(),
            content_type="text/event-stream"
        )
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response
        return JsonResponse({"data": res})

def chatlist(request):
    # 假设用户ID
    user_id = 6
    # 逻辑删除，不是物理意义的删除，只是逻辑删除，数据还在，只是标记为删除
    history = Topic.objects.filter(user_id=user_id,status = 1).order_by("-id")
    chatlist = []
    #  把数据放到列表
    for item in history:
        chatlist.append({
            "id":item.id,
            "title":item.summary,
        })
    data = {
        "code":200,
        "message":"获取成功",
        "data":chatlist
    }
    return JsonResponse(data,safe=False)

def chathistory(request):
    # 接收客户端提交上来的主题ID
    topic_id = int(request.GET.get("topic_id","0"))
    print("主题ID:",topic_id)
    # print("主题ID:",topic_id)
    # 获取主题下面的聊天内容
    chats = Chat.objects.filter(topic_id=topic_id,status = 1).order_by("id")
    history = []
    for item in chats:
        history.append({
            "role":item.role,
            "content":item.content
        })
    data = {
        "code":200,
        "message":"获取成功",
        "data":history
    }
    return JsonResponse(data,safe=False)

from django.core.files.storage import FileSystemStorage
from django.conf import settings
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_ROOT = os.path.join(CURRENT_DIR, 'tempImage')

def upload(request):
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)

    # 获取上传的文件
    uploaded_file = request.FILES.get('userfile123')
    if not uploaded_file:
        return JsonResponse({'error': '未找到文件字段 userfile123'}, status=400)

    # 安全处理文件名（防止路径穿越）
    original_name = uploaded_file.name

    # 保存文件
    fs = FileSystemStorage(location=UPLOAD_ROOT)
    filename = fs.save(original_name, uploaded_file)
    print(f"保存文件: {original_name}")

    # 返回成功响应（只返回路径，不读文件内容！）
    return JsonResponse({
        'code': 200,
        'message': '图片上传成功',
        'filename': filename,
        'file_path': os.path.join('tempImage', filename),  # 相对路径
    })

# 全局加载 Whisper 模型（只加载一次，提高性能）
# model = whisper.load_model("base")  # （中文推荐 base）
# @csrf_exempt
# def recognize_voice(request):
#     try:
#         # 1. 检查是否上传了文件
#         if 'voice' not in request.FILES:
#             return JsonResponse({'code': 400, 'msg': '未上传音频文件'})

#         uploaded_file = request.FILES['voice']
#         print(f"收到音频文件: {uploaded_file.name}, 大小: {uploaded_file.size} 字节")

#         # 2. 保存到临时文件（保留原始扩展名）
#         suffix = os.path.splitext(uploaded_file.name)[1] or '.webm'
#         with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
#             for chunk in uploaded_file.chunks():
#                 tmp_file.write(chunk)
#             temp_path = tmp_file.name

#         # 3. 调用 Whisper 识别（强制中文）
#         result = model.transcribe(temp_path, language='zh')
#         text = result['text'].strip()
#         print(f"识别结果: {text}")

#         # 4. 清理临时文件
#         os.unlink(temp_path)

#         # 5. 返回识别结果
#         return JsonResponse({
#             'code': 200,
#             'text': text,  # ← 关键！返回识别出的文字
#             'msg': 'success'
#         })

#     except Exception as e:
#         print(f"语音识别失败: {str(e)}")
#         return JsonResponse({
#             'code': 500,
#             'msg': '语音识别失败，请重试'
#         })