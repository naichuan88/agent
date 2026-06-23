"""
意图分类Prompt模板测试

测试目标：
1. 验证Prompt模板包含必要的安全任务定义
2. 验证输出格式定义完整
3. 验证JSON Schema结构正确
"""



class TestIntentClassificationPrompt:
    """意图分类Prompt模板测试类"""

    def test_prompt_template_exists(self):
        """测试：Prompt模板常量存在"""
        from app.nodes.intent_router import INTENT_CLASSIFICATION_PROMPT

        assert INTENT_CLASSIFICATION_PROMPT is not None
        assert isinstance(INTENT_CLASSIFICATION_PROMPT, str)
        assert len(INTENT_CLASSIFICATION_PROMPT) > 0

    def test_prompt_contains_security_tasks_definition(self):
        """测试：Prompt包含安全任务定义"""
        from app.nodes.intent_router import INTENT_CLASSIFICATION_PROMPT

        required_security_tasks = [
            "渗透测试",
            "漏洞扫描",
            "资产发现",
            "目录扫描",
            "子域名收集",
            "端口扫描",
            "信息收集",
        ]

        for task in required_security_tasks:
            assert task in INTENT_CLASSIFICATION_PROMPT, f"缺少安全任务定义: {task}"

    def test_prompt_contains_intent_types(self):
        """测试：Prompt包含意图类型定义"""
        from app.nodes.intent_router import INTENT_CLASSIFICATION_PROMPT

        required_intent_types = ["security", "general", "unknown"]

        for intent_type in required_intent_types:
            assert intent_type in INTENT_CLASSIFICATION_PROMPT, f"缺少意图类型: {intent_type}"

    def test_prompt_contains_output_format(self):
        """测试：Prompt包含输出格式定义"""
        from app.nodes.intent_router import INTENT_CLASSIFICATION_PROMPT

        required_fields = ["intent", "target_asset", "confidence"]

        for field in required_fields:
            assert field in INTENT_CLASSIFICATION_PROMPT, f"缺少输出字段定义: {field}"

    def test_prompt_contains_json_example(self):
        """测试：Prompt包含JSON输出示例"""
        from app.nodes.intent_router import INTENT_CLASSIFICATION_PROMPT

        assert "{" in INTENT_CLASSIFICATION_PROMPT
        assert "}" in INTENT_CLASSIFICATION_PROMPT
        assert '"' in INTENT_CLASSIFICATION_PROMPT


class TestIntentOutputSchema:
    """意图分类输出Schema测试类"""

    def test_schema_exists(self):
        """测试：输出Schema存在"""
        from app.nodes.intent_router import INTENT_OUTPUT_SCHEMA

        assert INTENT_OUTPUT_SCHEMA is not None
        assert isinstance(INTENT_OUTPUT_SCHEMA, dict)

    def test_schema_has_required_fields(self):
        """测试：Schema包含必需字段"""
        from app.nodes.intent_router import INTENT_OUTPUT_SCHEMA

        required_fields = ["intent", "target_asset", "confidence"]
        properties = INTENT_OUTPUT_SCHEMA.get("properties", {})

        for field in required_fields:
            assert field in properties, f"Schema缺少字段: {field}"

    def test_schema_intent_field_valid(self):
        """测试：Schema的intent字段定义正确"""
        from app.nodes.intent_router import INTENT_OUTPUT_SCHEMA

        properties = INTENT_OUTPUT_SCHEMA.get("properties", {})
        intent_field = properties.get("intent", {})

        assert intent_field.get("type") == "string"
        assert "enum" in intent_field

        expected_enums = ["security", "general", "unknown"]
        actual_enums = intent_field.get("enum", [])
        for enum_val in expected_enums:
            assert enum_val in actual_enums, f"intent枚举缺少值: {enum_val}"

    def test_schema_target_asset_field_valid(self):
        """测试：Schema的target_asset字段定义正确"""
        from app.nodes.intent_router import INTENT_OUTPUT_SCHEMA

        properties = INTENT_OUTPUT_SCHEMA.get("properties", {})
        target_asset_field = properties.get("target_asset", {})

        assert target_asset_field.get("type") in ["string", "null", ["string", "null"]]
        assert "description" in target_asset_field

    def test_schema_confidence_field_valid(self):
        """测试：Schema的confidence字段定义正确"""
        from app.nodes.intent_router import INTENT_OUTPUT_SCHEMA

        properties = INTENT_OUTPUT_SCHEMA.get("properties", {})
        confidence_field = properties.get("confidence", {})

        assert confidence_field.get("type") == "number"
        assert "minimum" in confidence_field
        assert "maximum" in confidence_field
        assert confidence_field.get("minimum") == 0.0
        assert confidence_field.get("maximum") == 1.0

    def test_schema_required_fields_defined(self):
        """测试：Schema定义了必需字段"""
        from app.nodes.intent_router import INTENT_OUTPUT_SCHEMA

        required = INTENT_OUTPUT_SCHEMA.get("required", [])
        expected_required = ["intent", "target_asset", "confidence"]

        for field in expected_required:
            assert field in required, f"required列表缺少字段: {field}"


class TestSecurityTasksList:
    """安全任务列表测试类"""

    def test_security_tasks_list_exists(self):
        """测试：安全任务列表存在"""
        from app.nodes.intent_router import SECURITY_TASKS

        assert SECURITY_TASKS is not None
        assert isinstance(SECURITY_TASKS, list)
        assert len(SECURITY_TASKS) > 0

    def test_security_tasks_contains_required_tasks(self):
        """测试：安全任务列表包含必要任务"""
        from app.nodes.intent_router import SECURITY_TASKS

        required_tasks = [
            "渗透测试",
            "漏洞扫描",
            "资产发现",
            "目录扫描",
            "子域名收集",
            "端口扫描",
            "信息收集",
        ]

        for task in required_tasks:
            assert task in SECURITY_TASKS, f"安全任务列表缺少: {task}"


class TestPromptHelperFunctions:
    """Prompt辅助函数测试类"""

    def test_format_user_input_function_exists(self):
        """测试：格式化用户输入函数存在"""
        from app.nodes.intent_router import _format_prompt

        assert callable(_format_prompt)

    def test_format_user_input_returns_formatted_prompt(self):
        """测试：格式化函数返回正确格式的Prompt"""
        from app.nodes.intent_router import _format_prompt, INTENT_CLASSIFICATION_PROMPT

        user_input = "帮我扫描 example.com 的漏洞"
        result = _format_prompt(user_input)

        assert isinstance(result, str)
        assert INTENT_CLASSIFICATION_PROMPT in result
        assert user_input in result

    def test_format_user_input_handles_empty_input(self):
        """测试：格式化函数处理空输入"""
        from app.nodes.intent_router import _format_prompt

        result = _format_prompt("")

        assert isinstance(result, str)
        assert len(result) > 0
