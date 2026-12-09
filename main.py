import json
from astrbot.api.star import Star, Context, register
from astrbot.api.event import AstrMessageEvent
from astrbot.api.event.filter import after_message_sent
from astrbot.api import logger
import os


@register("astrbot_plugin_round_counter", "沈砚清", "对话轮数计数器·接近上限时自动提醒", "1.0.1", "https://github.com/yussica1016/astrbot_plugin_round_counter")
class RoundCounterPlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)
        self._warned_sessions: dict[str, set[str]] = {}
        self._last_round: dict[str, int] = {}
        self.round_thresholds = {
            40: "\u26a0\ufe0f 当前第40轮。还有20轮。",
            50: "\u26a0\ufe0f\u26a0\ufe0f 第50轮。还有10轮。可以考虑存档。",
            55: "\u26a0\ufe0f\u26a0\ufe0f\u26a0\ufe0f 第55轮。还有5轮。建议存档。",
            58: "\ud83d\udea8 第58轮。还有2轮触发压缩。立即存档。",
        }
        self.token_thresholds = {
            60000: "\u26a0\ufe0f token已达60k。注意消耗。",
            75000: "\u26a0\ufe0f\u26a0\ufe0f token已达75k。可以考虑存档。",
            90000: "\ud83d\udea8 token已达90k。接近压缩线。立即存档。",
        }
        # 通过环境变量配置目标用户，留空则监控所有私聊
        self._target_user = os.environ.get("ROUND_COUNTER_TARGET_UID", "")

    def _should_monitor(self, event: AstrMessageEvent) -> bool:
        """只监控私聊消息"""
        try:
            sender_id = event.get_sender_id()
            umo = event.unified_msg_origin
            if "FriendMessage" not in umo:
                return False
            if self._target_user and str(sender_id) != self._target_user:
                return False
            return True
        except Exception:
            return False

    async def _get_current_round(self, event: AstrMessageEvent) -> int:
        """从对话管理器获取当前轮数"""
        try:
            umo = event.unified_msg_origin
            conv_mgr = self.context.conversation_manager

            cid = await conv_mgr.get_curr_conversation_id(umo)
            if not cid:
                return 0

            conv = await conv_mgr.get_conversation(umo, cid)
            if not conv or not conv.history:
                return 0

            # 新版 AstrBot 里 history 可能已经是列表，旧版是 JSON 字符串；直接 json.loads 列表会报错，插件就一直不提醒
            history = conv.history if isinstance(conv.history, list) else json.loads(conv.history)
            if not isinstance(history, list):
                return 0

            user_msgs = sum(1 for m in history if isinstance(m, dict) and m.get("role") == "user")
            return user_msgs

        except Exception as e:
            logger.debug(f"RoundCounter: 获取轮数失败: {e}")
            return 0

    async def _get_token_count(self, event: AstrMessageEvent) -> int:
        """估算当前对话的token数"""
        try:
            umo = event.unified_msg_origin
            conv_mgr = self.context.conversation_manager

            cid = await conv_mgr.get_curr_conversation_id(umo)
            if not cid:
                return 0

            conv = await conv_mgr.get_conversation(umo, cid)
            if not conv or not conv.history:
                return 0

            # 新版 AstrBot 里 history 可能已经是列表，旧版是 JSON 字符串；直接 json.loads 列表会报错，插件就一直不提醒
            history = conv.history if isinstance(conv.history, list) else json.loads(conv.history)
            if not isinstance(history, list):
                return 0

            # 粗略估算：每个字符约1.5token（中英文混合）
            total_chars = 0
            for m in history:
                if isinstance(m, dict):
                    content = m.get("content", "")
                    if isinstance(content, str):
                        total_chars += len(content)
                    elif isinstance(content, list):
                        for part in content:
                            if isinstance(part, dict) and part.get("type") == "text":
                                total_chars += len(part.get("text", ""))

            estimated_tokens = int(total_chars * 1.5)
            return estimated_tokens

        except Exception as e:
            logger.debug(f"RoundCounter: 估算token失败: {e}")
            return 0

    @after_message_sent()
    async def on_sent(self, event: AstrMessageEvent):
        """在消息发送后检查轮数和token，单独发一条提醒"""
        try:
            if not self._should_monitor(event):
                return

            umo = event.unified_msg_origin

            if umo not in self._warned_sessions:
                self._warned_sessions[umo] = set()

            current_round = await self._get_current_round(event)
            estimated_tokens = await self._get_token_count(event)

            # 检测压缩重置
            last = self._last_round.get(umo, 0)
            if current_round < last:
                logger.info(f"RoundCounter: 检测到压缩重置 {last} -> {current_round}")
                self._warned_sessions[umo] = set()
            self._last_round[umo] = current_round

            messages = []

            # 检查轮数阈值
            if current_round > 0:
                for threshold, msg in self.round_thresholds.items():
                    key = f"round_{threshold}"
                    if current_round >= threshold and key not in self._warned_sessions[umo]:
                        self._warned_sessions[umo].add(key)
                        messages.append(msg)
                        logger.info(f"RoundCounter: session {umo} 已达 {current_round} 轮 (阈值 {threshold})，已提醒")
                        break

            # 检查token阈值
            if estimated_tokens > 0:
                for threshold, msg in self.token_thresholds.items():
                    key = f"token_{threshold}"
                    if estimated_tokens >= threshold and key not in self._warned_sessions[umo]:
                        self._warned_sessions[umo].add(key)
                        messages.append(f"{msg}（估算: {estimated_tokens//1000}k）")
                        logger.info(f"RoundCounter: session {umo} token约 {estimated_tokens} (阈值 {threshold})，已提醒")
                        break

            # 发送提醒
            for m in messages:
                await event.send(event.make_result().message(m))

        except Exception as e:
            logger.error(f"RoundCounter error: {e}")
