"""
GongPei-AGENT 核心模块

基于 LangGraph 工作流框架实现的智能代理，集成意图路由、安全工作流和通用对话能力
"""

import json
import logging
import os
from typing import Any, Dict, Generator, List, Optional

from langchain_core.messages import AIMessageChunk, HumanMessage, ToolMessage

from app.nodes.general_react import GeneralReactGraph
from app.nodes.state import WorkflowState
from app.nodes.workflow import create_gongpei_workflow


_NODE_DISPLAY_NAMES: Dict[str, str] = {
    "intent_router": "意图识别",
    "general_react": "通用对话",
    "unauthorized_intercept": "安全拦截",
    "default_recon": "基础侦察",
    "recon_aggregator": "信息汇总",
    "deep_recon_planner": "深度规划",
    "tool_dispatcher": "深度扫描",
    "threat_modeling": "威胁建模",
    "pentest_react": "渗透测试",
    "report_generator": "报告生成",
}

_AI_RESPONSE_NODES = {"general_react", "pentest_react", "threat_modeling", "report_generator"}
_SYSTEM_DATA_NODES = {"recon_aggregator"}
_ERROR_KEYWORDS = ["异常", "错误", "超时", "失败"]
_SUBGRAPH_NODES = {"agent", "tools"}
_SUPPRESSED_TOKEN_NODES = {"intent_router"}
_SUPPRESSED_PROGRESS_NODES = {"__interrupt__"}
_REACT_PARENT_MAP: Dict[str, str] = {
    "threat_modeling": "pentest_react",
    "deep_recon_planner": "pentest_react",
    "tool_dispatcher": "pentest_react",
    "intent_router": "general_react",
}
_REACT_PARENT_NODES = {"general_react", "pentest_react"}

logger = logging.getLogger(__name__)


def _get_node_display_name(node_name: str) -> str:
    return _NODE_DISPLAY_NAMES.get(node_name, node_name)


def _get_message_type(node_name: str, content: str) -> str:
    if node_name == "unauthorized_intercept":
        return "error"
    if node_name in _AI_RESPONSE_NODES:
        return "ai_response"
    if node_name in _SYSTEM_DATA_NODES:
        return "system_data"
    for keyword in _ERROR_KEYWORDS:
        if keyword in content:
            return "error"
    return "ai_response"


def _resolve_logical_node(node_name: str, metadata: dict) -> str:
    """将子图节点名映射为父节点名

    通过 langgraph_checkpoint_ns 元数据提取父节点名。
    例如: "agent" + checkpoint_ns="general_react:abc123" → "general_react"
    """
    if node_name not in _SUBGRAPH_NODES:
        return node_name
    checkpoint_ns = metadata.get("langgraph_checkpoint_ns", "")
    if checkpoint_ns:
        parent_name = checkpoint_ns.split(":")[0]
        if parent_name in _NODE_DISPLAY_NAMES:
            return parent_name
    return node_name


class _StreamState:
    """流式处理过程中的可变状态容器"""

    def __init__(self, thread_id: str) -> None:
        self.thread_id = thread_id
        self.active_node: Optional[str] = None
        self.visited_nodes: set[str] = set()
        self.token_nodes: set[str] = set()
        self.emitted_len: Dict[str, int] = {}
        self.historical_msg_ids: set[str] = set()
        self.emitted_tool_call_ids: set[str] = set()
        self.emitted_tool_result_ids: set[str] = set()
        self.partial_tool_calls: Dict[int, dict] = {}
        self.pending_tool_memories: list[dict] = []
        self.final_output: Optional[str] = None


