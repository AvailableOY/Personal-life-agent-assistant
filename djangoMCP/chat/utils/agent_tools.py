import base64
import json
import os
import asyncio
from langchain.agents import create_openai_tools_agent, AgentExecutor
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.agent_toolkits.file_management.toolkit import FileManagementToolkit
from langchain_mcp_adapters.client import MultiServerMCPClient
from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from .neo import get_steps_by_recipe
from mysite.settings import MCP_SERVICE_URL
from .recognitionPicture import recognitionPicture
#工具初始化函数
async def initialize_tools():
    """
    初始化所有工具：MCP 工具 + 文件工具
    """
    # 连接高德 MCP 服务
    amap_key = os.environ.get("AGENT_AMAP_API_KEY")
    if amap_key:
        amap_mcp = MultiServerMCPClient({
            "amap": {
                "url": f"https://mcp.amap.com/sse?key={amap_key}",
                "transport": "sse"
            }
        })
    # === 2. 百度 AI Search MCP 工具 ===
    baidu_token = "bce-v3/ALTAK-nTOOpfbhQE7UL50Dxhs46/6eff82d6df21665c363daa2228cb0f95a7d403c5"
    aisearch_mcp = MultiServerMCPClient({
        "aisearch-mcp-server": {
            "url": "https://qianfan.baidubce.com/v2/ai_search/mcp",
            "transport": "streamable_http",
            "headers": {
                "Authorization": f"Bearer {baidu_token}"
            }
        }
    })
    # === 3. 百度百科 MCP (Streamable HTTP) ===
    BAIDU_BAIKE_TOKEN = os.environ.get("BAIDU_BAIKE_TOKEN")  # 建议统一用一个 token 环境变量

    if BAIDU_BAIKE_TOKEN:
        baike_config = {
            "baike-mcp-server": {
                "url": "https://qianfan.baidubce.com/v2/mcp/baike",  # 去掉多余空格
                "transport": "streamable_http",  # 注意是下划线
                "headers": {
                    "Authorization": f"Bearer {BAIDU_BAIKE_TOKEN}"
                }
            }
        }
    try:
        baike_mcp = MultiServerMCPClient(baike_config)
    except Exception as e:
            print(f"[WARN] 百度 AI Search MCP 加载失败: {e}")

    # === 3. 爱奇艺视频搜索 MCP ===
    # iqiyi_token = os.environ.get("IQIYI_MCP_TOKEN")
    # if iqiyi_token:
    #     try:
    #         iqiyi_mcp = MultiServerMCPClient({
    #             "searchvideo": {
    #                 "url": f"http://mpaas.iqiyi.com/mcp/searchvideo/sse?token={iqiyi_token}",
    #                 "transport": "sse"
    #             }
    #         })
    #     except Exception as e:
    #         print(f"[WARN] 爱奇艺 MCP 加载失败: {e}")

    # === 4. 图像识别功能 ===
    OCR_EDU_TOKEN = os.environ.get("OCR_EDU_TOKEN","bce-v3/ALTAK-ATpdEO7uDxNj6kzCBu3sd/3a6155b5544540a1431c03f36518ee6a839946bd")  # 从环境变量读取
    if OCR_EDU_TOKEN:
        ocr_edu_mcp = MultiServerMCPClient({
            "ocr_edu": {
                "url": f"https://aip.baidubce.com/mcp/image_recognition/sse?Authorization=Bearer%20{OCR_EDU_TOKEN}",
                "transport": "sse"
            }
        })

    # 2. 从 MCP 服务端获取工具
    aisearch_tools = await aisearch_mcp.get_tools()
    # print("aisearch_mcp\n",aisearch_tools)
    # iqiyi_tools = await iqiyi_mcp.get_tools()
    amap_tools = await amap_mcp.get_tools()
    baike_tools = await baike_mcp.get_tools()
    image_identification_tools = await ocr_edu_mcp.get_tools()
    # print("图像识别工具\n",image_identification_tools)
    # print("baike_tools\n",baike_tools)
    # print("baike_tools\n",baike_tools)
    # 3. 文件管理工具
    file_toolkit = FileManagementToolkit(root_dir="./workspace")
    file_tools = file_toolkit.get_tools()

    # 4. 合并工具
    all_tools = file_tools + amap_tools + aisearch_tools + baike_tools + image_identification_tools

    return all_tools

@tool
# 查询菜谱的知识图谱
def neo4j_query(query: str):
    """
    查询与菜品相关的知识图谱。
    
    - 当用户提到**具体菜名**（如“宫保鸡丁”、“红烧肉”）或**食材**（如“鸡蛋”、“萝卜”）时，请调用此工具。
    - 参数 `query` 应为一个关键词（菜名或食材名），不要传入完整句子。
    - 示例：
        - 用户问：“宫保鸡丁怎么做？” → 调用 neo4j_query("宫保鸡丁")
        - 用户问：“萝卜丝鲫鱼汤” → 调用 neo4j_query("萝卜丝鲫鱼汤")
    """
    try:
        triples = get_steps_by_recipe(query.strip())  # 直接 await
        if not triples:
            return f"未找到菜谱 '{query}' 的相关信息。"
        steps = [f"{record.get('index', '')}. {record.get('content', '')}" for record in triples]
        return "\n".join(steps)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"知识图谱查询失败：{str(e)}"

