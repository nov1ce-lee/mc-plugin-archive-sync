# API 文档

## 基础信息

- API 地址: `http://localhost:8000`
- CORS: 已启用

## 数据结构

### Archive

```typescript
{
  id: string;              // 唯一标识
  title: string;           // 标题
  description: string;     // 描述
  coordinates: string;     // 坐标 "x: 100, y: 64, z: 200"
  dimension: string;       // 维度 OVERWORLD | NETHER | END
  category: string;        // 分类 BUILDING | MACHINE | FARM | OTHERS
  tags: string[];          // 标签数组
  images: Array<{         // 图片列表
    filename: string;
    url: string;
  }>;
  authorId: string;        // 创建者 ID
  authorName: string;      // 创建者名称
  createdAt: string;       // 创建时间
  updatedAt: string;       // 更新时间
  confirmed: boolean;      // 是否已确认
}
```

## API 接口

### 1. 获取所有档案

```
GET /api/archives
```

响应示例:

```json
{
  "archives": [
    {
      "id": "...",
      "title": "刷铁机",
      "description": "...",
      "coordinates": "x: 100, y: 64, z: 200",
      "dimension": "OVERWORLD",
      "category": "FARM",
      "tags": [],
      "images": [],
      "authorId": "Steve",
      "authorName": "Steve",
      "createdAt": "...",
      "updatedAt": "...",
      "confirmed": false
    }
  ]
}
```

### 2. 获取已确认的档案

```
GET /api/archives/confirmed
```

响应同上，只返回 `confirmed: true` 的档案。

### 3. 获取单个档案

```
GET /api/archives/:id
```

响应:

```json
{
  "archive": { /* ... */ }
}
```

### 4. 更新档案

```
PUT /api/archives/:id
Content-Type: application/json

{
  "title": "新标题",
  "description": "新描述",
  "category": "BUILDING",
  "tags": ["标签1"],
  "confirmed": true
}
```

响应: 更新后的 archive 对象。

### 5. 删除档案

```
DELETE /api/archives/:id
```

响应:

```json
{
  "success": true
}
```

### 6. 上传图片

```
POST /api/archives/:id/images
Content-Type: image/png

[图片二进制数据]
```

响应:

```json
{
  "success": true,
  "filename": "archive-id_1234567890.png",
  "url": "/api/images/archive-id_1234567890.png"
}
```

JavaScript 示例:

```javascript
async function uploadImage(archiveId, file) {
  const arrayBuffer = await file.arrayBuffer();
  const response = await fetch(`http://localhost:8000/api/archives/${archiveId}/images`, {
    method: 'POST',
    body: arrayBuffer,
    headers: {
      'Content-Type': 'image/png'
    }
  });
  return response.json();
}
```

### 7. 获取图片

```
GET /api/images/:filename
```

返回图片二进制数据，可直接在 `<img>` 标签使用。
