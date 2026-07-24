"""
DeepSeek API 客户端封装。
使用 OpenAI 兼容接口，从 Windows Credential Manager 获取 API Key。
"""

from openai import OpenAI

from src.utils.credential_store import get_api_key


class DeepSeekClient:
    """DeepSeek API 客户端。"""

    # 可用模型
    MODELS = [
        "deepseek-chat",
        "deepseek-reasoner",
    ]

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.deepseek.com/v1",
        model: str = "deepseek-chat",
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ):
        """初始化 DeepSeek 客户端。

        Args:
            api_key: API Key，若不提供则从 Credential Manager 读取。
            base_url: API Base URL。
            model: 模型名称。
            temperature: 采样温度 (0-2)。
            max_tokens: 最大输出 token 数。
        """
        self._api_key = api_key or get_api_key()
        self._base_url = base_url
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        """延迟初始化 OpenAI client。"""
        if self._client is None:
            self._client = OpenAI(
                api_key=self._api_key,
                base_url=self._base_url,
            )
        return self._client

    def test_connection(self) -> tuple[bool, str]:
        """测试 API 连接是否正常。

        Returns:
            (success, message)
        """
        if not self._api_key:
            return False, "API Key 未设置，请在设置中配置。"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello, reply with 'OK' only."}],
                max_tokens=10,
                temperature=0.0,
            )
            return True, f"连接成功！模型: {response.model}"
        except Exception as e:
            return False, f"连接失败: {str(e)}"

    def chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, dict]:
        """发送 Chat Completion 请求。

        Args:
            system_prompt: 系统提示词。
            user_message: 用户消息。
            temperature: 覆盖默认 temperature。
            max_tokens: 覆盖默认 max_tokens。

        Returns:
            (response_text, usage_info)

        Raises:
            ValueError: API Key 未设置。
            RuntimeError: API 调用失败。
        """
        if not self._api_key:
            raise ValueError("API Key 未设置。请在设置中配置 DeepSeek API Key。")

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
            )

            content = response.choices[0].message.content or ""
            usage = {
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
                "model": response.model,
            }

            return content.strip(), usage

        except Exception as e:
            raise RuntimeError(f"API 调用失败: {str(e)}") from e

    def update_api_key(self, api_key: str):
        """更新 API Key。"""
        self._api_key = api_key
        self._client = None  # 重置 client，用新 Key 重建