model = ChatOpenAI(
    model="qwen-max-2025-01-25",
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 获取数据库中的内容
from chat.utils import dao
@tool
async def get_sql():
    '''
        查询数据库中的内容一共有多少条内容
    '''
    loop = asyncio.get_event_loop()
    total = await loop.run_in_executor(None, dao.get_total)
    return f"查询数据库中的内容：共有{total}条数据"

mytool = [get_sql,neo4j_query]
# 获取所有工具
async def get_all_tools():
    tools_1 = await initialize_tools()  
    async with streamablehttp_client(MCP_SERVICE_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_2 = await load_mcp_tools(session)
    tools = tools_1 + tools_2 + mytool
    return tools

# 获取当前 agent_tools.py 所在目录
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# 拼接 tempImage/01.png 的绝对路径
image_path = os.path.join(CURRENT_DIR, '..', 'tempImage', '03.png') 
async def run_agent(question: str):
    '''
        获取所有工具
    '''
    tools = await get_all_tools()
    agent = create_react_agent(model, tools)


    # 如果输入了图片等非文本内容，先调用工具去识别图片，并返回结果
    # === 如果有图片，先用通用识别工具生成描述 ===
    image_description = ""
    if image_path and os.path.exists(image_path):
        image_description = await recognitionPicture(image_path, tools)
        question = image_description

    # 注意：create_react_agent 期望输入是 {"messages": [HumanMessage(...)]}
    from langchain_core.messages import HumanMessage
    input_messages = [HumanMessage(content=question)]
    input_messages = input_messages[0].content
    print("输入的内容\n",input_messages)
    agent_response = await agent.ainvoke({"messages": input_messages})
    print(agent_response)
    # 提取最终回答
    final_answer = ""
    for msg in reversed(agent_response["messages"]):
        if isinstance(msg, AIMessage):
            final_answer = msg.content
            break

    return final_answer

# 定义运行智能体的异步函数
# async def run_agent(question: str):
#     async with streamablehttp_client("http://192.168.6.178:9000/mcp") as (read, write, _):
#         async with ClientSession(read, write) as session:
#             await session.initialize()
#             tools = await initialize_tools()
#             agent = create_react_agent(model, tools)
#             # query ='''
#             # 请帮我完成以下任务：

#             # 1. 查询 **日本东京** 未来5天的天气预报（包括每天的最高/最低气温、天气状况如晴/雨/阴等）。
#             # 2. 基于天气情况和“穷游”原则（预算有限、经济实惠、优先免费或低价景点），为我制定一份 **4天3晚的东京穷游旅游计划**。
#             # 3. 计划需包含：
#             # - 每日详细行程（上午、下午、晚上）
#             # - 推荐的免费或低价景点（如上野公园、浅草寺、代代木公园、皇居东御苑、东京都厅展望台等）
#             # - 推荐的平价美食（如便利店饭团、拉面店、定食屋、100日元寿司等，人均控制在1000日元以内）
#             # - 交通建议（优先使用地铁/公交，推荐购买“东京地铁24/48/72小时券”等省钱方案）
#             # - 根据天气提示是否需要带伞、薄外套或防晒用品
#             # - 预估每日总花费（住宿+餐饮+交通+门票，目标人均每天不超过8000日元）
#             # 4. 住宿建议：推荐便宜的胶囊旅馆、青年旅舍（如Khaosan、Nine Hours）或 Airbnb 共享房间，并说明大致价格。
#             # 5. 最后以清晰的 Markdown 格式输出完整计划。
#             #         '''


#             agent_response = await agent.ainvoke({"messages": question})
#             print(agent_response)
#             final_answer = ""
#             for msg in reversed(agent_response["messages"]):
#                 if isinstance(msg, AIMessage):
#                     final_answer = msg.content
#                     break

#             return final_answer

# #创建 Agent 函数
# def create_agent_executor(llm, tools):
#     """
#     创建 LangChain Agent Executor
#     """
#     prompt = ChatPromptTemplate.from_messages([
#         ("system", "你是一个智能助手，可以使用工具来回答用户的问题。"),
#         ("user", "{input}"),
#         MessagesPlaceholder(variable_name="agent_scratchpad"),
#     ])

#     agent = create_openai_tools_agent(
#         llm=llm,
#         tools=tools,
#         prompt=prompt,
#     )

#     agent_executor = AgentExecutor(
#         agent=agent,
#         tools=tools,
#         max_iterations=30,
#         verbose=True,  # 生产环境建议关闭
#     )

#     return agent_executor

# 与 deepseek api 建立连接


# #主入口：异步执行 Agent
# async def run_agent(question: str) -> dict:
#     """
#     执行 Agent 并返回结果
#     :param question: 用户输入问题
#     :return: 包含结果和额外信息的字典
#     """
#     # 初始化 LLM（Qwen-Plus）
#     llm = ChatOpenAI(
#         model="qwen-max-2025-01-25",
#         api_key=os.getenv("DASHSCOPE_API_KEY"),
#         base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
#         temperature=0.3,
#     )

#     # 初始化工具
#     tools = await initialize_tools()

#     # 创建执行器
#     agent_executor = create_agent_executor(llm, tools)
#     # question = "结合上天气情况，请帮我制定下成都的旅游计划和住宿计划以及乘车计划和注意事项，最好生成一个word文档给我吧，记得吧天气情况也加入文档"  # 用户提出请求
#     # 执行
#     result = await agent_executor.ainvoke({"input": question})
#     return result
# if __name__ == "__main__":
#     asyncio.run(run_agent(""))


