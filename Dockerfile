FROM python:3.12-slim

# 从官方镜像引入与项目一致版本的 uv，用 uv 管理容器内环境与依赖
COPY --from=ghcr.io/astral-sh/uv:0.11.28 /uv /uvx /bin/

WORKDIR /app

# 编译字节码、复制链接模式，并禁止 uv 额外下载 Python（直接使用基础镜像中的 Python 3.12）
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# 先复制项目配置与锁文件，按 uv.lock 安装运行依赖与开发依赖（含 pytest），充分利用 Docker 层缓存
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project

# 再复制源码与测试代码，将项目本身安装进容器内虚拟环境
COPY src ./src
COPY tests ./tests
RUN uv sync --frozen

# 容器默认启动命令：不重新同步网络依赖，直接运行全部 pytest 测试
CMD ["uv", "run", "--no-sync", "pytest", "-q"]
