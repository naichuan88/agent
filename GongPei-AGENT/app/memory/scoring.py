"""
重要性评分模块
提供记忆内容的重要性评分和保留策略计算功能
"""

from datetime import datetime, timedelta
from typing import Optional


class ImportanceScorer:
    """
    重要性评分器
    
    根据内容关键词和记忆类型评估记忆的重要性分数（1-10分）
    """

    def __init__(self) -> None:
        """初始化评分器，定义关键词规则"""
        self.score_10_keywords = [
            "漏洞", "关键决策", "最终结果", "重要发现",
            "请记住", "记住这个", "必须记住", "关键发现",
            "已确认", "确认存在", "高危", "严重漏洞"
        ]
        
        self.score_7_9_keywords = [
            "扫描", "测试", "执行", "完成", "结果",
            "目标", "域名", "IP地址", "端口", "主机",
            "攻击", "渗透", "安全", "配置", "发现开放",
            "存活", "开放端口",
            "我叫", "我的名字", "我是", "名字", "姓名",
            "称呼", "邮箱", "电话", "手机号", "地址",
        ]
        
        self.score_4_6_keywords = [
            "正在", "进行中", "尝试", "普通",
            "需要", "准备", "开始", "了解", "读取"
        ]
        
        self.score_1_3_keywords = [
            "你好", "谢谢", "再见", "问候", "闲聊",
            "天气", "期待", "帮助", "稍候"
        ]
        
        self.type_boost = {
            "decision": 2,
            "result": 2,
            "observation": 1,
            "tool_result": 0,
            "user_input": 0,
            "action": 0,
            "status": 0,
            "greeting": -2,
            "chat": -2,
            "farewell": -2
        }

    def score(self, content: str, memory_type: str) -> int:
        """
        评估记忆内容的重要性分数
        
        参数:
            content: 记忆内容文本
            memory_type: 记忆类型（如 decision、result、observation 等）
        
        返回:
            重要性分数（1-10分）
        
        说明:
            评分规则：
            - 10分：用户明确要求记住、关键决策点、最终结果、漏洞发现
            - 7-9分：任务核心步骤、重要工具调用结果、用户关键信息
            - 4-6分：普通对话、常规工具调用、任务进度更新
            - 1-3分：问候语、无关闲聊、系统提示、错误重试
        """
        if not content or not content.strip():
            return self._get_default_score(memory_type)
        
        content_stripped = content.strip()
        if content_stripped.endswith("？") or content_stripped.endswith("?"):
            return 1
        
        content_lower = content.lower()
        
        base_score = self._calculate_base_score(content_lower)
        
        type_adjustment = self.type_boost.get(memory_type, 0)
        
        final_score = base_score + type_adjustment
        
        return max(1, min(10, final_score))

    def _calculate_base_score(self, content: str) -> int:
        """
        根据内容关键词计算基础分数
        
        参数:
            content: 已转换为小写的内容文本
        
        返回:
            基础分数（1-10分）
        """
        if any(keyword in content for keyword in self.score_10_keywords):
            return 10
        
        if any(keyword in content for keyword in self.score_7_9_keywords):
            if "完成" in content or "结果" in content:
                return 9
            elif "扫描" in content or "测试" in content or "执行" in content:
                return 8
            return 7
        
        if any(keyword in content for keyword in self.score_4_6_keywords):
            if "正在" in content or "进行中" in content:
                return 4
            return 5
        
        if any(keyword in content for keyword in self.score_1_3_keywords):
            if "你好" in content or "再见" in content:
                return 2
            return 3
        
        return 5

    def _get_default_score(self, memory_type: str) -> int:
        """
        获取空内容的默认分数
        
        参数:
            memory_type: 记忆类型
        
        返回:
            默认分数（1-10分）
        """
        type_default = {
            "decision": 7,
            "result": 7,
            "observation": 5,
            "tool_result": 5,
            "user_input": 4,
            "action": 4,
            "status": 3,
            "greeting": 2,
            "chat": 2,
            "farewell": 1
        }
        return type_default.get(memory_type, 3)


class RetentionPolicy:
    """
    保留策略计算器
    
    根据重要性分数计算记忆的过期时间
    """

    def __init__(self) -> None:
        """初始化保留策略配置"""
        self.permanent_threshold = 8
        self.long_term_days = 90
        self.short_term_days = 30

    def calculate_expiry(self, importance: int) -> Optional[str]:
        """
        计算记忆的过期时间
        
        参数:
            importance: 重要性分数（1-10分）
        
        返回:
            过期时间的ISO 8601格式字符串，永久保留返回None
        
        说明:
            保留规则：
            - ≥8分：永久保留（返回None）
            - 5-7分：保留90天
            - ≤4分：保留30天
        """
        if importance >= self.permanent_threshold:
            return None
        
        if importance >= 5:
            days = self.long_term_days
        else:
            days = self.short_term_days
        
        expiry_date = datetime.now() + timedelta(days=days)
        
        return expiry_date.isoformat()
