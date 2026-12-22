# ==================================================================
# config.py — 应用配置
# ==================================================================
# 用途：集中定义应用设置和数据库连接地址。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 配置对象、连接地址
# 工作原理：
#   1. 用 Settings 组织配置项。
#   2. 通过 DB_URL 属性为数据库模块提供连接地址。
# ==================================================================

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # 定义数据库相关的环境变量，并给出默认值
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "123456"
    DB_NAME: str = "wlpj02_overseas_education_platform"
    DB_CHARSET: str = "utf8mb4"

    AMAP_KEY: str = ""

    DEEPSEEK_KEY: str = ""
    DEEPSEEK_URL: str = ""
    # 本机直连模型 API 被拦截时，LLM 出站走该代理（如 http://127.0.0.1:7897）；留空直连
    LLM_PROXY: str = ""

    EMAIL_FROM: str = ''
    EMAIL_PWD: str = ''
    EMAIL_HOST: str = 'smtp.qq.com'          # 👈 改了：163 → qq（发件人是 @qq.com 必须用 QQ 的 SMTP）
    EMAIL_PORT: int = 465                    # 👈 改了：25 → 465（QQ 的 SSL 端口）
    EMAIL_TO: str = ''                       # 👈 新增：收件人邮箱

    GIT_STATUS: str = "product"

    # 教务 / CRM 外部系统（留空则走本地表，见 docs/跨Agent契约.md 第 5 节）
    ACADEMIC_BASE_URL: str = ""
    ACADEMIC_TOKEN: str = ""
    CRM_BASE_URL: str = ""
    CRM_TOKEN: str = ""
    EXTERNAL_CONNECT_TIMEOUT: float = 2.0
    EXTERNAL_READ_TIMEOUT: float = 5.0
    EXTERNAL_RETRIES: int = 2

    # 配置读取 .env 文件
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"  # 忽略 .env 中未定义的额外变量
    )

    @property
    def DB_URL(self) -> str:
        """
        动态拼接数据库连接 URL
        这样在代码中调用 settings.DB_URL 时，会自动根据环境变量生成
        """
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )


# 实例化配置对象，供其他模块导入使用
settings = Settings()