import asyncio
import os
import sys
from typing import Generator, Optional
from contextlib import AsyncExitStack
from langchain_openai import ChatOpenAI
from mcp import ClientSession, StdioServerParameters
# from mcp.client.stdio import stdio_client
from langchain.prompts import ChatPromptTemplate,MessagesPlaceholder
from langchain.agents import create_openai_tools_agent, AgentExecutor
# from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_core.messages import HumanMessage,AIMessage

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
        self.prompt = ChatPromptTemplate.from_messages([
            ("system","你是一个有用的助手，可以使用工具来回答用户的问题。"),#系统提示
            ("user","{input}"),#用户的输入
            MessagesPlaceholder(#占位符，用于存放工具调用的结果
                variable_name="agent_scratchpad"
            )
        ])
    def inference(self, question: str) -> str:
        try:
            # 简单调用 LLM（不使用 agent，先测试通）
            print(question)
            response = self.llm.invoke([HumanMessage(content=question)])
            return response.content
        except Exception as e:
            return "抱歉，模型调用出错，请稍后再试。"
    # 新增：同步流式推理方法（返回生成器）
    def _convert_to_langchain_messages(self, messages):
        """将 [{"role": "user", "content": "..."}, ...] 转为 LangChain Message 对象"""
        langchain_msgs = []
        for msg in messages:
            if msg["role"] == "user":
                langchain_msgs.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_msgs.append(AIMessage(content=msg["content"]))
        return langchain_msgs
    def stream_inference(self, messages: list) -> Generator[str, None, None]:
        """支持多轮对话的流式推理"""
        langchain_msgs = self._convert_to_langchain_messages(messages)

        async def _run_stream():
            async for chunk in self.llm.astream(langchain_msgs):
                if chunk.content:
                    yield chunk.content

        # 同步驱动异步生成器
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        async_gen = _run_stream()
        while True:
            try:
                chunk = loop.run_until_complete(async_gen.__anext__())
                yield chunk
            except StopAsyncIteration:
                break
            except Exception as e:
                print(f"流式生成异常: {e}")
                break      
    async def close(self):
            await self.exit_stack.aclose()