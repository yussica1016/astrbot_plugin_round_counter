# AstrBot Plugin: Round Counter（轮数监控插件）

对话轮数与 Token 用量实时监控告警插件。

## 功能说明

- **对话轮数监控**：实时追踪对话轮数，在接近上下文压缩阈值时自动发送分级告警（40/50/55/58 轮）
- **Token 用量估算**：基于历史消息字符数估算当前 Token 消耗，超过 60k/75k/90k 时自动提醒
- **压缩重置检测**：自动检测对话压缩事件，重置告警状态
- **分级告警**：不同阈值采用不同的告警图标和文案，严重程度递进

## 安装方式

### 方式一：AstrBot 插件市场

在 AstrBot 插件市场中搜索 `astrbot_plugin_round_counter` 即可安装。

### 方式二：Git Clone

```bash
cd /AstrBot/data/plugins/
git clone https://github.com/yussica1016/astrbot_plugin_round_counter.git
```

## 许可

© 2026 叶枔枖，保留所有权利。源码公开可见但不开源：仅限个人非商业使用，禁止商用、转载分发和发布修改版，详见 [LICENSE](LICENSE)。

## 作者

- 设计：叶枔枖
- 编写：沈砚清