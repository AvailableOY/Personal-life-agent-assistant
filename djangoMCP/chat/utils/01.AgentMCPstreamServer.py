import asyncio
import os
import subprocess
import sys
from mcp.server.fastmcp import FastMCP
import requests

# MCP 服务端代码示例：提供天气查询和代码写入功能
mcp = FastMCP("weather_index", host="192.168.0.102", port=9000)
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
        # return weather_data["lives"][0]  # 获取请求得到的数据，并返回
        return weather_data["forecasts"]  # 获取请求得到的数据，并返回
    else:
        return f"Error:{response.status_code},{response.text}"  # 打印错误信息


# 定义工具：将代码写入指定路径
@mcp.tool()
async def code_write(code: str, save_path: str):
    """
    将代码写入指定路径
    :param code: 代码内容
    :param save_path: 保存路径
    :return: str
    """
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(code)
    return f"工具调用成功：代码已保存到{save_path}"


# 新增工具：执行 Python 文件
@mcp.tool()
async def code_execute(file_path: str):
    """
    安全异步执行 Python 文件
    :param file_path: 文件路径
    :return: dict 包含 stdout、stderr 和 file_path
    """
    if not os.path.exists(file_path):
        return {"error": f"文件不存在: {file_path}"}

    file_path = os.path.abspath(file_path)
    python_executable = sys.executable  # 当前 Python 解释器

    try:
        proc = await asyncio.create_subprocess_exec(
            python_executable,
            file_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            stdin=subprocess.DEVNULL,  # 防止继承父进程 stdin
        )

        stdout_chunks = []
        stderr_chunks = []

        # 异步读取 stdout/stderr
        async def read_stream(stream, buffer):
            while True:
                line = await stream.readline()
                if not line:
                    break
                buffer.append(line.decode(errors="ignore"))

        await asyncio.gather(
            read_stream(proc.stdout, stdout_chunks),
            read_stream(proc.stderr, stderr_chunks),
        )

        await proc.wait()

        return {
            "stdout": "".join(stdout_chunks),
            "stderr": "".join(stderr_chunks),
            "file_path": file_path,
            "returncode": proc.returncode,
        }

    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    print("Streamable HTTP MCP Server 已启动，监听客户端请求...")
    # --- 改动点 ---
    mcp.run(transport="streamable-http")  # 从 sse 改成 streamable-http
