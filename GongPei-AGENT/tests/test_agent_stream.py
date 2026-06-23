"""
Agent 流式输出功能测试模块
测试 SimpleAgent 的 streamInvoke 方法的流式事件产出
使用 stream_mode="updates" + version="v2" 格式
"""

import os
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from app.agent import SimpleAgent


def _make_v2_chunk(node_name: str, node_output: dict, ns: tuple = ()) -> dict:
    """构造 v2 格式的 updates stream chunk"""
    return {
        "type": "updates",
        "data": {node_name: node_output},
        "ns": ns,
    }


class TestSimpleAgent流式输出基本功能:
    """测试 streamInvoke 方法的基本功能"""

    def test_streamInvoke返回生成器(self):
        """
        测试 streamInvoke 返回可迭代的生成器对象

        Given: Agent 已初始化，且 graph.stream 返回空列表
        When: 调用 streamInvoke 方法
        Then: 返回一个可迭代的生成器对象
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = []

                    gen = agent.streamInvoke("测试消息", "test-thread")

                    assert hasattr(gen, '__iter__')
                    events = list(gen)
                    assert events == []

    def test_streamInvoke产出节点开始结束事件(self):
        """
        测试每个节点产出 node_start 和 node_end 事件

        Given: graph.stream 返回包含 AIMessage 的 v2 格式 chunk
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出 node_start、message、node_end 事件序列
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg = AIMessage(content="任务完成")

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("general_react", {"messages": [ai_msg]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    event_types = [e["type"] for e in events]
                    assert event_types == ["node_start", "message", "node_end"]

    def test_streamInvoke产出思考事件(self):
        """
        测试 AI 消息同时包含内容和工具调用时产出 message 事件

        Given: graph.stream 返回 agent 节点产生的 AIMessage（含 content 和 tool_calls）
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出 type 为 "message" 的事件，内容正确
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg = AIMessage(
                    content="我需要帮你写一个文件",
                    tool_calls=[{
                        "name": "write_file_tool",
                        "args": {"file_path": "/test.txt"},
                        "id": "call_1"
                    }]
                )

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("general_react", {"messages": [ai_msg]}),
                    ]

                    events = list(agent.streamInvoke("写一个文件", "test-thread"))

                    thinking_events = [e for e in events if e["type"] == "message"]
                    assert len(thinking_events) == 1
                    assert "帮你写一个文件" in thinking_events[0]["content"]

    def test_streamInvoke产出工具调用事件(self):
        """
        测试 AI 消息包含工具调用时产出 tool_call 事件

        Given: graph.stream 返回 agent 节点产生的 AIMessage（含 tool_calls）
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出 type 为 "tool_call" 的事件，包含 name、args、id
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg = AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "bash_tool",
                        "args": {"command": "ls"},
                        "id": "call_2"
                    }]
                )

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("general_react", {"messages": [ai_msg]}),
                    ]

                    events = list(agent.streamInvoke("列出文件", "test-thread"))

                    tool_events = [e for e in events if e["type"] == "tool_call"]
                    assert len(tool_events) == 1
                    assert tool_events[0]["name"] == "bash_tool"
                    assert tool_events[0]["args"] == {"command": "ls"}
                    assert tool_events[0]["id"] == "call_2"

    def test_streamInvoke产出工具结果事件(self):
        """
        测试工具节点执行完成后产出 tool_result 事件

        Given: graph.stream 返回 tools 节点产生的 ToolMessage
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出 type 为 "tool_result" 的事件，包含 content 和 tool_call_id
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                tool_msg = ToolMessage(content="执行成功", tool_call_id="call_3")

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("tools", {"messages": [tool_msg]}),
                    ]

                    events = list(agent.streamInvoke("运行命令", "test-thread"))

                    result_events = [e for e in events if e["type"] == "tool_result"]
                    assert len(result_events) == 1
                    assert result_events[0]["content"] == "执行成功"
                    assert result_events[0]["tool_call_id"] == "call_3"

    def test_streamInvoke产出最终响应事件(self):
        """
        测试 AI 消息只有内容没有工具调用时产出 message 事件

        Given: graph.stream 返回 agent 节点产生的不含 tool_calls 的 AIMessage
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出 type 为 "message" 的事件
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg = AIMessage(content="任务已完成，文件已写入。")

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("general_react", {"messages": [ai_msg]}),
                    ]

                    events = list(agent.streamInvoke("完成任务", "test-thread"))

                    response_events = [e for e in events if e["type"] == "message"]
                    assert len(response_events) == 1
                    assert "任务已完成" in response_events[0]["content"]

    def test_streamInvoke空内容时产出占位思考(self):
        """
        测试 AI 消息内容为空但有工具调用时产出占位思考事件

        Given: graph.stream 返回 agent 节点产生的 content 为空但有 tool_calls 的 AIMessage
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出占位 message 事件，告知用户正在调用什么工具
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg = AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "bash_tool",
                        "args": {},
                        "id": "call_4"
                    }]
                )

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("general_react", {"messages": [ai_msg]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    thinking_events = [e for e in events if e["type"] == "message"]
                    assert len(thinking_events) == 1
                    assert "bash_tool" in thinking_events[0]["content"]
                    tool_events = [e for e in events if e["type"] == "tool_call"]
                    assert len(tool_events) == 1

    def test_streamInvoke事件包含node字段(self):
        """
        测试 message/tool_call/tool_result 事件包含 node 字段

        Given: graph.stream 返回包含消息的 v2 chunk
        When: 迭代 streamInvoke 产生的事件
        Then: 事件应包含 node 字段，值为节点名称
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg = AIMessage(content="测试响应")

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("general_react", {"messages": [ai_msg]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    msg_events = [e for e in events if e["type"] == "message"]
                    assert len(msg_events) == 1
                    assert msg_events[0]["node"] == "general_react"

    def test_streamInvoke无消息节点产出开始结束(self):
        """
        测试节点输出不包含 messages 时仍产出 node_start 和 node_end

        Given: graph.stream 返回不含 messages 的节点输出
        When: 迭代 streamInvoke 产生的事件
        Then: 应该产出 node_start 和 node_end 事件
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("intent_router", {"intent": "security"}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    event_types = [e["type"] for e in events]
                    assert event_types == ["node_start", "node_end"]

    def test_streamInvoke节点显示名称(self):
        """
        测试 node_start/node_end 事件包含 display_name

        Given: graph.stream 返回已知节点的 v2 chunk
        When: 迭代 streamInvoke 产生的事件
        Then: node_start 事件应包含正确的 display_name
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("threat_modeling", {"messages": [AIMessage(content="分析结果")]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    start_events = [e for e in events if e["type"] == "node_start"]
                    assert len(start_events) == 1
                    assert start_events[0]["display_name"] == "威胁建模"
                    assert start_events[0]["node"] == "threat_modeling"


class TestSimpleAgent流式输出增量消息:
    """测试 streamInvoke 方法的生成器节点增量消息检测"""

    def test_同msg_id的更新只输出增量(self):
        """
        测试同一 msg_id 的消息更新时只输出新增内容

        Given: graph.stream 返回同一节点两次 yield，msg_id 相同，内容递增
        When: 迭代 streamInvoke 产生的事件
        Then: 第二次 message 事件只包含新增内容（增量）
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                msg_id = "tm_stream_test"
                partial_msg = AIMessage(content="攻击面分析：目标暴露了Web入口", id=msg_id)
                full_msg = AIMessage(content="攻击面分析：目标暴露了Web入口和登录表单", id=msg_id)

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("threat_modeling", {"messages": [partial_msg]}),
                        _make_v2_chunk("threat_modeling", {"messages": [full_msg]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    msg_events = [e for e in events if e["type"] == "message"]
                    assert len(msg_events) == 2
                    assert msg_events[0]["content"] == "攻击面分析：目标暴露了Web入口"
                    assert msg_events[1]["content"] == "和登录表单"

    def test_不同msg_id的消息完整输出(self):
        """
        测试不同 msg_id 的消息正常完整输出，不做增量检测

        Given: graph.stream 返回两个不同 msg_id 的消息
        When: 迭代 streamInvoke 产生的事件
        Then: 两个 message 事件都包含完整内容
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                msg1 = AIMessage(content="侦察完成", id="msg_001")
                msg2 = AIMessage(content="威胁分析完成", id="msg_002")

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("default_recon", {"messages": [msg1]}),
                        _make_v2_chunk("threat_modeling", {"messages": [msg2]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    msg_events = [e for e in events if e["type"] == "message"]
                    assert len(msg_events) == 2
                    assert msg_events[0]["content"] == "侦察完成"
                    assert msg_events[1]["content"] == "威胁分析完成"

    def test_增量检测多次更新(self):
        """
        测试同一 msg_id 的多次增量更新

        Given: graph.stream 返回同一节点三次 yield，内容逐步增长
        When: 迭代 streamInvoke 产生的事件
        Then: 每次 message 事件只包含新增内容
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                msg_id = "rg_stream_test"
                msg1 = AIMessage(content="# 报告\n## 1. 封面", id=msg_id)
                msg2 = AIMessage(content="# 报告\n## 1. 封面\n## 2. 摘要", id=msg_id)
                msg3 = AIMessage(content="# 报告\n## 1. 封面\n## 2. 摘要\n## 3. 漏洞", id=msg_id)

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("report_generator", {"messages": [msg1]}),
                        _make_v2_chunk("report_generator", {"messages": [msg2]}),
                        _make_v2_chunk("report_generator", {"messages": [msg3]}),
                    ]

                    events = list(agent.streamInvoke("测试", "test-thread"))

                    msg_events = [e for e in events if e["type"] == "message"]
                    assert len(msg_events) == 3
                    assert msg_events[0]["content"] == "# 报告\n## 1. 封面"
                    assert msg_events[1]["content"] == "\n## 2. 摘要"
                    assert msg_events[2]["content"] == "\n## 3. 漏洞"


class TestSimpleAgent流式输出多步骤:
    """测试 streamInvoke 方法的多步骤流式输出"""

    def test_streamInvoke处理多轮工具调用(self):
        """
        测试 agent->tools->agent->tools->agent 多步骤完整流程

        Given: graph.stream 返回两轮 agent->tools 交互加最终回复
        When: 迭代 streamInvoke 产生的事件
        Then: 事件的类型序列应该包含 node_start/node_end 包裹
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                ai_msg_1 = AIMessage(
                    content="第一步思考",
                    tool_calls=[{
                        "name": "write_file_tool",
                        "args": {"file_path": "/a.txt"},
                        "id": "call_a"
                    }]
                )
                tool_msg_1 = ToolMessage(content="文件写入成功", tool_call_id="call_a")
                ai_msg_2 = AIMessage(
                    content="继续思考",
                    tool_calls=[{
                        "name": "bash_tool",
                        "args": {"command": "ls"},
                        "id": "call_b"
                    }]
                )
                tool_msg_2 = ToolMessage(content="命令执行成功", tool_call_id="call_b")
                ai_msg_3 = AIMessage(content="全部完成")

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = [
                        _make_v2_chunk("agent", {"messages": [ai_msg_1]}),
                        _make_v2_chunk("tools", {"messages": [tool_msg_1]}),
                        _make_v2_chunk("agent", {"messages": [ai_msg_2]}),
                        _make_v2_chunk("tools", {"messages": [tool_msg_2]}),
                        _make_v2_chunk("agent", {"messages": [ai_msg_3]}),
                    ]

                    events = list(agent.streamInvoke("复杂任务", "test-thread"))

                    event_types = [e["type"] for e in events]
                    assert event_types == [
                        "node_start", "message", "tool_call", "node_end",
                        "node_start", "tool_result", "node_end",
                        "node_start", "message", "tool_call", "node_end",
                        "node_start", "tool_result", "node_end",
                        "node_start", "message", "node_end",
                    ]

    def test_streamInvoke传递正确的threadId(self):
        """
        测试 streamInvoke 将 thread_id 正确传递给 graph.stream

        Given: Agent 已初始化
        When: 使用指定的 thread_id 调用 streamInvoke
        Then: graph.stream 的 config 参数中应包含正确的 thread_id
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = []

                    list(agent.streamInvoke("测试", "custom-thread-999"))

                    call_kwargs = mock_stream.call_args
                    config = call_kwargs[1]["config"]
                    assert config["configurable"]["thread_id"] == "custom-thread-999"

    def test_streamInvoke使用updates模式和v2(self):
        """
        测试 streamInvoke 传递 stream_mode="updates" 和 version="v2" 给 graph.stream

        Given: Agent 已初始化
        When: 调用 streamInvoke
        Then: graph.stream 应收到 stream_mode="updates" 和 version="v2"
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.return_value = []

                    list(agent.streamInvoke("测试", "test-thread"))

                    call_kwargs = mock_stream.call_args
                    stream_mode = call_kwargs[1].get("stream_mode")
                    assert stream_mode == "updates"
                    assert call_kwargs[1].get("version") == "v2"


class TestSimpleAgent流式输出兼容性:
    """测试 streamInvoke 与原有 invoke 方法的兼容性"""

    def test_invoke方法保持不变(self):
        """
        测试原有的 invoke 方法不受 streamInvoke 新增的影响

        Given: Agent 已初始化
        When: 调用原有的 invoke 方法
        Then: invoke 方法仍然正常工作
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "invoke") as mock_graph_invoke:
                    mock_graph_invoke.return_value = {
                        "messages": [AIMessage(content="测试响应")]
                    }

                    result = agent.invoke("测试消息", "test-thread")

                    assert "messages" in result
                    assert mock_graph_invoke.called


class TestSimpleAgent流式输出异常处理:
    """测试 streamInvoke 方法的异常处理"""

    def test_streamInvoke传播图流异常(self):
        """
        测试 graph.stream 抛出异常时 streamInvoke 正确传播异常

        Given: graph.stream 配置为抛出异常
        When: 迭代 streamInvoke
        Then: 异常应该向上传播
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()

                agent = SimpleAgent()

                with patch.object(agent.graph, "stream") as mock_stream:
                    mock_stream.side_effect = RuntimeError("网络连接中断")

                    with pytest.raises(RuntimeError, match="网络连接中断"):
                        list(agent.streamInvoke("测试", "test-thread"))


class TestGetMessageType误判修复:
    """
    BUG2 修复测试：_get_message_type 不应将 AI_RESPONSE_NODES 中的节点输出误判为 error

    Given: threat_modeling 节点输出包含"异常"关键词的正常内容
    When: 调用 _get_message_type 判断消息类型
    Then: 应返回 "ai_response" 而非 "error"
    """

    def test_威胁建模节点包含异常关键词不误判(self):
        """threat_modeling 在 _AI_RESPONSE_NODES 中，应优先判定为 ai_response"""
        from app.agent import _get_message_type

        result = _get_message_type("threat_modeling", "威胁建模出现异常，请稍后重试")
        assert result == "ai_response", "threat_modeling 节点输出不应被误判为 error"

    def test_渗透测试节点包含错误关键词不误判(self):
        """pentest_react 在 _AI_RESPONSE_NODES 中，应优先判定为 ai_response"""
        from app.agent import _get_message_type

        result = _get_message_type("pentest_react", "执行命令失败，请检查参数")
        assert result == "ai_response", "pentest_react 节点输出不应被误判为 error"

    def test_通用对话节点包含超时关键词不误判(self):
        """general_react 在 _AI_RESPONSE_NODES 中，应优先判定为 ai_response"""
        from app.agent import _get_message_type

        result = _get_message_type("general_react", "请求超时，请重试")
        assert result == "ai_response", "general_react 节点输出不应被误判为 error"

    def test_非AI节点包含异常关键词判为error(self):
        """非 _AI_RESPONSE_NODES 的节点，包含错误关键词应判为 error"""
        from app.agent import _get_message_type

        result = _get_message_type("unknown_node", "系统异常")
        assert result == "error", "非 AI_RESPONSE 节点包含错误关键词应判为 error"

    def test_非AI节点无错误关键词判为ai_response(self):
        """非 _AI_RESPONSE_NODES 的节点，无错误关键词应判为 ai_response"""
        from app.agent import _get_message_type

        result = _get_message_type("unknown_node", "正常输出内容")
        assert result == "ai_response"

    def test_侦察聚合节点判为system_data(self):
        """recon_aggregator 在 _SYSTEM_DATA_NODES 中，应判为 system_data"""
        from app.agent import _get_message_type

        result = _get_message_type("recon_aggregator", "扫描结果汇总")
        assert result == "system_data"


class TestTokenNodes去重修复:
    """
    BUG1 修复测试：已通过 token 流输出的节点，updates 流中不应重复输出

    Given: threat_modeling 节点已通过 messages 流完整输出
    When: updates 流发送完整内容
    Then: _process_updates_chunk 应跳过重复内容
    """

    def _make_agent(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                return SimpleAgent()

    def test_token节点updates流跳过重复内容(self):
        """
        threat_modeling 已通过 token 流输出，updates 流中应跳过

        Given: token_nodes 包含 threat_modeling，emitted_len 记录了已输出长度
        When: updates 流发送相同长度的内容
        Then: 不应产生 message 事件
        """
        agent = self._make_agent()
        from app.agent import _StreamState

        st = _StreamState("test-thread")
        st.token_nodes.add("threat_modeling")
        st.emitted_len["tm_stream_test-thread"] = 100

        msg = AIMessage(content="A" * 100, id="tm_stream_test-thread")
        chunk_data = {"threat_modeling": {"messages": [msg]}}

        events = list(agent._process_updates_chunk(st, chunk_data))

        message_events = [e for e in events if e.get("type") == "message"]
        assert len(message_events) == 0, "已通过 token 流输出的内容不应在 updates 中重复"

    def test_token节点updates流msg_id不匹配时跳过(self):
        """
        LangGraph 可能给 updates 中的消息分配新 id，
        此时 prev_len 为 0，应跳过避免重复输出

        Given: token_nodes 包含 threat_modeling，但 emitted_len 中无对应 msg_id
        When: updates 流发送完整内容
        Then: 不应产生 message 事件（避免重复）
        """
        agent = self._make_agent()
        from app.agent import _StreamState

        st = _StreamState("test-thread")
        st.token_nodes.add("threat_modeling")

        msg = AIMessage(content="完整的威胁建模分析内容", id="new_msg_id_from_langgraph")
        chunk_data = {"threat_modeling": {"messages": [msg]}}

        events = list(agent._process_updates_chunk(st, chunk_data))

        message_events = [e for e in events if e.get("type") == "message"]
        assert len(message_events) == 0, "token 节点 msg_id 不匹配时应跳过避免重复"

    def test_非token节点updates流正常输出(self):
        """
        非 token_nodes 的节点，updates 流应正常输出

        Given: recon_planner 不在 token_nodes 和抑制列表中
        When: updates 流发送内容
        Then: 应产生 message 事件
        """
        agent = self._make_agent()
        from app.agent import _StreamState

        st = _StreamState("test-thread")

        msg = AIMessage(content="信息收集规划结果", id="recon_planner_msg_1")
        chunk_data = {"recon_planner": {"messages": [msg]}}

        events = list(agent._process_updates_chunk(st, chunk_data))

        message_events = [e for e in events if e.get("type") == "message"]
        assert len(message_events) == 1, "非 token 节点应正常输出"
