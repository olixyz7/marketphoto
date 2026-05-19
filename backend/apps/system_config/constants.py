# 系统内置配置键，不允许通过管理端删除
NON_DELETABLE_CONFIG_KEYS = frozenset(
    {
        "openai_image_size",
        "image_generation_provider",
        "openai_image_model",
        "openai_image_quality",
        "openai_image_output_format",
        "openai_image_input_fidelity",
    }
)
