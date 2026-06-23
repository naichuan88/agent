"""
重要性评分模块测试
测试 ImportanceScorer 和 RetentionPolicy 的功能
"""

from datetime import datetime, timedelta

import pytest

from app.memory.scoring import ImportanceScorer, RetentionPolicy


class TestImportanceScorer:
    """重要性评分器测试类"""

    def setup_method(self) -> None:
        """每个测试方法执行前初始化评分器"""
        self.scorer = ImportanceScorer()

    # ========== 10分测试用例 ==========

    def test_score_10_漏洞发现(self) -> None:
        """测试漏洞发现内容评分为10分"""
        content = "发现目标系统存在SQL注入漏洞"
        score = self.scorer.score(content, "observation")
        assert score == 10

    def test_score_10_关键决策(self) -> None:
        """测试关键决策内容评分为10分"""
        content = "关键决策：选择使用nmap进行端口扫描"
        score = self.scorer.score(content, "decision")
        assert score == 10

    def test_score_10_最终结果(self) -> None:
        """测试最终结果内容评分为10分"""
        content = "最终结果：渗透测试完成，发现3个高危漏洞"
        score = self.scorer.score(content, "result")
        assert score == 10

    def test_score_10_用户要求记住(self) -> None:
        """测试用户明确要求记住的内容评分为10分"""
        content = "请记住这个目标IP地址是192.168.1.100"
        score = self.scorer.score(content, "user_input")
        assert score == 10

    def test_score_10_确认漏洞(self) -> None:
        """测试确认漏洞内容评分为10分"""
        content = "已确认存在XSS跨站脚本漏洞"
        score = self.scorer.score(content, "observation")
        assert score == 10

    # ========== 7-9分测试用例 ==========

    def test_score_9_任务核心步骤(self) -> None:
        """测试任务核心步骤评分为9分"""
        content = "执行端口扫描完成，发现开放端口22、80、443"
        score = self.scorer.score(content, "tool_result")
        assert 7 <= score <= 9

    def test_score_8_重要工具调用(self) -> None:
        """测试重要工具调用结果评分为8分"""
        content = "nmap扫描结果：目标主机存活"
        score = self.scorer.score(content, "tool_result")
        assert 7 <= score <= 9

    def test_score_7_用户关键信息(self) -> None:
        """测试用户关键信息评分为7分"""
        content = "测试目标是学校官网，域名是www.school.edu.cn"
        score = self.scorer.score(content, "user_input")
        assert 7 <= score <= 9

    def test_score_7_测试执行(self) -> None:
        """测试执行相关内容评分为7分"""
        content = "正在进行目录扫描测试"
        score = self.scorer.score(content, "action")
        assert 7 <= score <= 9

    # ========== 4-6分测试用例 ==========

    def test_score_6_普通对话(self) -> None:
        """测试普通对话评分为4-6分"""
        content = "我需要先了解一下基本情况"
        score = self.scorer.score(content, "user_input")
        assert 4 <= score <= 6

    def test_score_5_常规工具调用(self) -> None:
        """测试常规工具调用评分为4-6分"""
        content = "尝试读取文件内容"
        score = self.scorer.score(content, "action")
        assert 4 <= score <= 6

    def test_score_4_任务进度更新(self) -> None:
        """测试任务进度更新评分为4-6分"""
        content = "正在进行中，请稍候"
        score = self.scorer.score(content, "status")
        assert 4 <= score <= 6

    # ========== 1-3分测试用例 ==========

    def test_score_3_问候语(self) -> None:
        """测试问候语评分为1-3分"""
        content = "你好，请问有什么可以帮助你的？"
        score = self.scorer.score(content, "greeting")
        assert 1 <= score <= 3

    def test_score_2_无关闲聊(self) -> None:
        """测试无关闲聊评分为1-3分"""
        content = "今天天气真不错，谢谢你的帮助"
        score = self.scorer.score(content, "chat")
        assert 1 <= score <= 3

    def test_score_1_系统提示(self) -> None:
        """测试系统提示评分为1-3分"""
        content = "再见，期待下次再见"
        score = self.scorer.score(content, "farewell")
        assert 1 <= score <= 3

    # ========== 边界情况测试 ==========

    def test_score_empty_content(self) -> None:
        """测试空内容返回默认分数"""
        content = ""
        score = self.scorer.score(content, "unknown")
        assert 1 <= score <= 10

    def test_score_whitespace_content(self) -> None:
        """测试纯空白内容返回默认分数"""
        content = "   \n\t  "
        score = self.scorer.score(content, "unknown")
        assert 1 <= score <= 10

    def test_score_long_content(self) -> None:
        """测试超长内容正常评分"""
        content = "发现漏洞：" + "测试数据" * 1000
        score = self.scorer.score(content, "observation")
        assert score == 10

    def test_score_mixed_keywords(self) -> None:
        """测试混合关键词内容取最高分"""
        content = "你好，发现了一个关键漏洞"
        score = self.scorer.score(content, "observation")
        assert score == 10

    def test_score_case_insensitive(self) -> None:
        """测试关键词匹配不区分大小写"""
        content = "发现SQL注入漏洞"
        score = self.scorer.score(content, "observation")
        assert score == 10

    # ========== 记忆类型影响测试 ==========

    def test_score_type_decision_boost(self) -> None:
        """测试decision类型获得加分"""
        content = "选择使用nmap工具"
        score = self.scorer.score(content, "decision")
        assert score >= 7

    def test_score_type_result_boost(self) -> None:
        """测试result类型获得加分"""
        content = "扫描完成"
        score = self.scorer.score(content, "result")
        assert score >= 7


