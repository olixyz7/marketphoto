import re

from django.db import transaction

from .models import PromptTemplate

_VAR_PATTERN = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def render_prompt(template: str, variables: dict[str, str]) -> str:
    """将模板中的 {{key}} 替换为变量值。"""

    def replacer(match: re.Match) -> str:
        key = match.group(1)
        return str(variables.get(key, match.group(0)))

    return _VAR_PATTERN.sub(replacer, template)


@transaction.atomic
def enforce_single_active_global_template(template: PromptTemplate) -> None:
    """全局模板（无类目）同时只能有一个启用。"""
    if template.category_id is not None or not template.is_active:
        return
    PromptTemplate.objects.filter(category__isnull=True, is_active=True).exclude(
        pk=template.pk
    ).update(is_active=False)
