# Archive Sync

MCDReforged 建筑与机器档案同步插件，配合 mc-website 使用。

## 游戏内命令

| 命令 | 说明 |
|------|------|
| `!!archive create "<标题>" "<描述>"` | 在当前位置创建档案 |
| `!!archive list` | 列出所有档案 |
| `!!archive info <id>` | 查看档案详情 |
| `!!archive confirm <id>` | 确认档案 |
| `!!archive delete <id>` | 删除档案 |
| `!!archive search <关键词>` | 搜索档案 |
| `!!archive help` | 显示帮助 |

## API 接口

插件会在 `http://localhost:8000` 启动 API 服务器。

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/archives` | GET | 获取所有档案 |
| `/api/archives/confirmed` | GET | 获取已确认的档案 |
| `/api/archives/:id` | GET | 获取单个档案 |
| `/api/archives/:id` | PUT | 更新档案 |
| `/api/archives/:id` | DELETE | 删除档案 |
| `/api/archives/:id/images` | POST | 上传图片 |
| `/api/images/:filename` | GET | 获取图片 |

详细 API 文档见 [API.md](API.md)。
