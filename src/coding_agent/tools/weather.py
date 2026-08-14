"""示例工具：查询城市天气。

说明：这是工具编写的"范式样例"，演示了：
    1. 用 type hint 声明参数类型（city: str）
    2. 用 docstring 描述工具用途（供 LLM 理解何时调用）
    3. 返回字符串作为工具结果

P1 阶段将用 @tool 装饰器 + 元数据（risk/approval/schema）重写全部工具。
"""


def get_weather(city: str) -> str:
    """Get weather for a city.（查询指定城市的天气）

    参数：
        city : str —— 城市名称

    返回：
        str —— 天气描述文本（当前为固定演示文案，未接入真实天气 API）
    """
    # 返回固定文案，f-string 将 city 变量插入字符串
    return f"It's always sunny in {city}!"
