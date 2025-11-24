import asyncio
import os
import sys
from typing import Optional
from contextlib import AsyncExitStack
from langchain_openai import ChatOpenAI
from mcp import ClientSession, StdioServerParameters
# from mcp.client.stdio import stdio_client
from langchain.prompts import ChatPromptTemplate,MessagesPlaceholder
from langchain.agents import create_openai_tools_agent, AgentExecutor
# from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_core.messages import HumanMessage

class Qwen():
    def __init__(self):
        # 初始化会话和客户端对象
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        # 构建大模型
        self.llm = ChatOpenAI(
            model="qwen-plus",
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            temperature=0.3,
        )
        # 构建模板
        self.prompt = self.prompt = ChatPromptTemplate.from_messages([
            ("system","你是一个有用的助手，可以使用工具来回答用户的问题。"),#系统提示
            ("user","{input}"),#用户的输入
            MessagesPlaceholder(#占位符，用于存放工具调用的结果
                variable_name="agent_scratchpad"
            )
        ])
    async def inference(self, question: str) -> str:
        try:
            # 简单调用 LLM（不使用 agent，先测试通）
            response = await self.llm.ainvoke([HumanMessage(content=question)])
            return response.content
        except Exception as e:
            return "抱歉，模型调用出错，请稍后再试。"

    async def close(self):
            await self.exit_stack.aclose()