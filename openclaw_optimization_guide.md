# OpenClaw 配置优化指南

通用性能与稳定性调优参考，适用于所有 OpenClaw 部署实例。

---

## 1. 内存管理

### 1.1 Memory Search 配置

在 `openclaw.json` 中开启记忆搜索：

```json
{
  "agents": {
    "defaults": {
      "memorySearch": {
        "enabled": true
      }
    }
  }
}
```

**工作原理**：每次对话开始时，系统自动搜索 `memory/*.md` 中的相关条目，作为上下文注入，提升回答连贯性。

**最佳实践**：
- 定期整理 `memory/` 目录，删除过时的记录
- 为重要知识创建独立的 `.md` 文件
- 避免单文件过大（建议 < 50KB），否则检索效率下降

### 1.2 模型缓存

```json
{
  "providers": {
    "openai": {
      "cache": {
        "enabled": true,
        "ttl": 86400000
      }
    }
  }
}
```

- 启用缓存可以减少重复 API 调用
- TTL (毫秒) 按实际需要调整，常用模型建议 24h (86400000ms)

---

## 2. 并发与性能

### 2.1 子任务并发

```json
{
  "agents": {
    "defaults": {
      "maxSubAgents": 4
    }
  }
}
```

- `maxSubAgents` 控制并行子任务数量
- 建议值：2-4（根据 API 速率限额调整）
- 超过速率限额会导致 429 错误，需降级

### 2.2 心跳间隔

```json
{
  "heartbeat": {
    "enabled": true,
    "intervalMs": 1200000
  }
}
```

- `intervalMs`：两次心跳之间的间隔（毫秒）
- 建议：1200000 (20分钟) ～ 1800000 (30分钟)
- 间隔太短浪费 token，太长响应不及时

---

## 3. 模型选择策略

### 3.1 主模型 vs 子任务模型

```json
{
  "agents": {
    "defaults": {
      "model": "deepseek/deepseek-v3",
      "subAgentModel": "deepseek/deepseek-v4-flash"
    }
  }
}
```

**分层策略**：
- **主模型**：使用更强的模型（如 deepseek-v3），处理复杂推理和用户对话
- **子任务模型**：使用轻量模型（如 flash 版本），节省成本

### 3.2 思考/推理模型

```json
{
  "agents": {
    "defaults": {
      "thinking": {
        "model": "deepseek/deepseek-r1"
      }
    }
  }
}
```

适合复杂分析场景，如：
- 股票技术分析
- 多条件数据关联推理
- 策略风险评估

---

## 4. 网关稳定性

### 4.1 自动重启

在系统层面配置（以 Windows 任务计划程序为例）：

```xml
<Task>
  <Triggers>
    <BootTrigger>
      <Enabled>true</Enabled>
    </BootTrigger>
  </Triggers>
  <Actions>
    <Exec>
      <Command>openclaw</Command>
      <Arguments>gateway start</Arguments>
    </Exec>
  </Actions>
  <Settings>
    <RestartOnFailure>
      <Enabled>true</Enabled>
      <Interval>PT1M</Interval>
    </RestartOnFailure>
  </Settings>
</Task>
```

### 4.2 端口检测与健康检查

开启网关后，可通过以下端点检测状态：

```bash
# 健康检查端点
curl http://127.0.0.1:18789/health
curl http://127.0.0.1:3002/health
```

### 4.3 日志监控

```json
{
  "logging": {
    "level": "info",
    "file": "C:/path/to/openclaw.log",
    "maxSize": 10485760
  }
}
```

- 日志级别：`error` < `warn` < `info` < `debug`
- 生产环境建议 `warn` 级别
- 日志文件建议设置轮转大小，避免占满磁盘

---

## 5. 技能管理

### 5.1 技能加载

```json
{
  "skills": {
    "allowed": ["*"],
    "audit": true
  }
}
```

**安全原则**：
- 生产环境 `allowed` 应明确列出可用技能
- 新安装的技能应先审计再启用
- 定期审查技能权限

### 5.2 目录结构规范

```
workspace/
├── skills/         # 自定义技能
├── memory/         # 记忆文件
├── .learnings/     # 系统学习记录
├── SOUL.md         # 人格定义
├── USER.md         # 用户信息
└── TOOLS.md        # 本地配置
```

---

## 6. API 速率限制管理

### 6.1 Provider 配置

```json
{
  "providers": {
    "deepseek": {
      "rateLimit": {
        "requestsPerMinute": 60,
        "tokensPerMinute": 100000
      }
    }
  }
}
```

**优化策略**：
- 设置子任务并发数 < 速率限额 / 单次请求 token 消耗
- 对高频调用启用缓存
- 批量操作合并为单次请求

### 6.2 退避策略

```
429 Too Many Requests → 等待 Retry-After 头指定的时间
5xx Server Error → 指数退避 (1s, 2s, 4s, 8s...)
Connection Timeout → 立即重试 1 次，失败则降级
```

---

## 7. 安全加固

### 7.1 环境变量敏感信息

在 `openclaw.json` 或 `.env` 中管理密钥，不要在 Skill 代码中硬编码：

```json
{
  "env": {
    "OPENAI_API_KEY": "${OPENAI_API_KEY}",
    "TAVILY_API_KEY": "${TAVILY_API_KEY}"
  }
}
```

### 7.2 文件权限

```bash
# 配置文件仅限所有者读写
chmod 600 openclaw.json
chmod 600 .env

# 工作空间常规权限
chmod 755 workspace/
chmod 644 workspace/*.md
```

### 7.3 审计检查

使用 `btclawscan` 技能定期进行安全检查：

```bash
openclaw skill audit
```

---

## 8. 性能基准

| 项目 | 预期值 | 警告阈值 |
|------|--------|----------|
| 子任务启动时间 | < 3s | > 10s |
| 记忆搜索响应 | < 500ms | > 2s |
| API 响应时间 | < 5s | > 15s |
| 文件操作 (写 10KB) | < 50ms | > 200ms |
| 网关内存占用 | < 500MB | > 1GB |
| 磁盘空间 | > 10GB 空闲 | < 1GB |

---

## 9. 常用命令速查

```bash
# 检查网关状态
openclaw gateway status

# 重启网关
openclaw gateway restart

# 查看运行日志
openclaw logs

# 查看配置
openclaw config get

# 技能操作
openclaw skill list
openclaw skill install <name>
```

---

*本文档为通用优化指南，不包含任何具体部署实例的敏感信息。*
