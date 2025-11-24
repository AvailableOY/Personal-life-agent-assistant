import os
import base64
import json
from typing import List, Optional

# 假设你的 Tool 类有一个 .name 属性和 .ainvoke 方法（如 LangChain 工具）
# 如果你使用的是自定义 Tool 类，请确保接口一致

async def recognitionPicture(image_path: str, tools: List) -> str:
    """
    识别图片中的动物，返回格式化描述。

    Args:
        image_path (str): 图片的本地路径
        tools (List): 工具列表，需包含名为 'image_animal' 的工具

    Returns:
        str: 识别结果描述，如 "图片中识别出的动物：中华田园犬 (0.686721), ..."
             若失败，返回错误信息
    """
    if not image_path or not os.path.exists(image_path):
        return "[图片路径无效或文件不存在]"

    try:
        # 读取图片并转为 base64
        with open(image_path, "rb") as f:
            image_base64 = base64.b64encode(f.read()).decode("utf-8")
    except Exception as e:
        return f"[读取图片失败: {e}]"

    # 构建工具映射
    tool_map = {tool.name: tool for tool in tools}
    if "image_animal" not in tool_map:
        return "[未找到 image_animal 工具]"

    try:
        # 调用工具
        result = await tool_map["image_animal"].ainvoke({"image": image_base64})

        # 确保 result 是字符串并解析 JSON
        if not isinstance(result, str):
            result = str(result)
        data = json.loads(result)

        # 提取结果
        if "result" in data and isinstance(data["result"], list):
            top_animals = []
            for item in data["result"]:
                if isinstance(item, dict) and "name" in item and "score" in item:
                    name = item["name"]
                    score = item["score"]
                    top_animals.append(f"{name} ({score})")
                    if len(top_animals) >= 3:
                        break
            if top_animals:
                return f"图片中识别出的动物：{', '.join(top_animals)}"
            else:
                return "[未识别到有效动物]"
        else:
            return "[识别结果格式异常：缺少 result 字段]"

    except json.JSONDecodeError as e:
        return f"[JSON 解析失败: {e}]"
    except Exception as e:
        return f"[图片识别失败: {e}]"
