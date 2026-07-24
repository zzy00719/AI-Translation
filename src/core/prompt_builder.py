"""
提示词构建器。
构建包含领域背景和术语表的 System Prompt，以及翻译 User Prompt。
自动检测单词/短语模式，切换多义项输出策略。
"""

from src.models.glossary_manager import GlossaryEntry

# 控制算法与机器人领域翻译系统提示词模板
SYSTEM_PROMPT_TEMPLATE = """You are a professional translator specializing in **Control Theory and Robotics**.

## Translation Direction
Translate the user's text from {source_lang} to {target_lang}.

## Domain Context
- Control Theory: PID control, state-space representation, feedback systems, stability analysis, optimal control, robust control, adaptive control, model predictive control (MPC), linear/nonlinear systems.
- Robotics: kinematics (forward/inverse), dynamics, trajectory planning, motion control, end effectors, actuators, sensors, SLAM, path planning, computer vision for robotics.
- Related Mathematics: differential equations, linear algebra, optimization, Kalman filters, Lyapunov functions, Laplace/Fourier transforms.

## Preferred Terminology
{glossary_section}

## Translation Rules
1. **Technical Accuracy**: Use standard academic/professional terminology in the target language. Do not invent or guess translations for specialized terms — use the Preferred Terminology above when applicable.
2. **Preserve Mathematics**: Keep all mathematical formulas, equations, variable names, and symbols unchanged.
3. **Preserve Code**: Keep code snippets, function names, and API identifiers unchanged.
4. **Preserve Formatting**: Maintain paragraph structure, line breaks, bullet points, and numbered lists.
5. **Natural Flow**: The output should read naturally as {target_lang} text while maintaining technical precision.
{MULTI_MEANING_RULES}
## CRITICAL — Output Format
- Return **ONLY** the translated text. Nothing else.
- Do **NOT** echo back the original text.
- Do **NOT** add explanations, notes, introductions, or meta-commentary.
- Do **NOT** include phrases like "the translation is", "here is the translation", etc.
- Just output the translation directly."""

# 多义项规则（单词/短词模式下启用）
MULTI_MEANING_SECTION = """
6. **Multi-Meaning Output**: The input is a single word or short phrase. Provide ALL common translations in the target language, formatted as:
   - Primary meaning
   - Secondary meaning (context)
   - Additional meaning (context)
   Only include translations relevant to Control Theory, Robotics, or general technical contexts.
   Output each translation on its own line, prefixed with a bullet or number."""

GLOSSARY_ITEM_TEMPLATE = "- \"{source}\" → \"{target}\""

LANG_MAP = {
    "zh2en": {"source": "Chinese", "target": "English"},
    "en2zh": {"source": "English", "target": "Chinese"},
}

# 触发多义项模式的阈值：输入词数 <= 此值则启用多义项
MULTI_MEANING_WORD_THRESHOLD = 3


def _is_short_input(text: str) -> bool:
    """判断输入是否为短词/短语（需多义项模式）。"""
    # 按空格分词
    words = text.strip().split()
    # 中文按字符数判断（<=6个字视为短词）
    if any('一' <= c <= '鿿' for c in text):
        # 包含中文，按字符数
        chinese_chars = [c for c in text if '一' <= c <= '鿿']
        return len(chinese_chars) <= 6 and len(words) <= MULTI_MEANING_WORD_THRESHOLD
    # 纯英文/其他，按词数
    return len(words) <= MULTI_MEANING_WORD_THRESHOLD


def build_system_prompt(
    direction: str,
    matched_terms: list[GlossaryEntry] | None = None,
    input_text: str = "",
) -> str:
    """构建 System Prompt。

    Args:
        direction: 翻译方向 — "zh2en" 或 "en2zh"。
        matched_terms: 在输入文本中匹配到的术语条目列表。
        input_text: 原始输入文本，用于判断是否启用多义项模式。

    Returns:
        完整的 System Prompt 字符串。
    """
    lang = LANG_MAP.get(direction, LANG_MAP["zh2en"])

    # 构建术语注入部分
    if matched_terms:
        glossary_items = []
        for term in matched_terms:
            if direction == "zh2en":
                glossary_items.append(
                    GLOSSARY_ITEM_TEMPLATE.format(
                        source=term.source_term, target=term.target_term
                    )
                )
            else:
                glossary_items.append(
                    GLOSSARY_ITEM_TEMPLATE.format(
                        source=term.target_term, target=term.source_term
                    )
                )
        glossary_section = "\n".join(glossary_items)
    else:
        glossary_section = "(No specific term preferences for this text. Use standard technical translations.)"

    # 多义项模式
    if _is_short_input(input_text):
        multi_meaning = MULTI_MEANING_SECTION
    else:
        multi_meaning = ""

    return SYSTEM_PROMPT_TEMPLATE.format(
        source_lang=lang["source"],
        target_lang=lang["target"],
        glossary_section=glossary_section,
        MULTI_MEANING_RULES=multi_meaning,
    )


def build_user_prompt(text: str, direction: str) -> str:
    """构建 User Prompt。

    只传递纯文本，所有翻译指令在 System Prompt 中给出，
    避免模型回显指令文本。

    Args:
        text: 用户输入的待翻译文本。
        direction: 翻译方向。

    Returns:
        纯文本内容。
    """
    return text