class GongPeiAgent:
    """
    工珮智能代理类

    基于统一工作流实现的智能代理，支持：
    - 意图路由：区分安全任务和一般对话
    - 安全工作流：渗透测试信息收集规划
    - 通用对话：ReAct 模式处理一般请求
    - 长期记忆：持久化对话历史
    - 逐字流式输出：messages+updates 双模式实现 token 级实时输出
    - 中断恢复：report_generator 前暂停等待用户选择格式
    """

    def __init__(self, memory_db_path: Optional[str] = None) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("缺少必要的环境变量: OPENAI_API_KEY")
        self.recursion_limit = int(os.getenv("RECURSION_LIMIT", "100"))

        self.graph = create_gongpei_workflow()

        self._react_graph = GeneralReactGraph()

        self._memory_manager = None
        self._memory_db_path = memory_db_path or os.getenv("MEMORY_DB_PATH", "data/memory.db")
        self._ensure_data_dir()
        self._init_memory_manager()

    def _ensure_data_dir(self) -> None:
        db_dir = os.path.dirname(self._memory_db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            logger.info("已创建数据目录: %s", db_dir)

    def _init_memory_manager(self) -> None:
        memory_enabled = os.getenv("MEMORY_ENABLED", "true").lower() in ("true", "1", "yes")
        if not memory_enabled:
            logger.info("记忆系统已禁用")
            return
        try:
            from app.memory.manager import MemoryManager
            self._memory_manager = MemoryManager(db_path=self._memory_db_path)
            count = self._memory_manager.get_memory_count()
            logger.info("记忆系统初始化成功，已有%d条记忆", count)
            import threading
            threading.Thread(target=self._memory_manager.rescore_all_memories, daemon=True).start()
        except Exception as e:
            logger.warning("记忆系统初始化失败: %s: %s", type(e).__name__, e)
            self._memory_manager = None

    def get_tools(self) -> List[Any]:
        return self._react_graph.tools

    def _retrieve_relevant_memories(self, query: str) -> List[Dict[str, Any]]:
        if not self._memory_manager:
            return []
        try:
            results = self._memory_manager.auto_retrieve(query=query, top_k=10)
            if results:
                logger.info("检索到%d条相关记忆，第1条: %s", len(results), results[0].get("content", "")[:50])
            return results
        except Exception as e:
            logger.warning("记忆检索失败: %s: %s", type(e).__name__, e)
            return []

    def _format_memories_for_context(self, memories: List[Dict[str, Any]]) -> str:
        if not memories:
            return ""
        context_parts = ["【历史记忆】"]
        for memory in memories:
            if memory.get("type") == "tool_call":
                continue
            content = memory.get("content", "")
            context_parts.append(f"- {content}")
        context_parts.append("请优先参考以上历史记忆回答用户问题，特别是用户的名字、偏好等个人信息。\n")
        return "\n".join(context_parts)

    def _store_memory(
        self, memory_type: str, content: str, session_id: str, **kwargs: Any
    ) -> Optional[str]:
        if not self._memory_manager:
            return None
        try:
            return self._memory_manager.auto_store(
                memory_type=memory_type, content=content,
                session_id=session_id, **kwargs
            )
        except Exception as e:
            logger.warning("记忆存储失败: %s: %s", type(e).__name__, e)
            return None

    def _build_initial_state(
        self, message: str, thread_id: str, enhanced_message: str
    ) -> WorkflowState:
        return {
            "messages": [HumanMessage(content=enhanced_message)],
            "intent": "unknown",
            "target_asset": None,
            "session_id": thread_id,
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
            "tool_logs": None,
            "threat_analysis": None,
            "exploit_summary": None,
            "report_format": None,
            "report_content": None,
            "report_path": None,
        }

    def invoke(self, message: str, thread_id: str) -> Dict[str, Any]:
        memories = self._retrieve_relevant_memories(message)
        self._store_memory(memory_type="user_input", content=message, session_id=thread_id)
        memory_context = self._format_memories_for_context(memories)
        enhanced_message = message
        if memory_context:
            enhanced_message = f"{memory_context}\n\n用户问题: {message}"
        initial_state = self._build_initial_state(message, thread_id, enhanced_message)
        result = self.graph.invoke(
            initial_state,
            config={"configurable": {"thread_id": thread_id}},
        )
        output_text = result.get("final_response") if result else None
        if not output_text and result and "messages" in result and result["messages"]:
            last_message = result["messages"][-1]
            if hasattr(last_message, "content") and last_message.content:
                output_text = str(last_message.content)
        if output_text:
            self._store_memory(memory_type="system_output", content=output_text, session_id=thread_id)
        return result

    def _handle_node_transition(
        self, st: _StreamState, node_name: str
    ) -> Generator[Dict[str, Any], None, None]:
        """处理节点切换：发出前一节点的 node_end 和新节点的 node_start

        _SUPPRESSED_PROGRESS_NODES 中的节点不发出 node_start/node_end 事件，
        但仍更新 active_node 状态。
        """
        suppress = node_name in _SUPPRESSED_PROGRESS_NODES

        if st.active_node and st.active_node != node_name:
            if st.active_node not in _SUPPRESSED_PROGRESS_NODES:
                yield {
                    "type": "node_end",
                    "node": st.active_node,
                    "display_name": _get_node_display_name(st.active_node),
                }
            st.visited_nodes.discard(st.active_node)

        if node_name not in st.visited_nodes:
            if not suppress:
                yield {
                    "type": "node_start",
                    "node": node_name,
                    "display_name": _get_node_display_name(node_name),
                }
            st.visited_nodes.add(node_name)

        st.active_node = node_name

    def _init_stream_state(self, st: _StreamState, config: Dict[str, Any]) -> None:
        """从检查点初始化流式状态，记录已有消息的ID和长度，避免重复输出历史内容"""
        try:
            state_snapshot = self.graph.get_state(config)
            if not state_snapshot or not state_snapshot.values:
                return
            existing_messages = state_snapshot.values.get("messages", [])
            for msg in existing_messages:
                msg_id = getattr(msg, 'id', None)
                if msg_id:
                    st.historical_msg_ids.add(msg_id)
                    if hasattr(msg, 'content') and msg.content:
                        st.emitted_len[msg_id] = len(str(msg.content))
        except Exception:
            pass

    def _flush_pending_tool_call(
        self, st: _StreamState, tool_call_id: str, node_name: str
    ) -> Generator[Dict[str, Any], None, None]:
        """发出匹配的待处理工具调用事件（从 tool_call_chunks 聚合）"""
        for idx, tc in list(st.partial_tool_calls.items()):
            if tc.get('id') == tool_call_id and tc.get('name'):
                if tool_call_id not in st.emitted_tool_call_ids:
                    st.emitted_tool_call_ids.add(tool_call_id)
                    try:
                        args = json.loads(tc['args_str']) if tc.get('args_str') else {}
                    except (json.JSONDecodeError, TypeError):
                        args = {}
                    yield {
                        "type": "tool_call",
                        "name": tc['name'],
                        "args": args,
                        "id": tool_call_id,
                        "msg_id": "",
                        "node": node_name,
                    }
                    st.pending_tool_memories.append({
                        "memory_type": "tool_call",
                        "content": f"调用{tc['name']}工具",
                        "session_id": st.thread_id,
                        "tool_name": tc['name'],
                        "tool_params": args,
                        "tool_result": "",
                    })
                del st.partial_tool_calls[idx]
                break

    def _process_messages_chunk(
        self, st: _StreamState, data: Any
    ) -> Generator[Dict[str, Any], None, None]:
        """处理 messages 类型的 chunk：实时处理 AI token、工具调用和工具结果

        三类消息实时处理：
        - AIMessageChunk + content → token 逐字输出（子图节点映射为父节点名）
        - AIMessageChunk + tool_call_chunks → 聚合后发出 tool_call 事件
        - ToolMessage → 先发出匹配的 tool_call，再发出 tool_result

        子图节点（agent/tools）通过 _resolve_logical_node 映射为父节点名，
        避免用户看到内部节点名和多余的节点切换。
        """
        if not data or not isinstance(data, tuple) or len(data) < 2:
            return
        msg, metadata = data[0], data[1]
        if not msg:
            return

        raw_node = metadata.get("langgraph_node", "")
        if not raw_node:
            return

        node_name = _resolve_logical_node(raw_node, metadata)

        msg_id = getattr(msg, 'id', None) or ""
        if msg_id and msg_id in st.historical_msg_ids:
            return

        if isinstance(msg, ToolMessage):
            yield from self._flush_pending_tool_call(st, msg.tool_call_id, st.active_node or node_name)
            if msg.tool_call_id and msg.tool_call_id not in st.emitted_tool_result_ids:
                st.emitted_tool_result_ids.add(msg.tool_call_id)
                yield {
                    "type": "tool_result",
                    "content": str(msg.content),
                    "tool_call_id": msg.tool_call_id,
                    "msg_id": msg_id,
                    "node": st.active_node or node_name,
                    "message_type": "tool_result",
                }
            return

        if not isinstance(msg, AIMessageChunk):
            return

        if raw_node in _SUPPRESSED_TOKEN_NODES:
            return

        has_content = bool(msg.content)
        has_tool_call_chunks = hasattr(msg, 'tool_call_chunks') and msg.tool_call_chunks

        if has_tool_call_chunks:
            for tc_chunk in msg.tool_call_chunks:
                idx = tc_chunk.get('index', 0)
                if idx not in st.partial_tool_calls:
                    st.partial_tool_calls[idx] = {
                        'id': tc_chunk.get('id', '') or '',
                        'name': tc_chunk.get('name', '') or '',
                        'args_str': tc_chunk.get('args', '') or '',
                    }
                else:
                    if tc_chunk.get('id'):
                        st.partial_tool_calls[idx]['id'] = tc_chunk['id']
                    if tc_chunk.get('name'):
                        st.partial_tool_calls[idx]['name'] = tc_chunk['name']
                    if tc_chunk.get('args'):
                        st.partial_tool_calls[idx]['args_str'] += tc_chunk['args']

        if has_content:
            if raw_node in _SUBGRAPH_NODES:
                if st.active_node in _REACT_PARENT_NODES:
                    pass
                elif st.active_node in _REACT_PARENT_MAP:
                    parent_node = _REACT_PARENT_MAP[st.active_node]
                    yield from self._handle_node_transition(st, parent_node)
                else:
                    yield from self._handle_node_transition(st, node_name)
            else:
                yield from self._handle_node_transition(st, node_name)
            st.token_nodes.add(st.active_node or node_name)
            content = str(msg.content)
            if msg_id:
                st.emitted_len[msg_id] = st.emitted_len.get(msg_id, 0) + len(content)
            yield {
                "type": "token",
                "content": content,
                "msg_id": msg_id,
                "node": node_name,
            }
            st.final_output = content

    def _process_updates_chunk(
        self, st: _StreamState, chunk_data: Dict[str, Any]
    ) -> Generator[Dict[str, Any], None, None]:
        """处理 updates 类型的 chunk：节点状态更新、工具调用、非LLM节点消息

        内容去重策略：
        - emitted_len：已通过 token 输出的消息内容，updates 流跳过或只输出增量
        - emitted_tool_call_ids：已通过 messages 流实时发出的工具调用，updates 流跳过
        - emitted_tool_result_ids：已通过 messages 流实时发出的工具结果，updates 流跳过

        intent_router 路由检测：
        当 intent_router 的 updates 到达时，检查 intent 和 authorized 字段，
        若路由到安全工作流则发出 flow_transition 事件。此时 default_recon 尚未开始，
        时序正确。
        """
        for node_name, node_output in chunk_data.items():
            if node_name == "intent_router" and isinstance(node_output, dict):
                intent = node_output.get("intent", "")
                authorized = node_output.get("authorized", False)
                if intent == "security" and authorized:
                    yield {
                        "type": "flow_transition",
                        "flow": "pentest",
                    }

            if node_name not in st.visited_nodes:
                yield from self._handle_node_transition(st, node_name)
            else:
                st.active_node = node_name

            if "messages" not in node_output:
                continue

            for msg in node_output["messages"]:
                if isinstance(msg, HumanMessage):
                    continue

                msg_id = getattr(msg, 'id', None) or str(id(msg))
                has_content = hasattr(msg, 'content') and msg.content
                has_tool_calls = hasattr(msg, 'tool_calls') and msg.tool_calls
                has_tool_call_id = hasattr(msg, 'tool_call_id') and msg.tool_call_id

                if has_tool_call_id and has_content:
                    if msg.tool_call_id not in st.emitted_tool_result_ids:
                        st.emitted_tool_result_ids.add(msg.tool_call_id)
                        yield {
                            "type": "tool_result",
                            "content": str(msg.content),
                            "tool_call_id": msg.tool_call_id,
                            "msg_id": msg_id,
                            "node": node_name,
                            "message_type": "tool_result",
                        }
                elif has_content:
                    content_str = str(msg.content)
                    prev_len = st.emitted_len.get(msg_id, 0)
                    # 如果该节点已通过 token 流完整输出，跳过 updates 中的重复内容
                    if node_name in st.token_nodes and prev_len > 0 and len(content_str) <= prev_len:
                        pass
                    elif node_name in st.token_nodes and prev_len > 0:
                        incremental = content_str[prev_len:]
                        if incremental.strip():
                            msg_type = _get_message_type(node_name, content_str)
                            yield {
                                "type": "message",
                                "content": incremental,
                                "msg_id": msg_id,
                                "node": node_name,
                                "message_type": msg_type,
                            }
                    elif node_name in st.token_nodes:
                        # token 流已输出但 prev_len 为 0（msg_id 不匹配），跳过避免重复
                        pass
                    elif prev_len > 0 and len(content_str) <= prev_len:
                        pass
                    elif prev_len > 0:
                        msg_type = _get_message_type(node_name, content_str)
                        yield {
                            "type": "message",
                            "content": content_str[prev_len:],
                            "msg_id": msg_id,
                            "node": node_name,
                            "message_type": msg_type,
                        }
                    else:
                        msg_type = _get_message_type(node_name, content_str)
                        yield {
                            "type": "message",
                            "content": content_str,
                            "msg_id": msg_id,
                            "node": node_name,
                            "message_type": msg_type,
                        }
                    st.emitted_len[msg_id] = len(content_str)
                    st.final_output = content_str

                if has_tool_calls:
                    new_tool_calls = [
                        tc for tc in msg.tool_calls
                        if tc.get('id', '') not in st.emitted_tool_call_ids
                    ]
                    if new_tool_calls and not has_content:
                        tool_names = [tc.get('name', '工具') for tc in new_tool_calls]
                        yield {
                            "type": "message",
                            "content": f"正在调用工具: {', '.join(tool_names)}",
                            "msg_id": msg_id,
                            "node": node_name,
                            "message_type": _get_message_type(node_name, ""),
                        }
                    for tc in new_tool_calls:
                        tc_id = tc.get('id', '')
                        if tc_id:
                            st.emitted_tool_call_ids.add(tc_id)
                            yield {
                                "type": "tool_call",
                                "name": tc.get('name', ''),
                                "args": tc.get('args', {}),
                                "id": tc_id,
                                "msg_id": msg_id,
                                "node": node_name,
                            }
                            st.pending_tool_memories.append({
                                "memory_type": "tool_call",
                                "content": f"调用{tc.get('name', '')}工具",
                                "session_id": st.thread_id,
                                "tool_name": tc.get('name', ''),
                                "tool_params": tc.get('args', {}),
                                "tool_result": "",
                            })

    def _process_stream(
        self, stream_input: Any, config: Dict[str, Any], st: _StreamState
    ) -> Generator[Dict[str, Any], None, None]:
        """通用流式处理循环：消费 graph.stream() 并产出事件"""
        for chunk in self.graph.stream(
            stream_input,
            config=config,
            stream_mode=["updates", "messages"],
            version="v2",
        ):
            chunk_type = chunk.get("type")

            if chunk_type == "messages":
                yield from self._process_messages_chunk(st, chunk.get("data"))
            elif chunk_type == "updates":
                yield from self._process_updates_chunk(st, chunk.get("data", {}))

    def streamInvoke(self, message: str, thread_id: str) -> Generator[Dict[str, Any], None, None]:
        """
        流式执行对话，逐步产出事件字典

        核心设计（v3）：
        - stream_mode=["updates", "messages"] 双模式
        - messages 模式捕获 LLM token 级事件，实现逐字输出
        - updates 模式处理节点切换、工具调用等
        - interrupt_before=["report_generator"] 暂停工作流
        - 检测中断后产出 format_required 事件

        产出事件类型:
            stream_started / node_start / node_end / token / message / tool_call / tool_result / format_required
        """
        yield {"type": "stream_started", "thread_id": thread_id}
        memories = self._retrieve_relevant_memories(message)
        self._store_memory(memory_type="user_input", content=message, session_id=thread_id)
        memory_context = self._format_memories_for_context(memories)
        enhanced_message = message
        if memory_context:
            enhanced_message = f"{memory_context}\n\n用户问题: {message}"

        initial_state = self._build_initial_state(message, thread_id, enhanced_message)
        config = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": self.recursion_limit,
        }
        st = _StreamState(thread_id)
        self._init_stream_state(st, config)

        st.active_node = "intent_router"
        st.visited_nodes.add("intent_router")
        yield {
            "type": "node_start",
            "node": "intent_router",
            "display_name": _get_node_display_name("intent_router"),
        }

        try:
            yield from self._process_stream(initial_state, config, st)
        except Exception as e:
            logger.error("流式处理异常: %s: %s", type(e).__name__, e)
            yield {
                "type": "error",
                "node": st.active_node or "intent_router",
                "content": f"处理请求时发生异常: {str(e)}",
            }
            if st.active_node:
                yield {
                    "type": "node_end",
                    "node": st.active_node,
                    "display_name": _get_node_display_name(st.active_node),
                }
            return

        state_snapshot = self.graph.get_state(config)
        if state_snapshot.next:
            next_node = state_snapshot.next[0] if state_snapshot.next else None
            if next_node == "report_generator":
                if st.active_node:
                    yield {
                        "type": "node_end",
                        "node": st.active_node,
                        "display_name": _get_node_display_name(st.active_node),
                    }
                yield {"type": "format_required"}
                return

        if st.active_node:
            yield {
                "type": "node_end",
                "node": st.active_node,
                "display_name": _get_node_display_name(st.active_node),
            }

        for mem in st.pending_tool_memories:
            self._store_memory(**mem)

        if st.final_output:
            self._store_memory(
                memory_type="system_output", content=st.final_output, session_id=thread_id
            )

    def resumeAfterInterrupt(
        self, thread_id: str, report_format: str
    ) -> Generator[Dict[str, Any], None, None]:
        """
        中断恢复：更新报告格式后继续执行工作流

        参数:
            thread_id: 线程ID（必须与 streamInvoke 一致）
            report_format: 用户选择的报告格式（md/html/pdf/docx）
        """
        config = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": self.recursion_limit,
        }

        self.graph.update_state(config, {"report_format": report_format})

        st = _StreamState(thread_id)
        self._init_stream_state(st, config)

        try:
            yield from self._process_stream(None, config, st)
        except Exception as e:
            logger.error("中断恢复异常: %s: %s", type(e).__name__, e)
            yield {
                "type": "error",
                "node": st.active_node or "report_generator",
                "content": f"报告生成时发生异常: {str(e)}",
            }
            if st.active_node:
                yield {
                    "type": "node_end",
                    "node": st.active_node,
                    "display_name": _get_node_display_name(st.active_node),
                }
            return

        if st.active_node:
            yield {
                "type": "node_end",
                "node": st.active_node,
                "display_name": _get_node_display_name(st.active_node),
            }

        for mem in st.pending_tool_memories:
            self._store_memory(**mem)

        if st.final_output:
            self._store_memory(
                memory_type="system_output", content=st.final_output, session_id=thread_id
            )

    def close(self) -> None:
        if self._memory_manager:
            self._memory_manager.close()


SimpleAgent = GongPeiAgent
