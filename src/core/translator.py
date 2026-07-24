"""
翻译编排器。
协调术语匹配 → 提示词构建 → API 调用 → 结果返回的完整翻译流程。
"""

from src.core.deepseek_client import DeepSeekClient
from src.core.prompt_builder import build_system_prompt, build_user_prompt
from src.models.glossary_manager import GlossaryManager


class TranslationResult:
    """翻译结果。"""

    def __init__(self, translated_text: str, usage: dict, matched_terms_count: int):
        self.translated_text = translated_text
        self.usage = usage  # {"prompt_tokens", "completion_tokens", "total_tokens", "model"}
        self.matched_terms_count = matched_terms_count


class Translator:
    """翻译编排器。"""

    def __init__(
        self,
        client: DeepSeekClient,
        glossary_manager: GlossaryManager,
        max_retries: int = 2,
    ):
        self._client = client
        self._glossary = glossary_manager
        self._max_retries = max_retries

    def translate(self, text: str, direction: str = "zh2en") -> TranslationResult:
        """执行翻译。

        Args:
            text: 待翻译文本。
            direction: 翻译方向 — "zh2en" 或 "en2zh"。

        Returns:
            TranslationResult 对象。

        Raises:
            RuntimeError: 所有重试均失败时抛出。
        """
        # 1. 扫描文本中的匹配术语
        matched_terms = self._glossary.find_matches_in_text(text)

        # 2. 构建提示词（传入原文以检测词/短语模式）
        system_prompt = build_system_prompt(direction, matched_terms, input_text=text)
        user_prompt = build_user_prompt(text, direction)

        # 3. 调用 API（含重试）
        last_error = None
        for attempt in range(1 + self._max_retries):
            try:
                response_text, usage = self._client.chat(
                    system_prompt=system_prompt,
                    user_message=user_prompt,
                )
                return TranslationResult(
                    translated_text=response_text,
                    usage=usage,
                    matched_terms_count=len(matched_terms),
                )
            except (ValueError, RuntimeError) as e:
                last_error = e
                if attempt < self._max_retries:
                    continue
                break

        raise RuntimeError(f"翻译失败，已重试 {self._max_retries} 次: {last_error}")
