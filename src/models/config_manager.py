"""
应用配置管理。
使用 QSettings 存储非敏感的偏好设置。
"""

from PySide6.QtCore import QSettings

ORGANIZATION = "AI-Translation"
APPLICATION = "AI-Translation"

# 默认值
DEFAULT_MODEL = "deepseek-chat"
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 4096
DEFAULT_API_BASE_URL = "https://api.deepseek.com/v1"
DEFAULT_LANG_DIRECTION = "zh2en"  # "zh2en" | "en2zh"


class ConfigManager:
    """应用配置管理器，封装 QSettings 操作。"""

    def __init__(self):
        self._settings = QSettings(ORGANIZATION, APPLICATION)

    # ---- API 设置 ----

    @property
    def api_base_url(self) -> str:
        return self._settings.value("api/base_url", DEFAULT_API_BASE_URL)

    @api_base_url.setter
    def api_base_url(self, value: str):
        self._settings.setValue("api/base_url", value)

    @property
    def model(self) -> str:
        return self._settings.value("api/model", DEFAULT_MODEL)

    @model.setter
    def model(self, value: str):
        self._settings.setValue("api/model", value)

    @property
    def temperature(self) -> float:
        return float(self._settings.value("api/temperature", DEFAULT_TEMPERATURE))

    @temperature.setter
    def temperature(self, value: float):
        self._settings.setValue("api/temperature", value)

    @property
    def max_tokens(self) -> int:
        return int(self._settings.value("api/max_tokens", DEFAULT_MAX_TOKENS))

    @max_tokens.setter
    def max_tokens(self, value: int):
        self._settings.setValue("api/max_tokens", value)

    # ---- 语言方向 ----

    @property
    def lang_direction(self) -> str:
        return self._settings.value("lang/direction", DEFAULT_LANG_DIRECTION)

    @lang_direction.setter
    def lang_direction(self, value: str):
        self._settings.setValue("lang/direction", value)

    # ---- 窗口 ----

    @property
    def window_geometry(self) -> bytes | None:
        return self._settings.value("window/geometry")

    @window_geometry.setter
    def window_geometry(self, value: bytes):
        self._settings.setValue("window/geometry", value)

    @property
    def window_state(self) -> bytes | None:
        return self._settings.value("window/state")

    @window_state.setter
    def window_state(self, value: bytes):
        self._settings.setValue("window/state", value)

    # ---- 术语库 ----

    @property
    def glossary_path(self) -> str:
        return self._settings.value("glossary/path", "")

    @glossary_path.setter
    def glossary_path(self, value: str):
        self._settings.setValue("glossary/path", value)

    # ---- 工具方法 ----

    def reset_to_defaults(self):
        """重置所有设置为默认值。"""
        self._settings.clear()