class TestRetentionPolicy:
    """保留策略测试类"""

    def setup_method(self) -> None:
        """每个测试方法执行前初始化策略"""
        self.policy = RetentionPolicy()

    # ========== 永久保留测试 ==========

    def test_expiry_permanent_score_10(self) -> None:
        """测试10分永久保留"""
        expiry = self.policy.calculate_expiry(10)
        assert expiry is None

    def test_expiry_permanent_score_9(self) -> None:
        """测试9分永久保留"""
        expiry = self.policy.calculate_expiry(9)
        assert expiry is None

    def test_expiry_permanent_score_8(self) -> None:
        """测试8分永久保留"""
        expiry = self.policy.calculate_expiry(8)
        assert expiry is None

    # ========== 90天保留测试 ==========

    def test_expiry_90_days_score_7(self) -> None:
        """测试7分保留90天"""
        expiry = self.policy.calculate_expiry(7)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=90)
        assert abs((expiry_date - expected).total_seconds()) < 60

    def test_expiry_90_days_score_6(self) -> None:
        """测试6分保留90天"""
        expiry = self.policy.calculate_expiry(6)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=90)
        assert abs((expiry_date - expected).total_seconds()) < 60

    def test_expiry_90_days_score_5(self) -> None:
        """测试5分保留90天"""
        expiry = self.policy.calculate_expiry(5)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=90)
        assert abs((expiry_date - expected).total_seconds()) < 60

    # ========== 30天保留测试 ==========

    def test_expiry_30_days_score_4(self) -> None:
        """测试4分保留30天"""
        expiry = self.policy.calculate_expiry(4)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=30)
        assert abs((expiry_date - expected).total_seconds()) < 60

    def test_expiry_30_days_score_3(self) -> None:
        """测试3分保留30天"""
        expiry = self.policy.calculate_expiry(3)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=30)
        assert abs((expiry_date - expected).total_seconds()) < 60

    def test_expiry_30_days_score_2(self) -> None:
        """测试2分保留30天"""
        expiry = self.policy.calculate_expiry(2)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=30)
        assert abs((expiry_date - expected).total_seconds()) < 60

    def test_expiry_30_days_score_1(self) -> None:
        """测试1分保留30天"""
        expiry = self.policy.calculate_expiry(1)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=30)
        assert abs((expiry_date - expected).total_seconds()) < 60

    # ========== 边界情况测试 ==========

    def test_expiry_invalid_score_high(self) -> None:
        """测试超过10分的分数处理"""
        expiry = self.policy.calculate_expiry(15)
        assert expiry is None

    def test_expiry_invalid_score_low(self) -> None:
        """测试低于1分的分数处理"""
        expiry = self.policy.calculate_expiry(0)
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=30)
        assert abs((expiry_date - expected).total_seconds()) < 60

    def test_expiry_iso_format(self) -> None:
        """测试返回的日期格式为ISO 8601"""
        expiry = self.policy.calculate_expiry(5)
        assert expiry is not None
        try:
            datetime.fromisoformat(expiry)
        except ValueError:
            pytest.fail(f"日期格式不是有效的ISO 8601格式: {expiry}")

    # ========== 集成测试 ==========

    def test_integration_scorer_and_policy(self) -> None:
        """测试评分器和保留策略的集成"""
        scorer = ImportanceScorer()
        policy = RetentionPolicy()

        content = "发现目标系统存在严重的安全漏洞"
        score = scorer.score(content, "observation")
        expiry = policy.calculate_expiry(score)

        assert score == 10
        assert expiry is None

    def test_integration_low_score_expiry(self) -> None:
        """测试低分内容的保留期限"""
        scorer = ImportanceScorer()
        policy = RetentionPolicy()

        content = "你好，再见"
        score = scorer.score(content, "greeting")
        expiry = policy.calculate_expiry(score)

        assert 1 <= score <= 3
        assert expiry is not None
        expiry_date = datetime.fromisoformat(expiry)
        expected = datetime.now() + timedelta(days=30)
        assert abs((expiry_date - expected).total_seconds()) < 60
