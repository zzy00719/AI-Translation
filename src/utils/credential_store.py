"""
Windows Credential Manager 封装。
使用 keyring 库安全存储/读取 API Key。
"""

import keyring
from keyring.errors import KeyringError

SERVICE_NAME = "AI-Translation-DeepSeek"
ACCOUNT_NAME = "api_key"


def store_api_key(api_key: str) -> bool:
    """将 API Key 存入 Windows Credential Manager。

    Args:
        api_key: DeepSeek API Key 字符串。

    Returns:
        存储是否成功。
    """
    try:
        keyring.set_password(SERVICE_NAME, ACCOUNT_NAME, api_key)
        return True
    except KeyringError as e:
        print(f"[CredentialStore] Failed to store API key: {e}")
        return False


def get_api_key() -> str | None:
    """从 Windows Credential Manager 读取 API Key。

    Returns:
        API Key 字符串，若不存在或读取失败则返回 None。
    """
    try:
        api_key = keyring.get_password(SERVICE_NAME, ACCOUNT_NAME)
        return api_key if api_key else None
    except KeyringError as e:
        print(f"[CredentialStore] Failed to retrieve API key: {e}")
        return None


def delete_api_key() -> bool:
    """删除存储的 API Key。

    Returns:
        删除是否成功。
    """
    try:
        keyring.delete_password(SERVICE_NAME, ACCOUNT_NAME)
        return True
    except KeyringError as e:
        print(f"[CredentialStore] Failed to delete API key: {e}")
        return False


def has_api_key() -> bool:
    """检查是否已存储 API Key。"""
    return get_api_key() is not None
