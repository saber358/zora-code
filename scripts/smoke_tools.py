"""工具本地验证：不经过 LLM，直接调用各工具函数，确认能正确执行。

说明：LangChain 1.x 中 @tool 返回 StructuredTool 对象，需用 .invoke(...) 调用。
"""

# sys：临时把 src 加入搜索路径
import sys

# 把 src 目录插入路径
sys.path.insert(0, "src")

# 导入待验证的工具
from coding_agent.tools.filesystem import list_dir, read_file
from coding_agent.tools.search import glob, grep
from coding_agent.tools.git import git_status

# 1. list_dir：列出当前目录（参数用字典形式传入）
print("=== list_dir ===")
print(list_dir.invoke({"path": "."}))
print()

# 2. read_file：读取 README.md 前 200 字符
print("=== read_file 前 200 字符 ===")
print(read_file.invoke({"path": "README.md"})[:200])
print()

# 3. glob：匹配源码文件
print("=== glob('src/**/*.py') ===")
print(glob.invoke({"pattern": "src/**/*.py"}))
print()

# 4. grep：在源码中搜索 class Settings
print("=== grep('class Settings', 'src') ===")
print(grep.invoke({"pattern": "class Settings", "path": "src"}))
print()

# 5. git_status：查看仓库状态（无参数工具，传空字典）
print("=== git_status ===")
print(git_status.invoke({}))
