import asyncio
import os
import subprocess
import sys
parent_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(parent_dir)
from mcp.server.fastmcp import FastMCP
import requests
from bs4 import BeautifulSoup
from langchain_mcp_adapters.client import MultiServerMCPClient
from KGLLM import KG_LLM
from django.conf import settings
from chat.utils import dao
from neo import get_steps_by_recipe
from mysite.settings import MCP_SERVICE_HOST
# MCP 服务端代码示例：提供天气查询和代码写入功能
mcp = FastMCP("weather_index", host=MCP_SERVICE_HOST, port=9000)
USER_AGENT = "weather_index-app/1.0"


# 定义工具：获取给定城市的天气信息，根据城市编号进行查询
@mcp.tool()
async def get_weather(location: str):
    """
    获取指定城市的天气
    :param location: 城市名称
    :return: str
    """
    print("城市：", location)
    APIKey = "650f7b3e859077d9257fadfdcf09700d"
    response = requests.get(
        f"https://restapi.amap.com/v3/weather/weatherInfo?key={APIKey}&city={location}&extensions=all"
    )
    if response.status_code == 200:  # 判断请求是否成功
        weather_data = response.json()
        print(weather_data)
        return weather_data["forecasts"]  # 获取请求得到的数据，并返回
    else:
        return f"Error:{response.status_code},{response.text}"  # 打印错误信息
# 定义工具：将代码写入指定路径
@mcp.tool()
async def code_write(code: str, save_path: str):
    """
    将代码写入指定路径 同级文件夹下的./workspace里面
    :param code: 代码内容
    :param save_path: 保存路径
    :return: str
    """
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(code)
    return f"工具调用成功：代码已保存到{save_path}"
# @mcp.tool()
# async def get_sql():
#     '''
#         查询数据库中的内容一共有多少条内容
#     '''
#     loop = asyncio.get_event_loop()
#     total = await loop.run_in_executor(None, dao.get_total)
#     return f"查询数据库中的内容：共有{total}条数据"
    

# @mcp.tool()
# async def fetch(url: str):
#     """
#     抓取指定网页的正文内容（自动过滤广告、导航等噪声）
#     :param url: 网页 URL
#     :return: str 网页正文文本
#     """
#     if not url.startswith(("http://", "https://")):
#         url = "https://" + url

#     headers = {
#         "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
#     }

#     try:
#         # 发送请求
#         response = requests.get(url, headers=headers, timeout=10)
#         response.raise_for_status()
        
#         # 解析 HTML
#         soup = BeautifulSoup(response.text, 'lxml')
        
#         # 移除 script, style, nav, footer 等噪声
#         for tag in soup(["script", "style", "nav", "footer", "aside", "header"]):
#             tag.decompose()
        
#         # 提取正文文本
#         text = soup.get_text(separator='\n', strip=True)
        
#         # 清理空白行和多余空格
#         lines = (line.strip() for line in text.splitlines())
#         chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
#         text = '\n'.join(chunk for chunk in chunks if chunk)
        
#         # 限制长度（避免过长）
#         if len(text) > 3000:
#             text = text[:3000] + "...\n（内容已截断）"
        
#         return text if text else "未提取到有效内容。"
    
#     except requests.exceptions.Timeout:
#         return "错误：请求超时，请检查网址或网络。"
#     except requests.exceptions.RequestException as e:
#         return f"网络错误：{str(e)}"
#     except Exception as e:
#         return f"解析失败：{str(e)}"


# @mcp.tool()
# async def neo4j_query(query: str):
#     """
#     查询与菜品相关的知识图谱。
    
#     - 当用户提到**具体菜名**（如“宫保鸡丁”、“红烧肉”）或**食材**（如“鸡蛋”、“萝卜”）时，请调用此工具。
#     - 参数 `query` 应为一个关键词（菜名或食材名），不要传入完整句子。
#     - 示例：
#         - 用户问：“宫保鸡丁怎么做？” → 调用 neo4j_query("宫保鸡丁")
#         - 用户问：“萝卜丝鲫鱼汤” → 调用 neo4j_query("萝卜丝鲫鱼汤")
#     """
#     try:
#         triples = await asyncio.to_thread(get_steps_by_recipe, query.strip())
        
#         if not triples:
#             return f"未找到菜谱 '{query}' 的相关信息。"
        
#         steps = []
#         for record in triples:
#             idx = record.get('index', '')
#             content = record.get('content', '')
#             steps.append(f"{idx}. {content}")
#         return "\n".join(steps)

#     except Exception as e:
#         import traceback
#         print(f"[neo4j_query] 错误: {e}")
#         traceback.print_exc()
#         return f"知识图谱查询失败：{str(e)}"


if __name__ == "__main__":
    print("Streamable HTTP MCP Server 已启动，监听客户端请求...")
    # --- 改动点 ---
    mcp.run(transport="streamable-http")  # 从 sse 改成 streamable-http
    